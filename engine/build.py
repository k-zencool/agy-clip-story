"""episode.json -> build/index.html. All timing comes from the spoken words."""
import os, re, shutil
import numpy as np
from common import *
import film, host, voice
FX = {"cut", "whip", "flash", "dip", "glitch"}
def esc(s): return s.replace("&", "&amp;").replace("<", "&lt;")
def when(l, word, name):
    if not word: return l["t0"]
    i = l["text"].find(voice.plain(word))
    if i < 0: stop(f"{name}: '@{word}' is not in the line: {l['text']}")
    return l["ct"][i]
def parse(s, name):
    """'full A 12.5 cx=40 fx=whip @word' | 'box A 12.5' | 'host pose=angry'"""
    s, _, word = s.partition("@"); p = s.split(); o = dict(x.split("=", 1) for x in p if "=" in x); q = [x for x in p if "=" not in x]
    if not q or q[0] not in ("full", "box", "host") or (q[0] != "host" and len(q) != 3) or set(o) - {"cx", "fx", "pose"} or o.get("fx", "cut") not in FX: stop(f"{name}: cannot read shot '{s.strip()}'")
    try: return dict(kind=q[0], key=q[1] if len(q) == 3 else None, at=float(q[2]) if len(q) == 3 else 0, cx=float(o.get("cx", 50)), fx=o.get("fx", "cut"), pose=o.get("pose"), word=word.strip())
    except ValueError: stop(f"{name}: bad number in '{s.strip()}'")
def words(text, lang):
    if lang == "th":
        from pythainlp.tokenize import word_tokenize
        w = word_tokenize(text, engine="newmm")
    elif lang in ("ja", "zh"): w = list(text)
    else: w = re.findall(r"\S+|\s+", text)
    return w
def width(s): return len(re.sub(r"[\u0e31\u0e34-\u0e3a\u0e47-\u0e4e\s]", "", s))
def captions(say, lang):
    """Short groups; '|' in the line forces a break, *word* is highlighted. -> [(char index, html)]"""
    hot, text, brk, on = [], "", set(), False
    for c in re.sub(r"\s+", " ", say).strip():
        if c == "*": on = not on
        elif c == "|": brk.add(len(text))
        else: text += c; hot.append(on)
    mx = {"th": 11, "ja": 9, "zh": 8}.get(lang, 15); G = []; s = i = 0
    for w in words(text, lang):
        if i > s and (any(s < b <= i for b in brk) or width(text[s:i] + w) > mx or (text[i - 1] == " " and width(text[s:i]) >= 5)): G.append((s, i)); s = i
        i += len(w)
    G.append((s, len(text))); out = []
    if len(G) > 1 and width(text[G[-1][0]:]) < 4 and G[-1][0] not in brk: b = G.pop()[1]; G[-1] = (G[-1][0], b)
    for a, b in G:
        if not text[a:b].strip(): continue
        h = ""; 
        for k in range(a, b): h += ("<b>" if hot[k] and (k == a or not hot[k - 1]) else "") + esc(text[k]) + ("</b>" if hot[k] and (k == b - 1 or not hot[k + 1]) else "")
        out.append((a, h.strip()))
    return out
def build(i):
    d, ep = episode(i); ch = channel(); cast = ch["cast"]; lang = ch.get("lang", "th"); B = f"{d}/build"; os.makedirs(f"{B}/clip", exist_ok=True)
    L, dur = voice.speak(d, ep, ch); warn = []; sfx = []; js = []; body = []; pics = {w: c.get("poses") for w, c in cast.items()}; hosted = any(pics.values())
    S = []   # every picture change: time, kind, footage
    for n, (l, e) in enumerate(zip(L, ep["lines"]), 1):
        raw = [e["see"]] if isinstance(e.get("see"), str) else e.get("see") or []; P = [parse(x, f"line {n}") for x in raw]
        if not P and (hosted or n > 1): P = [parse("host", "")] if hosted else []
        for k, p in enumerate(P):
            if p["kind"] == "host" and not hosted: stop(f"line {n}: this channel has no character, so 'host' has nothing to show")
            t = when(l, p["word"], f"line {n}") if p["word"] else l["t0"] + (l["t1"] - l["t0"]) * k / len(P)
            S.append(dict(p, t=0 if not S else max(0, t - .05), n=n))
    if not S: stop("line 1 needs a shot in 'see'")
    for a, b in zip(S, S[1:]):
        if b["t"] <= a["t"] + .2: stop(f"line {b['n']}: shot starts {b['t'] - a['t']:.2f}s after the one before; leave at least 0.2s")
    for k, s in enumerate(S):
        s["end"] = S[k + 1]["t"] if k + 1 < len(S) else dur
        if s["kind"] == "host": continue
        full = s["kind"] == "full"; D = s["end"] - s["t"]; src = film.clip(d, s["key"], s["at"], D, 1080, 1920 if full else 700, s["cx"], f"line {s['n']}", ep.get("ban", []), warn)
        v = lambda id, tr, st="": f'<video id="{id}" src="{src}" style="{st}" data-start="{s["t"]:.3f}" data-duration="{D:.3f}" data-media-start="0" data-track-index="{tr}" muted playsinline></video>'
        if not full and not hosted: body.append(f'<div class="f full sh{k}">{v(f"b{k}", 30 + k % 2, "filter:blur(30px) brightness(.5);transform:scale(1.2)")}</div>')
        body.append(f'<div class="f {s["kind"]}{"" if hosted else " mid"} sh{k}" id="f{k}">{v(f"v{k}", 10 + k % 2)}</div>')
        js.append(f'on(".sh{k}",{s["t"]:.3f},{s["end"]:.3f});tl.fromTo("#v{k}",{{scale:1}},{{scale:1.06,duration:{D:.3f},ease:"none"}},{s["t"]:.3f});')
        if s["fx"] != "cut": js.append(f'{s["fx"]}("#f{k}",{s["t"]:.3f});')
        if s["fx"] in ("whip", "flash", "glitch"): sfx.append((s["t"], {"whip": "whoosh", "flash": "pop", "glitch": "static"}[s["fx"]]))
    # one figure per character + pose + place, switched on when needed
    figs = {}; names = list(cast); marks = sorted({s["t"] for s in S} | {l["t0"] - .05 for l in L[1:]}); last = None
    for a, b in zip(marks, marks[1:] + [dur]):
        s = [x for x in S if x["t"] <= a + 1e-6][-1]; l = [x for x in L if x["t0"] - .06 <= a + 1e-6 or x is L[0]][-1]; n = L.index(l); w = l["who"]
        if b - a < .01: continue
        if not pics[w]:   # a voice with no picture: the first character stays on screen and listens
            if s["kind"] == "full" or not hosted: continue
            w = next(q for q in names if pics[q])
        pose = s["pose"] or (w == l["who"] and ep["lines"][n].get("pose")) or next(iter(pics[w]))
        if pose not in pics[w]: stop(f"line {n + 1}: {w} has no pose '{pose}' (has {', '.join(pics[w])})")
        k = (w, pose, "small" if s["kind"] == "full" else "big"); figs.setdefault(k, []).append((a, b, w != last)); last = w
    for j, ((w, pose, size), T) in enumerate(figs.items()):
        f = f"{host.place(w)}/{pose}"; m = load(f + ".json") if os.path.exists(f + ".json") else None; src = f"{w}-{pose}.png"
        if not os.path.exists(f + ".png"): stop(f"missing picture {f}.png")
        shutil.copy(f + ".png", f"{B}/{src}"); side = "left" if names.index(w) % 2 else "right"
        body.append(f'<div class="fig {size} {side} who{names.index(w)}" id="g{j}"><div>{host.figure(src, m, color=cast[w].get("line", "#2b1620"))}</div></div>')
        for a, b, new in T: js.append(f'on("#g{j}",{a:.3f},{b:.3f});' + (f'tl.fromTo("#g{j}>div",{{y:40}},{{y:0,duration:.22,ease:"back.out(2)"}},{a:.3f});' if new else ""))
    for w, C in voice.mouths(L, dur).items(): q = names.index(w); js.append(f'{voice.json.dumps(C, separators=(",", ":"))}.forEach(c=>tl.set("#root",{{attr:{{"data-m{q}":c[1]}}}},c[0]));')
    n = 0
    for k, (l, e) in enumerate(zip(L, ep["lines"])):
        G = captions(e["say"], lang); st = [l["t0"]] + [l["ct"][a] for a, _ in G[1:]] + [L[k + 1]["t0"] if k + 1 < len(L) and L[k + 1]["t0"] - l["t1"] < .4 else l["t1"] + .2]
        for (a, h), t, u in zip(G, st, st[1:]):
            kind = [s for s in S if s["t"] <= t + .1][-1]["kind"]; body.append(f'<div class="cap {kind if hosted or kind == "full" else "mid"}" id="c{n}"><span data-fit="960" style="color:{cast[l["who"]].get("color", "#fff")}">{h}</span></div>'); js.append(f'on("#c{n}",{t:.3f},{max(u, t + .05):.3f});tl.fromTo("#c{n} span",{{scale:.85}},{{scale:1,duration:.1}},{t:.3f});'); n += 1
        for j, o in enumerate([e["fx"]] if isinstance(e.get("fx"), str) else e.get("fx") or []):
            o, _, word = o.partition("@"); kind, _, txt = o.strip().partition(" "); t = when(l, word.strip(), f"line {k + 1}"); end = min(max(l["t1"], t + 1.1), dur); id = f"o{k}-{j}"; A = [esc(x.strip()) for x in txt.split("|")]
            if kind == "stamp": h, an, so = f'<div class="stamp" data-fit="940">{A[0]}</div>', 'scale:2.6,rotation:-12},{scale:1,rotation:-5,duration:.16,ease:"power4.in"', "hit"
            elif kind == "tag": h, an, so = f'<div class="tag" data-fit="900"><b>{A[0]}</b>{"<br><i>" + A[1] + "</i>" if len(A) > 1 else ""}</div>', 'x:-90},{x:0,duration:.3,ease:"power3.out"', "whoosh"
            elif kind == "score" and len(A) > 1: h, an, so = '<div class="score">' + "".join(f'<div><b>{x.split(" ", 1)[0]}</b>{x.split(" ", 1)[-1]}</div>' for x in A) + "</div>", 'scale:.6},{scale:1,duration:.25,ease:"back.out(2)"', "pop"
            elif kind == "shake": js.append(f'shake("#root",{t:.3f});'); sfx.append((t, "hit")); continue
            elif kind == "sound": sfx.append((t - (1.15 if A[0] == "riser" else 0), A[0])); continue
            else: stop(f"line {k + 1}: unknown fx '{kind}' (stamp, tag, score, shake, sound)")
            body.append(f'<div class="ov {kind}s" id="{id}">{h}</div>'); js.append(f'on("#{id}",{t:.3f},{end:.3f});tl.fromTo("#{id}>div",{{{an}}},{t:.3f});'); sfx.append((t, so))
    bg = ch.get("backdrop"); ac = ch.get("accent", "#ffd23f")
    if bg: shutil.copy(os.path.join(STUDIO, bg), f"{B}/backdrop{os.path.splitext(bg)[1]}"); bgcss = f'url("backdrop{os.path.splitext(bg)[1]}") center/cover'
    else: bgcss = f"radial-gradient(circle at 50% 45%,color-mix(in srgb,{ac} 45%,#1a1030),#120a20 75%)"
    low = min(1480, max([1270] + [int(930 + 11.3 * load(f"{host.place(w)}/{p}.json")["y"]) for w, p, z in figs if z == "big" and os.path.exists(f"{host.place(w)}/{p}.json")]))   # captions stay below the mouth
    css = f'''.back{{position:absolute;inset:0;background:{bgcss}}} .f,.fig,.cap,.ov{{position:absolute;opacity:0}} .f{{overflow:hidden}} .f video{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}}
.full.f{{inset:0}} .full.f:after{{content:"";position:absolute;inset:55% 0 0;background:linear-gradient(transparent,rgba(8,4,16,.6))}} .box.f{{left:0;top:70px;width:1080px;height:700px;box-shadow:0 0 0 6px #14051f,0 24px 40px rgba(0,0,0,.6)}} .box.mid{{top:520px}}
.fig>div{{position:relative;height:100%;filter:drop-shadow(0 8px 14px rgba(0,0,0,.45))}} .fig.big{{height:1130px;top:800px;left:0;width:1080px;display:flex;justify-content:center}} .fig.small{{height:600px;bottom:-20px}} .small.right{{right:10px}} .small.left{{left:10px}}
.cap{{left:0;width:1080px;top:{low}px;text-align:center;font-size:92px;line-height:1.4;z-index:9}} .cap.full{{top:1150px}} .cap.mid{{top:1270px}} .cap span{{display:inline-block;white-space:nowrap;-webkit-text-stroke:18px #14051f;paint-order:stroke fill;filter:drop-shadow(0 5px 0 rgba(0,0,0,.5))}} .cap b{{color:{ac}}}
.ov{{left:0;width:1080px;z-index:8;top:150px;display:flex;justify-content:center}} .stamp{{font-size:120px;line-height:1.45;white-space:nowrap;color:#ff3b4d;border:12px solid;border-radius:22px;padding:0 36px;background:rgba(18,6,28,.88)}}
.tags{{justify-content:flex-start;top:{560 if hosted else 300}px}} .tag{{font-size:76px;line-height:1.35;white-space:nowrap;background:#14051f;border-left:14px solid {ac};padding:8px 34px 12px}} .tag b{{color:{ac}}} .tag i{{font-style:normal;font-size:.62em}}
.score{{display:flex;gap:30px}} .score div{{background:#14051f;border:6px solid {ac};border-radius:26px;padding:12px 40px;text-align:center;font-size:50px}} .score b{{display:block;font-size:120px;line-height:1.25;color:{ac}}}
#white{{position:absolute;inset:0;background:#fff;opacity:0;z-index:7}}
''' + "\n".join(f'#root[data-m{q}="{c}"] .who{q} .m{c}{{opacity:1}}' for q in range(len(names)) for c in "XMSOEA")
    pre = '''const on=(s,a,b)=>{tl.set(s,{opacity:1},a);tl.set(s,{opacity:0},b)};
const whip=(s,t)=>tl.fromTo(s,{x:160,filter:"blur(14px)"},{x:0,filter:"blur(0px)",duration:.24,ease:"power3.out"},t);
const flash=(s,t)=>tl.fromTo("#white",{opacity:.9},{opacity:0,duration:.3,immediateRender:false},t);
const dip=(s,t)=>tl.fromTo(s,{filter:"brightness(0)"},{filter:"brightness(1)",duration:.35},t);
const shake=(s,t)=>{[16,-14,10,-8,4,0].forEach((x,i)=>tl.set(s,{x:x,y:-x/2},t+i*.045))};
const glitch=(s,t)=>{shake(s,t);[90,200,300,0].forEach((h,i)=>tl.set(s,{filter:h?`hue-rotate(${h}deg) contrast(1.5)`:"none"},t+i*.07))};
'''
    host.page(B, 1080, 1920, "\n".join(['<div class="back"></div>'] + body + ['<div id="white"></div>', f'<audio id="snd" src="sound.wav" data-start="0" data-duration="{dur:.3f}" data-track-index="50" data-volume="1"></audio>']), round(dur, 3), pre + "\n".join(js), css)
    p = f"{B}/index.html"; s = open(p, encoding="utf-8").read().replace('<div id="root"', '<div id="root" ' + " ".join(f'data-m{q}="X"' for q in range(len(names))), 1); open(p, "w", encoding="utf-8").write(s)
    mu = ch.get("music") if ep.get("music") is None else ep["music"]; voice.mix(d, L, sfx, dur, os.path.join(STUDIO, mu) if mu else None, ch.get("music_db", -22))
    live = {os.path.basename(x) for x in re.findall(r'src="(clip/[^"]+)"', s)}
    for f in os.listdir(f"{B}/clip"):
        if f.removesuffix(".dark") not in live: os.remove(f"{B}/clip/{f}")
    save(f"{d}/cache/timing.json", dict(dur=dur, shots=[[s["t"], s["end"], s["n"]] for s in S], lines=[[l["t0"], l["t1"]] for l in L])); print(f"{i}: {dur:.1f}s, {len(L)} lines, {len(S)} shots"); [print("WARN", x) for x in warn]
    return d, ep, ch
def cover(d, ep, ch):
    c = ep.get("cover")
    if not c: return print("no cover in episode.json")
    I = load(f"{d}/film/{c['film']}.json"); x, y, w, h = I["area"]; im = film.grab(f"{d}/film/{c['film']}.mp4", c["at"]).crop((x, y, x + w, y + h)); cw = min(w, h * 9 / 16 * 1.25); X = min(w - cw, max(0, w * c.get("cx", 50) / 100 - cw / 2))
    im = im.crop((int(X), 0, int(X + cw), h)).resize((1080, round(h * 1080 / cw))); m = np.asarray(im.convert("L")).mean(); g = max(.6, min(1, np.log(95 / 255) / np.log(max(m, 5) / 255))); C = f"{d}/cover"; os.makedirs(C, exist_ok=True); im.point(lambda v: int(255 * (v / 255) ** g)).save(f"{C}/bg.jpg", quality=92)
    b = ['<img src="bg.jpg" alt="" style="position:absolute;top:0;left:0;width:1080px">', f'<div style="position:absolute;inset:0;background:linear-gradient(transparent 45%,#0d0617 78%)"></div>']
    for q, (n, k) in enumerate(ch["cast"].items()):
        if not k.get("poses") or q > 1: continue
        p = c.get("poses", {}).get(n) or next(iter(k["poses"])); f = f"{host.place(n)}/{p}"; shutil.copy(f + ".png", f"{C}/{n}.png"); mo = load(f + ".json") if os.path.exists(f + ".json") else None
        b.append(f'<div style="position:absolute;bottom:-230px;{"left" if q else "right"}:20px;height:820px">{host.figure(n + ".png", mo, only="A", color=k.get("line", "#2b1620"))}</div>')
    ac = ch.get("accent", "#ffd23f"); hl = lambda s: re.sub(r"\*(.+?)\*", rf'<b style="color:{ac}">\1</b>', esc(s))
    b.append('<div style="position:absolute;top:960px;width:1080px;text-align:center;line-height:1.3">' + "".join(f'<div><span data-fit="1000" style="display:inline-block;white-space:nowrap;font-size:170px;-webkit-text-stroke:26px #14051f;paint-order:stroke fill">{hl(t)}</span></div>' for t in c["text"][:2]) + "</div>")
    if c.get("title") or ep.get("title"): b.append(f'<div style="position:absolute;top:110px;left:0"><span data-fit="900" style="display:inline-block;white-space:nowrap;background:#d3122f;padding:4px 40px 10px 60px;font-size:72px">{esc(c.get("title") or ep.get("title", ""))}</span></div>')
    host.page(C, 1080, 1920, "\n".join(b), 1, css=".m{opacity:1!important}"); host.shot(C, 0, f"{d}/out/cover.png")
