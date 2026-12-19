"""episode.json -> build/index.html. All timing comes from the spoken words."""
import os, re, shutil
import numpy as np
from common import *
import film, host, voice
TR = {"cut", "whip", "push", "zoom", "spin", "wipe", "flash", "dip", "glitch"}
CAM = {"in", "out", "left", "right", "up", "tilt", "hold", "wide", "close", "low", "side"}
KINDS = {"full": 2, "box": 2, "card": 2, "host": (0, 2), "split": 4, "text": None}
TAIL = .42   # how long the old picture keeps moving under the new one
def esc(s): return s.replace("&", "&amp;").replace("<", "&lt;")
def when(l, word, name):
    if not word: return l["t0"]
    i = l["text"].find(voice.plain(word))
    if i < 0: stop(f"{name}: '@{word}' is not in the line: {l['text']}")
    return l["ct"][i]
def parse(s, name):
    """'full A 12.5 cx=40 cam=left fx=whip @word' | box, card, split A 1 B 2, host [A 3], text BIG | WORDS"""
    s, _, word = s.partition("@"); s = s.strip(); kind, _, rest = s.partition(" "); bad = lambda: stop(f"{name}: cannot read shot '{s}'")
    if kind not in KINDS: bad()
    o = dict(re.findall(r"(?<!\S)(cx|fx|pose|cam|eye)=(\S+)", rest)); rest = re.sub(r"(?<!\S)(cx|fx|pose|cam|eye)=\S+", "", rest).strip(); q = rest.split(); solo = "solo" in q; q = [x for x in q if x != "solo"]
    if o.get("fx", "cut") not in TR or o.get("cam", "in") not in CAM: bad()
    r = dict(kind=kind, fx=o.get("fx"), cam=o.get("cam"), pose=o.get("pose"), word=word.strip(), src=[], solo=solo)
    if kind == "text":
        if not rest: bad()
        return dict(r, text=[x.strip() for x in rest.split("|")][:3], cx=50)
    n = KINDS[kind]
    if len(q) not in (n if isinstance(n, tuple) else (n,)): bad()
    try:
        if "eye" in o: E = [[float(v) for v in p.split(",")] for p in o["eye"].split(">")]; r["eye"] = [E[0], E[-1]]
        return dict(r, cx=float(o["cx"]) if "cx" in o else None, src=[(q[k], float(q[k + 1])) for k in range(0, len(q), 2)])
    except ValueError: bad()
def words(text, lang):
    if lang == "th":
        from pythainlp.tokenize import word_tokenize
        w = word_tokenize(text, engine="newmm")
    elif lang in ("ja", "zh"): w = list(text)
    else: w = re.findall(r"\S+|\s+", text)
    return w
def width(s): return len(re.sub(r"[\u0e31\u0e34-\u0e3a\u0e47-\u0e4e\s]", "", s))
def captions(say, lang):
    """Short groups; '|' in the line forces a break, *word* is highlighted. -> [[(char index, html of one word), ...], ...]"""
    hot, text, brk, on = [], "", set(), False
    for c in re.sub(r"\s+", " ", say).strip():
        if c == "*": on = not on
        elif c == "|": brk.add(len(text))
        else: text += c; hot.append(on)
    mx = {"th": 15, "ja": 11, "zh": 10}.get(lang, 20); G = [[]]; i = 0
    for w in words(text, lang):
        t = "".join(text[a:b] for a, b in G[-1])
        if G[-1] and (any(G[-1][0][0] < b <= i for b in brk) or width(t + w) > mx or (t[-1] == " " and width(t) >= 5)): G.append([])
        G[-1].append((i, i + len(w))); i += len(w)
    if len(G) > 1 and width("".join(text[a:b] for a, b in G[-1])) < 4 and G[-1][0][0] not in brk: G[-2] += G.pop()
    return [[(a, f'<i{" class=h" if hot[a] or hot[b - 1] else ""}>{esc(text[a:b])}</i>') for a, b in g] for g in G if "".join(text[a:b] for a, b in g).strip()]
def angles(s, beats, hosted):
    """Cut points inside one shot, so no picture stands still: new camera every 2-4 s, on the start of a phrase."""
    P = [s["t"]]; forced = sorted(t for t in s["punch"] if s["t"] + .3 < t < s["end"] - .3)
    if s["kind"] in ("text", "split"): return P
    for t in sorted(set(beats) | set(forced)):
        if t in forced and t - P[-1] > .3: P.append(t)
        elif s["cam"] is None and s["kind"] != "card" and t - P[-1] >= 2.2 and s["end"] - t >= 1.5 and all(abs(t - f) > .7 for f in forced) and s["end"] - P[-1] > 4: P.append(t)
    return P
def build(i):
    d, ep = episode(i); ch = channel(); cast = ch["cast"]; lang = ch.get("lang", "th"); B = f"{d}/build"; os.makedirs(f"{B}/clip", exist_ok=True); names = list(cast)
    L, dur = voice.speak(d, ep, ch); warn, sfx, js, body, stage, sees = [], [], [], [], [], []; pics = {w: c.get("poses") for w, c in cast.items()}; hosted = any(pics.values())
    C = [captions(e["say"], lang) for e in ep["lines"]]; beats = [l["ct"][g[0][0]] for l, G in zip(L, C) for g in G]
    S = []   # every picture change
    for n, (l, e) in enumerate(zip(L, ep["lines"]), 1):
        raw = [e["see"]] if isinstance(e.get("see"), str) else e.get("see") or []; P = [parse(x, f"line {n}") for x in raw]
        if not P and hosted: P = [parse("host", "")]
        for k, p in enumerate(P):
            if p["kind"] == "host" and not hosted: stop(f"line {n}: this channel has no character, so 'host' has nothing to show")
            t = when(l, p["word"], f"line {n}") if p["word"] else l["t0"] + (l["t1"] - l["t0"]) * k / len(P)
            S.append(dict(p, t=0 if not S else max(0, t - .05), n=n, first=k == 0, punch=[]))
    if not S: stop("line 1 needs a shot in 'see'")
    for a, b in zip(S, S[1:]):
        if b["t"] < a["t"] + .42: b["t"] = a["t"] + .42   # too quick to see: hold the first one a little
    if S[-1]["t"] > dur - .4: stop("the last shot starts after the voice ends")
    for k, s in enumerate(S): s["end"] = S[k + 1]["t"] if k + 1 < len(S) else dur
    # overlays first: 'zoom @word' changes the camera
    OV = []
    for k, (l, e) in enumerate(zip(L, ep["lines"])):
        for j, o in enumerate([e["fx"]] if isinstance(e.get("fx"), str) else e.get("fx") or []):
            o, _, word = o.partition("@"); kind, _, txt = o.strip().partition(" "); t = when(l, word.strip(), f"line {k + 1}")
            if kind == "zoom": next(s for s in reversed(S) if s["t"] <= t + 1e-6)["punch"].append(t - .03); sfx.append((t - .05, "whoosh", .6))
            else: OV.append((k, j, l, kind, [esc(x.strip()) for x in txt.split("|")], t))
    # transitions: hard cuts inside a thought, a moving one when a new line brings a new place
    my = {w: 800 + 11.3 * load(f"{host.place(w)}/{q}.json")["y"] for w, P in pics.items() if P for q in list(P)[:1] if os.path.exists(f"{host.place(w)}/{q}.json")}; mouthy = max(my.values(), default=1250); low = min(1480, max(1270, int(mouthy + 130)))
    at = (540, 720)   # eye trace: where the viewer looks when the picture changes
    for s in S:
        s["from"] = at; kind = s["kind"]; D = s["end"] - s["t"]; safe = (min(760, max(320, at[0])), min(960, max(430, at[1])))
        if s["src"] and "eye" not in s: s["eye"] = film.eye(d, s["src"][0][0], s["src"][0][1], s["src"][0][1] + D)
        if kind == "full": F = film.frame(d, s["src"][0][0], 1080, 1920, s["eye"][0], safe, s["cx"]); s["crop"] = F[:2]; s["P"] = F[2:]; s["to"] = safe
        elif kind == "box": F = film.frame(d, s["src"][0][0], 1080, 700, s["eye"][0], (safe[0], 300), s["cx"]); s["crop"] = F[:2]; s["P"] = F[2:]; s["to"] = (safe[0], 300)
        elif kind == "host": s["P"] = None; s["to"] = (540, mouthy - 150)
        else: s["to"] = (540, 560 if kind == "card" else 900)
        if kind in ("full", "box"):   # the point can move inside the shot
            F = film.frame(d, s["src"][0][0], 1080, 1920 if kind == "full" else 700, s["eye"][1], (0, 0), s["crop"][0]); w_, h_ = 1080, 1920 if kind == "full" else 700; dx = (s["eye"][1][0] - s["eye"][0][0]); dy = (s["eye"][1][1] - s["eye"][0][1]); I = load(f"{d}/film/{s['src'][0][0]}.json")["area"] if os.path.exists(f"{d}/film/{s['src'][0][0]}.json") else [0, 0, 1080, 1920]; k_ = max(w_ / I[2], h_ / I[3])
            s["P1"] = (min(w_ - 60, max(60, s["P"][0] + dx / 100 * I[2] * k_)), min(h_ - 60, max(60, s["P"][1] + dy / 100 * I[3] * k_))); s["P"] = (min(w_ - 60, max(60, s["P"][0])), min(h_ - 60, max(60, s["P"][1]))); up = (70 if hosted else 520) if kind == "box" else 0; s["see"] = (s["P"][0], s["P"][1] + up); at = (s["P1"][0], s["P1"][1] + up)
        else: s["see"] = at = s["to"]
    auto = ["whip", "cut", "zoom", "pushu", "cut", "whip", "cut", "wipe"]; a = 0; calm = ep.get("calm", ch.get("calm", False))
    for k, s in enumerate(S):
        if k == 0: s["tr"] = "cut"; continue
        p = S[k - 1]; same = p["kind"] == s["kind"] == "host" and not s["src"] and not p["src"]
        if s["fx"]: s["tr"] = {"push": "pushu"}.get(s["fx"], s["fx"])
        elif same or calm or not s["first"]: s["tr"] = "cut"
        else: s["tr"] = auto[a % len(auto)]; a += 1
        if s["tr"] == "whip": dx = s["see"][0] - s["from"][0]; s["tr"] = ("whipr" if dx > 0 else "whipl") if abs(dx) > 60 else ("whipl" if k % 2 else "whipr")   # the picture moves the way the eye has to go
        if s["kind"] in ("box", "card") and s["tr"] in ("whipl", "whipr", "pushu", "wipe"): s["tr"] = "cut"   # these fly in by themselves
    fcam = ["in", "left", "out", "up", "right", "tilt"]; hcam = ["wide", "close", "side", "low"]; fi = hi = 0; scenes = []
    vid = lambda id, src, a, b, st="": f'<video id="{id}" src="{src}" style="{st}" data-start="{a:.3f}" data-duration="{min(b, dur) - a:.3f}" data-media-start="0" data-track-index="{{tr}}" muted playsinline></video>'
    track = [0]
    def V(*x): track[0] += 1; return vid(*x).replace("{tr}", str(10 + track[0] % 8))
    for k, s in enumerate(S):
        nx = S[k + 1] if k + 1 < len(S) else None; off = s["end"] + (TAIL if nx and nx["tr"] not in ("cut", "flash", "glitch", "dip") else .12 if nx and nx["kind"] in ("box", "card") else 0); D = min(off, dur) - s["t"]; nm = f"line {s['n']}"; kind = s["kind"]; ban = ep.get("ban", [])
        src = lambda j, W, H: film.clip(d, s["src"][j][0], s["src"][j][1], D, W, H, s["crop"][0] if "crop" in s else s["cx"] if s["cx"] is not None else film.frame(d, s["src"][j][0], W, H, s["eye"][0] if j == 0 else film.eye(d, *s["src"][j], s["src"][j][1] + D)[0], (W / 2, H * .42))[0], nm, ban, warn, s["crop"][1] if "crop" in s else None); on = f'on("#f{k}",{s["t"]:.3f},{min(off, dur):.3f});'; P = angles(s, beats, hosted); ends = P[1:] + [s["end"]]; scenes += P
        if kind == "host":
            if s["src"]: stage.append(f'<div class="bgf" id="f{k}">{V(f"v{k}", src(0, 1080, 1920), s["t"], off)}</div>'); js.append(on)
        elif kind == "text":
            T = s["text"]; body.append(f'<div class="f txt t{k % 3}" id="f{k}"><div class="rays"></div><div class="tw">' + "".join(f'<div class="tl"><span data-fit="820">{esc(x)}</span></div>' for x in T) + "</div></div>"); js.append(on + f'ft("#f{k} .rays",{{rotation:0,scale:1}},{{rotation:30,scale:1.2,duration:{D:.3f},ease:"none"}},{s["t"]:.3f});ft("#f{k} .tw",{{scale:.94}},{{scale:1.1,duration:{D:.3f},ease:"none"}},{s["t"]:.3f});')
            for j in range(len(T)): js.append(f'ft("#f{k} .tl:nth-child({j + 1}) span",{{y:190,rotation:{6 if j % 2 else -6},opacity:0}},{{y:0,rotation:0,opacity:1,duration:.32,ease:"back.out(1.8)"}},{s["t"] + .05 + j * min(.35, (s["end"] - s["t"]) / 4):.3f});'); sfx.append((s["t"] + .05 + j * min(.35, (s["end"] - s["t"]) / 4), "hit", .6))
        elif kind == "split":
            body.append(f'<div class="f full" id="f{k}">' + "".join(f'<div class="half h{j}"><div class="cam">{V(f"v{k}{j}", src(j, 1080, 960), s["t"], off)}</div></div>' for j in (0, 1)) + '<div class="seam"></div></div>'); js.append(on)
            for j in (0, 1): js.append(f'ft("#f{k} .h{j}",{{x:{-1080 if j == 0 else 1080}}},{{x:0,duration:.34,ease:"power3.out"}},{s["t"]:.3f});ft("#f{k} .h{j} .cam",{{scale:1.02}},{{scale:1.14,duration:{D:.3f},ease:"none"}},{s["t"]:.3f});')
            sfx.append((s["t"], "whoosh", .8))
        elif kind == "card":
            I = load(f"{d}/film/{s['src'][0][0]}.json")["area"] if os.path.exists(f"{d}/film/{s['src'][0][0]}.json") else [0, 0, 16, 9]; W, H = (940, 940 * 10 // 16 // 2 * 2) if I[2] > I[3] * 1.2 else (700, 940); body.append(f'<div class="f full" id="f{k}"><div class="blur">{V(f"b{k}", src(0, 540, 960), s["t"], off)}</div><div class="cd" style="width:{W}px;height:{H}px;left:{(1080 - W) // 2}px;top:{max(130, 560 - H // 2)}px"><div class="cam">{V(f"v{k}", src(0, W, H), s["t"], off)}</div></div></div>'); z = 1 if k % 2 else -1
            js.append(on + f'ft("#f{k} .cd",{{y:1300,rotation:{z * 16},rotationY:{z * 40}}},{{y:0,rotation:{z * 2.5},rotationY:{z * 12},duration:.42,ease:"back.out(1.3)"}},{s["t"]:.3f});ft("#f{k} .cd",{{rotation:{z * 2.5},rotationY:{z * 12},scale:1}},{{rotation:{-z * 1.5},rotationY:{-z * 8},scale:1.07,duration:{max(.1, D - .42):.3f},ease:"none"}},{s["t"] + .42:.3f});'); sfx.append((s["t"], "whoosh", .8))
        else:
            W, H = (1080, 1920) if kind == "full" else (1080, 700)
            if kind == "box" and not hosted: body.append(f'<div class="f full" id="g{k}x"><div class="blur">{V(f"b{k}", src(0, 540, 960), s["t"], off)}</div></div>'); js.append(on.replace(f"#f{k}", f"#g{k}x"))
            body.append(f'<div class="f {kind}{"" if hosted else " mid"}" id="f{k}"><div class="cam">{V(f"v{k}", src(0, W, H), s["t"], off)}</div></div>'); js.append(on)
            if kind == "box": js.append(f'ft("#f{k}",{{y:-820,rotation:{3 if k % 2 else -3}}},{{y:0,rotation:0,duration:.36,ease:"back.out(1.25)"}},{s["t"]:.3f});'); sfx.append((s["t"], "whoosh", .7))
        if kind in ("full", "box", "card") :   # camera on the footage
            base = 0
            for j, (t0, t1) in enumerate(zip(P, ends)):
                hit = any(abs(t0 - q) < .01 for q in s["punch"]); m = s["cam"] if s["cam"] in fcam + ["hold"] else fcam[fi % 6]; fi += 1; z = (1.42 if kind == "full" else 1.25) if hit else [1.0, 1.22, 1.08][j % 3]; w = t1 - t0 + (D - (s["end"] - s["t"]) if t1 == s["end"] else 0); g = min(.12, .035 * w + .02)
                A = {"in": (z, z + g, 0, 0, 0, 0), "out": (z + g + .03, z + .01, 0, 0, 0, 0), "left": (z + .1, z + .1, 1.6, -1.6, 0, 0), "right": (z + .1, z + .1, -1.6, 1.6, 0, 0), "up": (z + .1, z + .12, 0, 0, 1.6, -1.6), "tilt": (z + .12, z + .2, 0, 0, 0, 0), "hold": (z, z, 0, 0, 0, 0)}[m]; r = (-1.6, 1.6) if m == "tilt" else (0, 0); e = f"#f{k} .cam"; u = (t0 - s["t"]) / max(.1, s["end"] - s["t"])
                if kind == "card": s["P"] = s["P1"] = (W / 2, H * .42)
                px, py = (s["P"][q] + (s["P1"][q] - s["P"][q]) * u for q in (0, 1)); zm = min(A[0], A[1]); tgt = (px, py) if kind == "card" else s["to"]
                ox = min(px * (zm - 1), max(-(W - px) * (zm - 1), tgt[0] - px)); oy = min(py * (zm - 1), max(-(H - py) * (zm - 1), tgt[1] - py)); kind == "card" or sees.append((t0, px + ox, py + oy + ((70 if hosted else 520) if kind == "box" else 0)))   # zoom around the eye point and ease it to where the eye already is
                if A[2] or A[4]: ox = oy = 0
                js.append(f'ft("{e}",{{transformOrigin:"{px:.0f}px {py:.0f}px",x:{ox:.0f},y:{oy:.0f},scale:{A[0]:.3f},xPercent:{A[2]},yPercent:{A[4]},rotation:{r[0]}}},{{scale:{A[1]:.3f},xPercent:{A[3]},yPercent:{A[5]},rotation:{r[1]},duration:{w:.3f},ease:"{"none" if w < 1 else "sine.out"}"}},{t0:.3f});')
                if j or s["tr"] == "cut": js.append(f'ft("{e}>video",{{scale:{1.16 if hit else 1.07}}},{{scale:1,duration:{.24 if hit else .3},ease:"power3.out"}},{t0:.3f});')   # every cut lands with a small settle
        if hosted and kind in ("host", "box", "card", "split"):   # camera on the character's room
            for j, (t0, t1) in enumerate(zip(P, ends)):
                hit = any(abs(t0 - q) < .01 for q in s["punch"]); m = "close" if hit else s["cam"] if s["cam"] in hcam else (hcam[hi % 4] if kind == "host" else "base"); hi += kind == "host"; w = t1 - t0 + TAIL
                z0, z1, x, y, r = {"base": (1.0, 1.045, 0, 0, 0), "wide": (1.0, 1.06, 0, 0, 0), "close": (1.5, 1.6, 0, 1090 - mouthy, 0), "side": (1.2, 1.26, 130 if s["from"][0] >= 540 else -130, 1180 - mouthy, 0), "low": (1.3, 1.36, -30, 1130 - mouthy, -3.5 if hi % 8 < 4 else 3.5)}[m]
                js.append(f'ft("#stage",{{scale:{z0},x:{x},y:{y:.0f},rotation:{r}}},{{scale:{z1},x:{x * .7:.0f},y:{y:.0f},rotation:{r * .6:.2f},duration:{w:.3f},ease:"none"}},{t0:.3f});ft("#back",{{xPercent:{2 if j % 2 else -2}}},{{xPercent:{-2 if j % 2 else 2},duration:{w:.3f},ease:"none"}},{t0:.3f});')
                if kind == "host": sees.append((t0, 540 + x, mouthy + y - 150 * z0))
        if kind in ("card", "split", "text"): sees += [(t0, *s["to"]) for t0 in P]
        if k:
            p = S[k - 1]; lay = lambda q, n: f"#f{n}" if q["kind"] in ("full", "split", "text", "card") else None; o, n_ = lay(p, k - 1) or "#room", lay(s, k) or "#room"; t = s["t"]
            if s["tr"] != "cut" and not (o == n_ and s["tr"] not in ("flash", "glitch")): js.append(f'TR.{s["tr"]}({voice.json.dumps(o)},{voice.json.dumps(n_)},{t:.3f},"{s["from"][0]:.0f}px {s["from"][1]:.0f}px","{s["see"][0]:.0f}px {s["see"][1]:.0f}px");')
            if p["kind"] == "box" and s["kind"] != "box": js.append(f'ft("#f{k - 1}",{{y:0}},{{y:-860,duration:.2,ease:"power2.in"}},{t:.3f});') if off and s["tr"] != "cut" else None
            if s["tr"] != "cut": sfx.append((t - .02, {"flash": "pop", "glitch": "static", "dip": "whoosh"}.get(s["tr"], "whoosh"), .9))
    # the character: one figure per pose and place, nodding with the phrases
    figs = {}; marks = sorted({s["t"] for s in S} | {l["t0"] - .05 for l in L[1:]}); last = None
    for a, b in zip(marks, marks[1:] + [dur]):
        s = [x for x in S if x["t"] <= a + 1e-6][-1]; l = [x for x in L if x["t0"] - .06 <= a + 1e-6 or x is L[0]][-1]; n = L.index(l); w = l["who"]
        if b - a < .01: continue
        if not pics[w]:   # a voice with no picture: the first character stays on screen and listens
            if s["kind"] == "full" or not hosted: continue
            w = next(q for q in names if pics[q])
        pose = s["pose"] or (w == l["who"] and ep["lines"][n].get("pose")) or next(iter(pics[w]))
        if pose not in pics[w]: stop(f"line {n + 1}: {w} has no pose '{pose}' (has {', '.join(pics[w])})")
        T = figs.setdefault((w, pose, "big"), [])
        if s["kind"] in ("full", "card") and not s["solo"] and s["end"] - s["t"] > 1.1: figs.setdefault((w, pose, "small"), []).append((a, b, w != last or s["t"] == a))
        x = S.index(s); cover = s["kind"] in ("full", "card", "split", "text"); T.append((a, b, False, cover)); last = w
    ids = 0
    for (w, pose, size), T in figs.items():
        f = f"{host.place(w)}/{pose}"; m = load(f + ".json") if os.path.exists(f + ".json") else None; src = f"{w}-{pose}.png"
        if not T: continue
        if not os.path.exists(f + ".png"): stop(f"missing picture {f}.png")
        shutil.copy(f + ".png", f"{B}/{src}"); side = "left" if names.index(w) % 2 else "right"; j = ids; ids += 1
        (stage if size == "big" else body).append(f'<div class="fig {size} {side} who{names.index(w)}" id="g{j}"><div>{host.figure(src, m, color=cast[w].get("line", "#2b1620"))}</div></div>')
        for a, b, new, *_ in T: js.append(f'on("#g{j}",{a:.3f},{b:.3f});' + (f'ft("#g{j}",{{y:620}},{{y:0,duration:.3,ease:"back.out(1.5)"}},{a:.3f});' if new else ""))
        for q, t in enumerate(beats):
            if any(a - .05 <= t < b - .2 for a, b, *_ in T): js.append(f'ft("#g{j}>div",{{rotation:{1.1 if q % 2 else -1.1},scaleY:.975}},{{rotation:{-.7 if q % 2 else .7},scaleY:1,duration:.34,ease:"back.out(2.4)"}},{t:.3f});')
    for w, M in voice.mouths(L, dur).items(): q = names.index(w); js.append(f'{voice.json.dumps(M, separators=(",", ":"))}.forEach(c=>tl.set("#root",{{attr:{{"data-m{q}":c[1]}}}},c[0]));')
    n = 0
    for k, l in enumerate(L):
        G = C[k]; st = [l["t0"]] + [l["ct"][g[0][0]] for g in G[1:]] + [L[k + 1]["t0"] if k + 1 < len(L) and L[k + 1]["t0"] - l["t1"] < .4 else l["t1"] + .2]
        for g, t, u in zip(G, st, st[1:]):
            s = [s for s in S if s["t"] <= t + .1][-1]; kind = s["kind"]
            if kind == "text": continue
            cls = "full" if kind in ("full", "card", "split") else kind if hosted else "mid"; body.append(f'<div class="cap {cls}" id="c{n}"><span data-fit="860" style="color:{cast[l["who"]].get("color", "#fff")}">{"".join(h for _, h in g)}</span></div>'); js.append(f'on("#c{n}",{t:.3f},{max(u, t + .05):.3f});'); n += 1
            for j, (x, h) in enumerate(g): js.append(f'ft("#c{n - 1} i:nth-child({j + 1})",{{opacity:0,y:26,scale:.8}},{{opacity:1,y:0,scale:1,duration:.13,ease:"back.out(2.2)"}},{max(t, min(l["ct"][x] - .04, u - .1)):.3f});')
    for k, j, l, kind, A, t in OV:
        end = min(max(l["t1"], t + 1.1), dur); id = f"o{k}-{j}"
        if kind == "stamp": h, an, so = f'<div class="stamp" data-fit="760">{A[0]}</div>', 'scale:2.8,rotation:-14},{scale:1,rotation:-5,duration:.17,ease:"power4.in"', "hit"; js.append(f'shake({t + .17:.3f},.7);')
        elif kind == "tag": h, an, so = f'<div class="tag" data-fit="900"><b>{A[0]}</b>{"<br><em>" + A[1] + "</em>" if len(A) > 1 else ""}</div>', 'x:-900},{x:0,duration:.36,ease:"back.out(1.2)"', "whoosh"
        elif kind == "score" and len(A) > 1: h, an, so = '<div class="score">' + "".join(f'<div><b>{x.split(" ", 1)[0]}</b>{x.split(" ", 1)[-1]}</div>' for x in A) + "</div>", 'scale:.3,y:-120},{scale:1,y:0,duration:.34,ease:"back.out(2)"', "pop"
        elif kind == "shake": js.append(f'shake({t:.3f},1);'); sfx.append((t, "hit")); continue
        elif kind == "sound": sfx.append((t - (1.15 if A[0] == "riser" else 0), A[0])); continue
        else: stop(f"line {k + 1}: unknown fx '{kind}' (stamp, tag, score, zoom, shake, sound)")
        ey = [y for q, x, y in sees if q <= t + .05][-1:] or [700]; top = {"stamp": 150, "score": 150, "tag": 560 if hosted else 300}[kind]
        if abs(top + 110 - ey[0]) < 230: top = max([150, 560, 880], key=lambda v: (abs(v + 110 - ey[0]) >= 230, -v))   # overlays leave the eye point free
        body.append(f'<div class="ov {kind}s" id="{id}" style="top:{top}px">{h}</div>'); js.append(f'on("#{id}",{t:.3f},{end:.3f});ft("#{id}>div",{{{an}}},{t:.3f});ft("#{id}",{{scale:1}},{{scale:0,duration:.14,ease:"power2.in"}},{end - .14:.3f});'); sfx.append((t + (.15 if kind == "stamp" else 0), so))
    bg = ch.get("backdrop"); ac = ch.get("accent", "#ffd23f")
    if bg: shutil.copy(os.path.join(STUDIO, bg), f"{B}/backdrop{os.path.splitext(bg)[1]}"); bgcss = f'url("backdrop{os.path.splitext(bg)[1]}") center/cover'
    else: bgcss = f"radial-gradient(circle at 50% 45%,color-mix(in srgb,{ac} 45%,#1a1030),#120a20 75%)"
    css = CSS % dict(bg=bgcss, ac=ac, low=low, my=f"{mouthy:.0f}", tag=560 if hosted else 300) + "\n".join(f'#root[data-m{q}="{c}"] .who{q} .m{c}{{opacity:1}}' for q in range(len(names)) for c in "XMSOEA")
    host.page(B, 1080, 1920, "\n".join(['<div id="world"><div id="room"><div id="stage"><div id="back"></div>'] + stage + ["</div></div>"] + body + ['</div><div id="bar"></div><div id="white"></div>', f'<audio id="snd" src="sound.wav" data-start="0" data-duration="{dur:.3f}" data-track-index="50" data-volume="1"></audio>']), round(dur, 3), JS + "\n".join(js), css)
    p = f"{B}/index.html"; s = open(p, encoding="utf-8").read().replace('<div id="root"', '<div id="root" ' + " ".join(f'data-m{q}="X"' for q in range(len(names))), 1); open(p, "w", encoding="utf-8").write(s)
    mu = ch.get("music") if ep.get("music") is None else ep["music"]; voice.mix(d, L, sfx, dur, os.path.join(STUDIO, mu) if mu else None, ch.get("music_db", -22), ep.get("ambience", ch.get("ambience")))
    live = {os.path.basename(x) for x in re.findall(r'src="(clip/[^"]+)"', s)}
    for f in os.listdir(f"{B}/clip"):
        if f.removesuffix(".dark") not in live: os.remove(f"{B}/clip/{f}")
    scenes = sorted(set(scenes)); same = sum(1 for s in S if s["kind"] == "host" and not s["src"]); longest = max(b - a for a, b in zip(scenes, scenes[1:] + [dur]))
    if same > len(S) * .34: warn.append(f"{same} of {len(S)} shots are the character in the same room; give some of them footage ('host A 3') or use full, card, split, text")
    sees.sort(); far = [(a[0], b[0], ((a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2) ** .5) for a, b in zip(sees, sees[1:])]; hard = {round(s["t"], 3) for s in S if s["tr"] == "cut"}
    for _, t, q in far:
        if q > 480 and round(t, 3) in hard: warn.append(f"{t:.1f}s: the eye has to jump {q / 19.2:.0f}% of the screen on a hard cut; use eye=, cx= or a moving transition")
    quick = sum(1 for a, b in zip(scenes, scenes[1:] + [dur]) if b - a < 1.2)
    if quick > len(scenes) * .2: warn.append(f"{quick} pictures stay under 1.2s; people cannot follow. Use fewer shots per line")
    if longest > 5.5: warn.append(f"one picture stays {longest:.1f}s; add a shot or 'zoom @word'")
    save(f"{d}/cache/timing.json", dict(dur=dur, shots=[[a, b, next((x, y) for q, x, y in reversed(sees) if q <= a + .02)] for a, b in zip(scenes, scenes[1:] + [dur])], lines=[[l["t0"], l["t1"]] for l in L])); print(f"{i}: {dur:.1f}s, {len(L)} lines, {len(S)} shots, {len(scenes)} camera angles (new picture every {dur / len(scenes):.1f}s, eye moves {sum(q for *_, q in far) / max(1, len(far)) / 19.2:.0f}% of the screen per cut)"); [print("WARN", x) for x in dict.fromkeys(warn)]
    return d, ep, ch
def credits(d, ep):
    """Names that free licences ask for, added to the caption."""
    used = {m for e in ep["lines"] for r in ([e["show"]] if isinstance(e.get("show"), str) else e.get("show") or []) for m in re.findall(r"\b([A-Z]\w*) [\d.]+", r.split("|")[0])} | {k for k, _ in (x for e in ep["lines"] for r in ([e["see"]] if isinstance(e.get("see"), str) else e.get("see") or []) for x in (parse(r, "")["src"] if not r.startswith("close") else []))}; out = []
    for k in sorted(used):
        c = (load(f"{d}/film/{k}.json") if os.path.exists(f"{d}/film/{k}.json") else {}).get("credit")
        if c and c["lic"].startswith("CC BY"): out.append(f"{c['by']} ({c['lic']}) {c['page']}")
    return "\n\nVideo: " + "; ".join(out) if out else ""
JS = """const ft=(s,a,b,t)=>tl.fromTo(s,a,{...b,immediateRender:false},t), on=(s,a,b)=>{tl.set(s,{opacity:1},a);tl.set(s,{opacity:0},b)};
const D=%.2f, rest=(o,t)=>{if(o=="#room")tl.set(o,{x:0,y:0,scale:1,rotation:0,opacity:1,filter:"none",clipPath:"none"},t+D+.01)};
const move=(o,n,t,x,y)=>{const z={duration:D,ease:"power3.inOut"};ft(o,{x:0,y:0,filter:"blur(0px)"},{x:-x,y:-y,filter:"blur(16px)",...z},t);ft(n,{x:x,y:y,filter:"blur(16px)"},{x:0,y:0,filter:"blur(0px)",...z},t);rest(o,t)};
const TR={whipl:(o,n,t)=>move(o,n,t,1080,0),whipr:(o,n,t)=>move(o,n,t,-1080,0),pushu:(o,n,t)=>move(o,n,t,0,1920),
zoom:(o,n,t,p,q)=>{ft(o,{transformOrigin:p,scale:1,opacity:1,filter:"blur(0px)"},{scale:2.1,opacity:n=="#room"?0:1,filter:"blur(12px)",duration:D,ease:"power2.in"},t);if(n!="#room")tl.set(n,{opacity:0},t+.001);ft(n,{transformOrigin:q,scale:n=="#room"?.8:1.6,opacity:n=="#room"?1:0},{scale:1,opacity:1,duration:D,ease:"power3.out"},t+.08);rest(o,t)},
spin:(o,n,t,p,q)=>{ft(o,{transformOrigin:p,scale:1.1,rotation:0,filter:"blur(0px)"},{scale:1.9,rotation:50,opacity:n=="#room"?0:1,filter:"blur(14px)",duration:D*.6,ease:"power2.in"},t);if(n!="#room")tl.set(n,{opacity:0},t+.001);tl.set(n,{opacity:1},t+D*.5);ft(n,{transformOrigin:q,scale:1.9,rotation:-50,filter:"blur(14px)"},{scale:1,rotation:0,filter:"blur(0px)",duration:D*.8,ease:"power3.out"},t+D*.5);rest(o,t)},
wipe:(o,n,t)=>{const z={duration:D,ease:"power2.inOut"};if(n=="#room")ft(o,{clipPath:"inset(0%% 0%% 0%% 0%%)"},{clipPath:"inset(0%% 100%% 0%% 0%%)",...z},t);else{ft(n,{clipPath:"inset(0%% 0%% 0%% 100%%)"},{clipPath:"inset(0%% 0%% 0%% 0%%)",...z},t)}ft("#bar",{x:1080,opacity:1},{x:-90,...z},t);tl.set("#bar",{opacity:0},t+D)},
flash:(o,n,t)=>{ft("#white",{opacity:.95},{opacity:0,duration:.3},t)},dip:(o,n,t)=>{ft(n,{filter:"brightness(0)"},{filter:"brightness(1)",duration:.35},t)},
glitch:(o,n,t)=>{shake(t,1);[90,200,300,0].forEach((h,i)=>tl.set("#world",{filter:h?`hue-rotate(${h}deg) contrast(1.5)`:"none"},t+i*.07))}};
const shake=(t,k)=>[18,-15,11,-8,4,0].forEach((x,i)=>tl.set("#world",{x:x*k,y:-x*k*.6},t+i*.042));
""" % TAIL
CSS = """#world,#room,#stage,.f,.cam,.blur{position:absolute;inset:0} #world{overflow:hidden} #stage{transform-origin:540px %(my)spx} #back{position:absolute;inset:-260px;background:%(bg)s} .bgf,.f,.fig,.cap,.ov{position:absolute;opacity:0}
.bgf{inset:-200px} .bgf video{filter:brightness(.6)} .f{overflow:hidden} video{position:absolute;inset:0;width:100%%;height:100%%;object-fit:cover} .cam{transform-origin:50%% 38%%}
.full:not(.cap):after{content:"";position:absolute;inset:55%% 0 0;background:linear-gradient(transparent,rgba(8,4,16,.6))} .box.f{inset:auto;left:0;top:70px;width:1080px;height:700px;box-shadow:0 0 0 6px #14051f,0 24px 40px rgba(0,0,0,.6)} .box.mid{top:520px}
.blur{filter:blur(26px) brightness(.5);transform:scale(1.2)} .cd{position:absolute;overflow:hidden;border:14px solid #fff;border-radius:26px;box-shadow:0 40px 80px rgba(0,0,0,.6);transform-origin:50%% 50%%} #world .f{perspective:1500px}
.half{position:absolute;left:0;width:1080px;height:960px;overflow:hidden} .h0{top:0} .h1{top:960px} .seam{position:absolute;left:0;top:953px;width:1080px;height:14px;background:%(ac)s}
.txt{background:%(ac)s} .txt.t1{background:#14051f} .txt.t2{background:#d3122f} .rays{position:absolute;inset:-60%%;background:repeating-conic-gradient(rgba(255,255,255,.13) 0 9deg,transparent 9deg 18deg)} .tw{position:absolute;inset:0;display:flex;flex-direction:column;justify-content:center;align-items:center} .tl{line-height:1.32} .tl span{display:inline-block;white-space:nowrap;font-size:140px;color:#fff;-webkit-text-stroke:22px #14051f;paint-order:stroke fill} .tl:nth-child(2) span{color:%(ac)s} .t0 .tl:nth-child(2) span{color:#ff5a6b}
.fig>div{position:relative;height:100%%;transform-origin:50%% 100%%;filter:drop-shadow(0 8px 14px rgba(0,0,0,.45))} .fig.big{height:1330px;width:1080px;top:800px;left:0} .fig.big>div{height:1130px;width:fit-content;margin:0 auto} .fig.small{height:600px;bottom:-20px} .small.right{right:10px} .small.left{left:10px}
.cap{left:0;width:1080px;top:%(low)spx;text-align:center;font-size:68px;line-height:1.4;z-index:9} .cap.full{top:1150px} .cap.mid{top:1270px} .cap span{display:inline-block;white-space:pre;-webkit-text-stroke:15px #14051f;paint-order:stroke fill;filter:drop-shadow(0 6px 0 rgba(0,0,0,.5))} .cap i{display:inline-block;font-style:normal} .cap .h{color:%(ac)s}
.ov{left:0;width:1080px;z-index:8;top:150px;display:flex;justify-content:center} .stamp{font-size:84px;line-height:1.45;white-space:nowrap;color:#ff3b4d;border:9px solid;border-radius:18px;padding:0 36px;background:rgba(18,6,28,.88)}
.tags{justify-content:flex-start;top:%(tag)spx} .tag{font-size:56px;line-height:1.35;white-space:nowrap;background:#14051f;border-left:14px solid %(ac)s;padding:8px 34px 12px} .tag b{color:%(ac)s} .tag em{font-style:normal;font-size:.62em}
.score{display:flex;gap:30px} .score div{background:#14051f;border:6px solid %(ac)s;border-radius:26px;padding:12px 40px;text-align:center;font-size:40px} .score b{display:block;font-size:88px;line-height:1.25;color:%(ac)s}
#white{position:absolute;inset:0;background:#fff;opacity:0;z-index:7} #bar{position:absolute;top:0;left:0;width:90px;height:1920px;background:%(ac)s;opacity:0;z-index:7}
"""
def painted(d, ep, ch, c):
    """Cover of the cine look: a large character (or footage), the same lettering as in the film."""
    import cine
    C = f"{d}/cover"; os.makedirs(C, exist_ok=True); a, b_, e = (lambda s: (s[0], s[2], s[5]))(cine.MOOD[ep.get("mood", ch.get("mood", "night"))][0]); rgb = lambda v: "rgb(%d,%d,%d)" % tuple(int(255 * x) for x in v); ac = ch.get("accent", "#ffd23f")
    b = [f'<div style="position:absolute;inset:0;background:linear-gradient(0deg,{rgb(b_)},{rgb(a)} 85%)"></div>', f'<div style="position:absolute;left:-60px;top:560px;width:1200px;height:1200px;background:radial-gradient(closest-side,{ac}88,transparent)"></div>']; bd = ep.get("backdrop", ch.get("backdrop"))
    if bd: shutil.copy(os.path.join(STUDIO, bd), f"{C}/bg{os.path.splitext(bd)[1]}"); b.append(f'<img src="bg{os.path.splitext(bd)[1]}" alt="" style="position:absolute;inset:0;width:1080px;height:1920px;object-fit:cover;filter:blur(7px) brightness(.72)">')
    K = [(n, k) for n, k in ch["cast"].items() if k.get("poses")][:2]
    for q, (n, k) in enumerate(K):
        p = c.get("poses", {}).get(n) or next(iter(k["poses"])); f = f"{host.place(n)}/{p}"; F = load(f + ".face.json"); shutil.copy(f + ".big.png", f"{C}/{n}.png"); z = (720 if len(K) == 1 else 430) / F["head"]; cx = 540 if len(K) == 1 else 285 + 510 * q
        b.append(f'<img src="{n}.png" alt="" style="position:absolute;width:{756 * z:.0f}px;left:{cx - (756 - F["neck"][0] if q else F["neck"][0]) * z:.0f}px;top:{1290 - F["neck"][1] * z:.0f}px;filter:drop-shadow(0 0 34px #0009){";transform:scaleX(-1)" if q else ""}">')
    b.append('<div style="position:absolute;inset:0;background:linear-gradient(#0a0722cc,transparent 34%,transparent 62%,#0a0722dd 88%)"></div>'); T = c["text"][:3]
    row = lambda t: f'<div><span data-fit="940" style="display:inline-block;white-space:nowrap;padding:0 24px;font-family:{"Big" if "*" in t else "Small"};font-size:{210 if "*" in t else 120}px;color:{ac if "*" in t else "#fff"};-webkit-text-stroke:26px #141a44;paint-order:stroke fill;filter:drop-shadow(0 8px 14px #0008)">{esc(t.replace("*", ""))}</span></div>'
    b.append('<div style="position:absolute;top:130px;width:1080px;text-align:center;line-height:1.32">' + "".join(map(row, T)) + "</div>")
    for f in ("Mitr-Bold", "Mali-Bold"): shutil.copy(f"{ROOT}/fonts/{f}.ttf", C)
    host.page(C, 1080, 1920, "\n".join(b), 1, css='@font-face{font-family:"Big";src:url("Mitr-Bold.ttf")}@font-face{font-family:"Small";src:url("Mali-Bold.ttf")}'); host.shot(C, 0, f"{d}/out/cover.png")
def cover(d, ep, ch):
    c = ep.get("cover")
    if not c: return print("no cover in episode.json")
    if not c.get("film") and not any(k.get("poses") for k in ch["cast"].values()):   # nobody to show: the first footage of the clip
        m = re.search(r"\b([A-Z]\w*) ([\d.]+)", " ; ".join(x.split("|")[0] for e in ep["lines"] for f in ("see", "show") for x in ([e[f]] if isinstance(e.get(f), str) else e.get(f) or [])))
        if m: c = {**c, "film": m[1], "at": float(m[2]) + .5}
    if not c.get("film"): return painted(d, ep, ch, c)
    I = load(f"{d}/film/{c['film']}.json"); x, y, w, h = I["area"]; im = film.grab(f"{d}/film/{c['film']}.mp4", c["at"]).crop((x, y, x + w, y + h)); cw = min(w, h * 9 / 16 * 1.25); X = min(w - cw, max(0, w * c.get("cx", film.look(np.asarray(im), np.asarray(im))[0]) / 100 - cw / 2))
    im = im.crop((int(X), 0, int(X + cw), h)).resize((1080, round(h * 1080 / cw))); m = np.asarray(im.convert("L")).mean(); g = max(.6, min(1, np.log(95 / 255) / np.log(max(m, 5) / 255))); C = f"{d}/cover"; os.makedirs(C, exist_ok=True); im.point(lambda v: int(255 * (v / 255) ** g)).save(f"{C}/bg.jpg", quality=92)
    b = ['<img src="bg.jpg" alt="" style="position:absolute;top:0;left:0;width:1080px">', f'<div style="position:absolute;inset:0;background:linear-gradient(transparent 45%,#0d0617 78%)"></div>']
    for q, (n, k) in enumerate(ch["cast"].items()):
        if not k.get("poses") or q > 1: continue
        p = c.get("poses", {}).get(n) or next(iter(k["poses"])); f = f"{host.place(n)}/{p}"; shutil.copy(f + ".png", f"{C}/{n}.png"); mo = load(f + ".json") if os.path.exists(f + ".json") else None
        b.append(f'<div style="position:absolute;bottom:-230px;{"left" if q else "right"}:20px;height:820px">{host.figure(n + ".png", mo, only="A", color=k.get("line", "#2b1620"))}</div>')
    ac = ch.get("accent", "#ffd23f"); hl = lambda s: re.sub(r"\*(.+?)\*", rf'<b style="color:{ac}">\1</b>', esc(s))
    b.append('<div style="position:absolute;top:960px;width:1080px;text-align:center;line-height:1.3">' + "".join(f'<div><span data-fit="900" style="display:inline-block;white-space:nowrap;font-size:128px;-webkit-text-stroke:22px #14051f;paint-order:stroke fill">{hl(t)}</span></div>' for t in c["text"][:2]) + "</div>")
    if c.get("title") or ep.get("title"): b.append(f'<div style="position:absolute;top:110px;left:0"><span data-fit="900" style="display:inline-block;white-space:nowrap;background:#d3122f;padding:4px 40px 10px 60px;font-size:72px">{esc(c.get("title") or ep.get("title", ""))}</span></div>')
    host.page(C, 1080, 1920, "\n".join(b), 1, css=".m{opacity:1!important}"); host.shot(C, 0, f"{d}/out/cover.png")
