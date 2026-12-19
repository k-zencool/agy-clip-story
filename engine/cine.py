"""The painted look: episode.json -> build/ (window.DATA + pictures) for engine/cine/film.js. All timing comes from the spoken words."""
import hashlib, json, math, os, re, shutil
import numpy as np
from common import *
import film, host, voice
HERE = os.path.join(ROOT, "engine", "cine"); KIT = os.path.join(ROOT, "props"); MINE = os.path.join(STUDIO, "props")
MOOD = {"night": ([[.10, .13, .36], [.03, .05, .19], [.50, .27, .50], [.10, .12, .38], [1., .66, .44], [.30, .42, .74]], .8), "day": ([[.62, .80, .95], [.20, .46, .80], [.98, .80, .62], [.28, .50, .82], [1., .72, .50], [.40, .46, .78]], 0),
        "dark": ([[.10, .10, .18], [.02, .03, .08], [.20, .08, .16], [.04, .03, .10], [.30, .12, .12], [.06, .05, .13]], .6), "warm": ([[.95, .62, .42], [.36, .22, .46], [.98, .70, .46], [.50, .26, .44], [1., .80, .56], [.60, .36, .50]], 0)}
MOVES = ["drop", "fly", "pop", "rise"]; TURN = {"whip": "left", "push": "up", "zoom": "in", "spin": "in", "wipe": "right", "flash": "in", "dip": "fade", "glitch": "in", "cut": "fade"}
AIR = ["whoosh_big/reverse", "swipe/velvet", "whoosh_big/gust", "whoosh_fast/sleeve", "page/turn", "cards/shuffle", "pro_whoosh_big/tonal", "curtain/draw"]; SLAM = ["impact/slam", "stamp/press", "rim/shot", "thump/soft", "impact/suck"]; SOFT = ["pro_pop_in/airy", "drip/bloop", "pluck/kalimba", "toaster/pop", "flick/paper"]; KEYS = ["typing_key/thock", "typing_key/crisp", "typing_key/deep"]
def props():
    s = {k: dict(v, dir=KIT) for k, v in load(f"{KIT}/props.json").items() if k != "_"}
    if os.path.isdir(MINE): s.update({f[:-5]: {"about": "your own", "dir": MINE} for f in sorted(os.listdir(MINE)) if f.endswith(".webp")})
    return s
# ---- drawn mouths: which of the six is on, 12 times a second ----
SHAPE = {**dict.fromkeys("าะัำaA", (1., .15)), **dict.fromkeys("แ", (.85, .6)), **dict.fromkeys("เeE", (.62, .8)), **dict.fromkeys("ิีiIyY", (.40, 1.)), **dict.fromkeys("ึื", (.42, .5)), **dict.fromkeys("ุูuUwW", (.42, -1.)), **dict.fromkeys("โoO", (.72, -1.)), "อ": (.78, -.7), **dict.fromkeys("ไใ", (.95, .3)), "็": (.6, .3)}
def mouths(l):
    """-> opening at 48/s, and the mouth per 1/12 s: 0 closed, 1 small, 2 AH, 3 EE, 4 OH, 5 OO"""
    x, t, SR = l["x"], l["t0"], voice.SR; n = int(len(x) / SR * 48) + 1; ct = l["ct"]; rms = lambda a, b: np.sqrt((x[max(0, a):b] ** 2).mean() + 1e-12) if b > 0 and a < len(x) else 0
    e = np.array([rms(k * SR // 48 - 500, k * SR // 48 + 900) for k in range(n)]); e = np.clip(e / np.percentile(e, 92), 0, 1); e = np.where(e < .10, 0, (e - .10) / .9) ** .8; amp, wid, shut = np.full(n, .62), np.zeros(n), np.ones(n)
    for j, ch in enumerate(l["text"]):
        a = int((ct[j] - t) * 48); b = int(((ct[j + 1] if j + 1 < len(ct) else ct[j] + .12) - t) * 48) + 1
        if ch in SHAPE: a2, b2 = max(0, a - 2), min(n, b + 4); amp[a2:b2], wid[a2:b2] = SHAPE[ch]
        if ch in "มบปพผฟmbpfvMBPFV": shut[max(0, a - 1):min(n, max(b, a + 3))] = .12
    g = lambda s: (lambda q: q / q.sum())(np.exp(-.5 * (np.arange(-9, 10) / s) ** 2)); sm = lambda v, s: np.convolve(np.pad(v, 9, "edge"), g(s), "valid")
    e = sm(e, 1.6) * sm(amp, 2.4) * sm(shut, 1.1); w = sm(wid, 2.8); e = np.clip(np.roll(e, -2), 0, 1); e[-3:] = 0; e = sm(np.where(e < .05, 0, e), .9); M = []   # lips lead the sound by about 40 ms
    for q in range(int(len(x) / SR * 12) + 1):
        k = min(n - 1, q * 4 + 1); v, u = float(e[k:k + 4].max()), float(w[k]); M.append(0 if v < .10 or (shut[k] < .5 and v < .35) else (5 if v < .34 else 4) if u < -.45 else (3 if v < .62 else 2) if u > .55 else 1 if v < .42 else 2)
    for q in range(1, len(M) - 1):
        if M[q] and M[q - 1] and M[q + 1] and M[q - 1] != M[q] != M[q + 1]: M[q] = M[q - 1]
    raw = [rms(int(q * SR / 12), int((q + 1) * SR / 12) + 1) for q in range(len(M))]; q = 0
    while q < len(M):   # no shape stays open through several syllables
        r = q
        while r < len(M) and M[r] == M[q]: r += 1
        s = q
        while M[q] and r - s > 3: k = min(range(s + 2, min(s + 4, r - 1)) or [s + 2], key=lambda z: raw[z]); M[k] = 0 if M[q] == 1 else 5 if M[q] == 4 else 1; s = k + 1
        q = r
    for q in range(len(M)):
        if M[q] == 3 and (q == 0 or M[q - 1] != 3) and (q + 1 >= len(M) or M[q + 1] != 3): M[q] = 1
    return [round(float(v), 3) for v in e], M
def item(s, nm, S):
    """'then laptop A 12.5 | text row | text row @word' -> dict"""
    raw = s; s, _, word = s.partition("@"); parts = [x.strip() for x in s.split("|")]; q = parts[0].split(); then = q[:1] == ["then"]; q = q[1:] if then else q; mv = next((x[3:] for x in q if x.startswith("in=")), None); q = [x for x in q if not x.startswith("in=")]
    if not q or q[0] not in S: stop(f"{nm}: no prop '{q[0] if q else raw}'. See: clip.py props")
    if mv and mv not in MOVES: stop(f"{nm}: in= is one of {' '.join(MOVES)}")
    if len(q) % 2 == 0: stop(f"{nm}: footage in '{raw}' is KEY SECOND, such as A 12.5")
    try: src = [(q[k], float(q[k + 1])) for k in range(1, len(q), 2)]
    except ValueError: stop(f"{nm}: cannot read '{raw}'")
    sp = S[q[0]]; text = [x for x in parts[1:] if x]; mx = len(sp.get("media", [])) or (q[0] == "photo")
    if len(src) > mx: stop(f"{nm}: '{q[0]}' shows {mx or 'no'} footage")
    if q[0] in ("photo", "film", "frame") and not src: stop(f"{nm}: '{q[0]}' needs footage, such as '{q[0]} A 0'")
    if text and not (sp.get("text") or sp.get("matrix") or q[0] == "clock"): stop(f"{nm}: '{q[0]}' has no place for text; use paper, bubble, laptop, box...")
    return dict(name=q[0], src=src, text=text, word=word.strip(), then=then, motion=mv)
def lettering(say, lang):
    """The spoken line as big words on screen: *this* is large, the rest is small. -> [(first character, words, large)]"""
    import build
    text, hot, brk, on = "", [], {0}, False
    for c in re.sub(r"\s+", " ", say).strip():
        if c == "*": on = not on; brk.add(len(text))
        elif c == "|": brk.add(len(text))
        else: text += c; hot.append(on)
    B = sorted(brk | {len(text)}); out = []; mx = {"th": 17, "ja": 12, "zh": 11}.get(lang, 22)
    for a, b in zip(B, B[1:]):
        seg = []; q = a   # phrases between spaces stay whole; a long one is cut into even parts, between words
        for ph in re.findall(r"\S+\s*|\s+", text[a:b]) if lang == "th" else [text[a:b]]:
            e = q + len(ph); wd = build.width(ph.strip())
            if seg and build.width(text[seg[-1][0]:e].strip()) <= mx: seg[-1][1] = e
            elif wd <= mx: seg.append([q, e])
            else:
                left = math.ceil(wd / mx); goal = wd / left; g = [q, q]
                for w in build.words(ph, lang):
                    cur = build.width(text[g[0]:g[1]].strip())
                    if g[1] > g[0] and w.strip() and (cur + build.width(w) > mx or left > 1 and cur + build.width(w) / 2 > goal): seg.append(g); g = [g[1], g[1]]; left -= 1
                    g = [g[0], g[1] + len(w)]
                seg.append(g)
            q = e
        for c, d in seg:
            s = text[c:d].strip(" ,.")
            if s: out.append((c + len(text[c:d]) - len(text[c:d].lstrip()), s, hot[min(c + 1, d - 1)]))
    return out
def atlas(d, B, clip, W, H, dur, still):
    """Frames of a cut piece in one grid picture."""
    n = 1 if still else max(2, min(36 if W * H > 4e5 else 40, round(dur * 12))); c = math.ceil(math.sqrt(n * H / W)) if n > 1 else 1; r = -(-n // c); o = f"a/{hashlib.md5(f'{clip}{W}{H}{n}v2'.encode()).hexdigest()[:12]}.jpg"
    if not os.path.exists(f"{B}/{o}"): os.makedirs(f"{B}/a", exist_ok=True); run(["ffmpeg", "-v", "error", "-y", "-i", f"{B}/{clip}", "-vf", (f"fps={n / dur:.4f}:round=up," if n > 1 else "") + f"scale={W}:{H}:flags=lanczos,tpad=stop_mode=clone:stop=4,tile={c}x{r}:nb_frames={n}", "-frames:v", "1", "-q:v", "3", f"{B}/{o}"])
    return dict(file=o, grid=[c, r], n=n, asp=round(W / H, 4), dur=round(dur, 3))
def raw_host(e): return not e.get("see")
def build(i):
    import build as classic
    d, ep = episode(i); ch = channel(); cast = ch["cast"]; lang = ch.get("lang", "th"); B = f"{d}/build"; os.makedirs(f"{B}/clip", exist_ok=True); SP = props(); warn, sfx = [], []
    L, end = voice.speak(d, ep, ch, lead=.6, gap=.5); dur = round(end + .9, 2); mood = ep.get("mood", ch.get("mood", "night")); calm = ep.get("calm", ch.get("calm", False))
    if mood not in MOOD: stop(f"mood is one of {' '.join(MOOD)}")
    faces = {}
    for n, c in cast.items():
        for p in c.get("poses") or {}:
            f = f"{host.place(n)}/{p}"
            if not os.path.exists(f + ".lips.png"): stop(f"{n}/{p} has no drawn mouths yet; see references/first-run.md, part 3")
            k = f"{n}-{p}"; faces[k] = dict(face=load(f + ".face.json"), pic=f"c/{k}.png", depth=f"c/{k}-d.png", mouths=f"c/{k}-m.png"); os.makedirs(f"{B}/c", exist_ok=True)
            for a, b in (("pic", ".big.png"), ("depth", ".depth.png"), ("mouths", ".lips.png")): shutil.copy(f + b, f"{B}/{faces[k][a]}")
    # shots
    S, PR, media, files = [], [], [], []; hosted = bool(faces); first = next((f"{n}-{next(iter(c['poses']))}" for n, c in cast.items() if c.get("poses")), None); used = set()
    def piece(src, W, H, t, length, nm, far=False):
        key, sec = src; E = film.eye(d, key, sec, sec + length); cx = film.frame(d, key, W, H, E[0], (W / 2, H * .42))[0]; c = film.clip(d, key, sec, length, W, H, cx, nm, ep.get("ban", []), warn); still = load(f"{d}/film/{key}.json").get("still"); media.append(dict(atlas(d, B, c, W, H, length, still), **{"from": t, "to": t + length}, far=far)); return len(media) - 1
    for n, (l, e) in enumerate(zip(L, ep["lines"])):
        nm = f"line {n + 1}"; raw = [e["see"]] if isinstance(e.get("see"), str) else e.get("see") or ["host"]; show = [item(x, nm, SP) for x in ([e["show"]] if isinstance(e.get("show"), str) else e.get("show") or [])]
        for k, x in enumerate(raw):
            kind = x.split()[0] if x.split() else ""; close = kind == "close"; p = classic.parse("host" + x[5:] if close else x, nm)
            if p["kind"] == "text": stop(f"{nm}: in this look mark the words with *stars* in 'say' instead of 'text'")
            if p["kind"] in ("box", "card", "split"): show += [dict(name="photo", src=[q], text=[], word=p["word"], then=False, motion=None) for q in p["src"]]; p["kind"] = "host"; p["src"] = []
            t = classic.when(l, p["word"], nm) - .06 if p["word"] else l["t0"] - .24 if k == 0 else l["t0"] + (l["t1"] - l["t0"]) * k / len(raw)
            w = cast[l["who"]].get("poses"); pose = p["pose"] or e.get("pose"); who = None
            if w:
                if pose and pose not in w: stop(f"{nm}: {l['who']} has no pose '{pose}' (has {', '.join(w)})")
                who = f"{l['who']}-{pose or next(iter(w))}"
            full = p["kind"] == "full" or (p["kind"] == "host" and bool(p["src"]))
            if not full and not hosted and not show: stop(f"{nm}: without a character every line needs 'see' footage or 'show' props")
            S.append(dict(t=0 if not S else t, n=n, kind="close" if close else "full" if full else "host", src=p["src"], who=None if p["solo"] else who or first, talk=bool(who), small=full, fx=p["fx"], first=k == 0, show=show if k == len(raw) - 1 or not full else []))
            if show and not full: show = []
    lay = 0
    for k, s in enumerate(S):   # no two pictures in a row are composed the same way
        s["lay"] = 0
        if s["kind"] == "host" and s["who"]:
            if s["show"]: lay += 1; s["lay"] = lay % 3
            elif raw_host(ep["lines"][s["n"]]) and k and S[k - 1]["kind"] != "close": s["kind"] = "close"
    for a, b in zip(S, S[1:]): b["t"] = max(b["t"], a["t"] + .9)
    if S[-1]["t"] > end - .4: stop("the last shot starts after the voice ends")
    auto = ["in", "left", "up", "in", "right", "down"]; out = []
    for k, s in enumerate(S):
        s["end"] = S[k + 1]["t"] if k + 1 < len(S) else dur; nm = f"line {s['n'] + 1}"; l = L[s["n"]]; same = k and S[k - 1]["kind"] == s["kind"] and S[k - 1]["who"] == s["who"] and not s["first"]
        o = dict(t=round(s["t"], 3), end=round(s["end"], 3), kind=s["kind"], who=s["who"], talk=s["talk"], small=s["small"], flip=bool(list(cast).index(l["who"]) % 2 if len(cast) > 1 else k % 4 == 2), lay=s["lay"], tr=TURN.get(s["fx"]) or ("fade" if calm or same else auto[k % 6]), len=min(.36, (s["end"] - s["t"]) / 3, (s["t"] - S[k - 1]["t"]) / 3 if k else 1), props=len(s["show"])); out.append(o)
        if s["kind"] == "full": o["media"] = piece(s["src"][0], 540, 960, s["t"], s["end"] - s["t"] + .4, nm)
        if k: sfx.append((s["t"], AIR[k % len(AIR)], .55, .9))
        # props: groups replace each other, up to three stand together
        G = []
        for x in s["show"]:
            xs = [dict(x, text=[c]) for c in x["text"]] if SP[x["name"]].get("each") and len(x["text"]) > 1 else [x]
            if not G or x["then"]: G.append([])
            G[-1] += xs
        last = s["t"] + .35; T = []
        for g in G:
            if len(g) > 3: stop(f"{nm}: at most 3 props at once; start the next one with 'then'")
            for j, x in enumerate(g): t = classic.when(l, x["word"], nm) - .08 if x["word"] else last + (.16 if j else 0 if not T else .9); x["t"] = last = max(t, last if T else s["t"] + .2); T.append(x)
        for q, g in enumerate(G):
            stop_ = G[q + 1][0]["t"] if q + 1 < len(G) else s["end"] + .5; m = len(g); big = not s["who"] or s["kind"] == "full"
            for j, x in enumerate(g):
                sp = SP[x["name"]]; pics = sp.get("pics", [x["name"]]); has = x["name"] not in ("photo", "ok", "no", "wave"); P = []
                if has:
                    for z in pics: P.append(f"p/{z}.webp"); os.makedirs(f"{B}/p", exist_ok=True); shutil.copy(f"{sp['dir']}/{z}.webp", f"{B}/p/{z}.webp")
                from PIL import Image
                asp = (lambda z: z.width / z.height)(Image.open(f"{B}/{P[0]}")) if has else {"photo": 1.0, "wave": 2.0}.get(x["name"], 1.0); low = s["lay"] == 1; hmax, wmax = {1: (7.4 if low else 5.3, 8.8), 2: (5.6 if low else 4.6, 4.8), 3: (4.2, 3.2)}[m]
                if x["name"] in ("ok", "no"): hmax = min(hmax, 2.6)
                if big and not s["small"] and m == 1: hmax, wmax = 8.5, 8.8
                h = min(hmax, wmax / asp); med = []
                for z, src in enumerate(x["src"]): r = sp.get("media", [[0, 0, 1, 1]])[z]; A = asp * r[2] / r[3]; H = 480; med.append(piece(src, int(H * A) // 2 * 2, H, x["t"], max(1.2, min(stop_, s["end"]) - x["t"] + .3), nm))
                col = j if len(pics) == 3 else 0; ty = max(.5, min(2.6, min(stop_, l["t1"]) - x["t"] - .3)); PR.append(dict(name=x["name"], shot=k, t=round(x["t"], 3), end=round(stop_, 3), last=q + 1 == len(G), i=j, order=10 + 2 * j, x=[[.35], [-2.35, 2.35], [-3.2, 0, 3.2]][m - 1][j], y=(.6 if big and not s["small"] else 1.5 if low else 2.8) + (.25 if m > 1 and j % 2 else 0), tilt=[.02, -.03, .03][j], h=round(h, 3), motion=x["motion"] or MOVES[len(PR) % 4], text=x["text"], type=round(ty, 2), media=med, pic=P[col] if P else None, pic2=P[1] if x["name"] == "scissors" else None, spec={z: v for z, v in sp.items() if z not in ("dir", "about", "pics")}))
                sfx.append((x["t"] + .1, sp.get("sound") or SOFT[len(PR) % len(SOFT)], .8, 1.0))
                if sp.get("typed") and x["text"]: sfx += [(x["t"] + .15 + z / 9, KEYS[z % 3], .35, .2) for z in range(int(ty * 9))] if x["name"] in ("laptop", "phone") else [(x["t"] + .15, "pencil/write", .5, ty)]
    # lettering
    WD = []; c = 0
    for n, (l, e) in enumerate(zip(L, ep["lines"])):
        T = lettering(e["say"], lang); row = 0; pen = []
        for j, (a, s, hot) in enumerate(T):
            sty = ("big" if c % 3 else "cool") if hot else ("hand" if j % 2 else "small"); c += hot; keep = pen and (row == 1 and (hot or pen[-1]["hot"]) or row == 2 and pen[-1]["hot"] and not hot and classic.width(s) <= 9); top = not keep; t = l["ct"][a] - .06; row = 1 if top else row + 1
            if top:
                for q in pen: q["b"] = min(q["b"], t - .04)
                pen = []
            nx = next((x["t"] for x in out if x["t"] > l["t0"] + .3 and x["t"] >= l["t1"] - .1), dur - .6); q = dict(s=s, sty=sty, a=round(max(t, .1), 3), b=min(nx - .06, l["t1"] + 1.4), top=top, hot=hot); WD.append(q); pen.append(q)
            if hot: sfx.append((t + .04, SLAM[c % len(SLAM)], .5, .8))
    for k, e in enumerate(ep["lines"]):
        for x in [e["fx"]] if isinstance(e.get("fx"), str) else e.get("fx") or []:
            x, _, w = x.partition("@"); q = x.split()
            if q[:1] == ["sound"] and len(q) > 1: sfx.append((classic.when(L[k], w.strip(), f"line {k + 1}"), q[1]))
            else: warn.append(f"line {k + 1}: fx '{x.strip()}' is ignored in this look (only 'sound NAME')")
    far = []
    for p in dict.fromkeys((q[0], q[1]) for s in S for q in s["src"] + [z for x in s["show"] for z in x["src"]]):
        if len(far) < 5: far.append(piece(p, 480, 270, 0, 3.4, "background", True))
    bd = ch.get("backdrop"); bd = ep.get("backdrop", bd)
    if bd: shutil.copy(os.path.join(STUDIO, bd), f"{B}/backdrop{os.path.splitext(bd)[1]}"); bd = "backdrop" + os.path.splitext(bd)[1]
    lines = []
    for l in L: o, M = mouths(l); lines.append(dict(t0=round(l["t0"], 3), t1=round(l["t1"], 3), o=o, m=M))
    cs = {k: v for k, v in faces.items() if any(s["who"] == k for s in S)}; files = sorted({v[a] for v in cs.values() for a in ("pic", "depth", "mouths")} | {p[a] for p in PR for a in ("pic", "pic2") if p[a]} | {m["file"] for m in media} | ({bd} if bd else set())); sky, stars = MOOD[mood]
    ac = ch.get("accent", "#ffd23f"); data = dict(dur=dur, lines=lines, shots=out, props=PR, words=WD, media=media, far=far, cast=cs, files=files, backdrop=bd, sky=sky, stars=stars, big=["#fffdf2", "#ffe7ae", ac], hand=["#fff3cf", ac])
    open(f"{B}/data.js", "w", encoding="utf-8").write("window.DATA=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"))
    shutil.copytree(f"{HERE}/lib", f"{B}/lib", dirs_exist_ok=True); [shutil.copy(f"{HERE}/{f}", B) for f in ("film.js", "kit.js")]; [shutil.copy(f"{ROOT}/fonts/{f}", B) for f in ("Mitr-Bold.ttf", "Mali-Bold.ttf", "Sriracha.ttf")]; shutil.copy(f"{CACHE}/gsap.min.js", B); open(f"{B}/index.html", "w", encoding="utf-8").write(PAGE.replace("DUR", str(dur)))
    keep = {m["file"] for m in media}; [os.remove(f"{B}/a/{f}") for f in (os.listdir(f"{B}/a") if os.path.isdir(f"{B}/a") else []) if f"a/{f}" not in keep]
    mu = ch.get("music", "auto") if ep.get("music") is None else ep["music"]
    if mu and mu.startswith("auto"): import score; mu = score.write(d, dur, mu.partition(":")[2] or {"dark": "tense", "day": "bright"}.get(mood, "warm"))
    elif mu: mu = os.path.join(STUDIO, mu)
    voice.mix(d, L, sfx, dur, mu or None, ch.get("music_db", -27), ep.get("ambience", ch.get("ambience")))
    T = sorted({round(min(s["t"] + .9, (s["t"] + s["end"]) / 2 + .2), 2) for s in out} | {round(min(p["t"] + .8, out[p["shot"]]["end"] - .4), 2) for p in PR}); T = [t for k, t in enumerate(T) if k == 0 or t - T[k - 1] > .45]
    save(f"{d}/cache/timing.json", dict(dur=dur, shots=[[t, t, None] for t in T], lines=[[l["t0"], l["t1"]] for l in L]))
    bare = [str(s["n"] + 1) for s in S if s["kind"] == "host" and not s["show"]]
    if len(bare) > len(S) * .4: warn.append(f"lines {', '.join(bare)}: only the character is on screen; give some of them 'show' props, footage or 'close'")
    for s in out:
        if s["end"] - s["t"] > 7.5: warn.append(f"one picture stays {s['end'] - s['t']:.1f}s from {s['t']:.1f}s; split the line or add a shot")
    print(f"{i}: {dur:.1f}s, {len(L)} lines, {len(S)} shots, {len(PR)} props, look: cine"); [print("WARN", x) for x in dict.fromkeys(warn)]
    return d, ep, ch
PAGE = """<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>clip</title><script src="gsap.min.js"></script><script src="data.js"></script>
<script type="importmap">{"imports":{"three":"./lib/three.module.min.js"}}</script>
<style>@font-face{font-family:"Big";src:url("Mitr-Bold.ttf")} @font-face{font-family:"Small";src:url("Mali-Bold.ttf")} @font-face{font-family:"Hand";src:url("Sriracha.ttf")}
html,body{margin:0;background:#000} #root{position:relative;width:1080px;height:1920px;overflow:hidden;background:#000} canvas{position:absolute;inset:0;width:1080px;height:1920px}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="DUR" data-width="1080" data-height="1920"><canvas id="c" width="1080" height="1920"></canvas>
<audio id="snd" src="sound.wav" data-start="0" data-duration="DUR" data-track-index="5" data-volume="1"></audio></div>
<script>const tl=gsap.timeline({paused:true});tl.set({},{},DUR);window.__timelines=window.__timelines||{};window.__timelines["main"]=tl;</script>
<script type="module">
import {build} from "./film.js";
window.__hf=window.__hf||{};window.__hf.buildReady=window.__hf.buildReady||{};
let draw=null,last=0;const ready=build(document.getElementById("c")).then(f=>{draw=f;draw(last)}).catch(e=>{console.error("BUILD",e.stack||e);throw e});window.__hf.buildReady["film"]=ready;
window.addEventListener("hf-seek",e=>{last=e.detail.time;if(draw)draw(last);else e.detail.waitUntil&&e.detail.waitUntil(ready.then(()=>draw(last)))});
</script></body></html>"""
