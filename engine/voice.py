"""Speech for every line, and the second at which every character is spoken."""
import asyncio, base64, hashlib, json, os, re, subprocess, urllib.error, urllib.request
import numpy as np
from common import *
SR = 48000
def pcm(p, ch=1):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"], capture_output=True)
    if r.returncode: stop(f"cannot read audio {p}")
    a = np.frombuffer(r.stdout, np.float32).copy(); return a.reshape(-1, ch) if ch > 1 else a
def plain(s): return re.sub(r"\s+", " ", re.sub(r"[*|]", "", s)).strip()
def edge(text, v, out):
    import edge_tts
    async def go():
        W = []; n = 0
        with open(out, "wb") as f:
            async for x in edge_tts.Communicate(text, v["id"], rate=v.get("rate", "+0%"), pitch=v.get("pitch", "+0Hz"), boundary="WordBoundary").stream():
                if x["type"] == "audio": f.write(x["data"]); n += len(x["data"])
                else: W.append((x["text"], x["offset"] / 1e7, (x["offset"] + x["duration"]) / 1e7))
        if not n: stop("the voice service sent no audio")
        return W
    for k in range(3):
        try: return asyncio.run(go())
        except Stop: raise
        except Exception as e: err = e
    stop(f"edge voice {v['id']} failed: {err}")
def eleven(text, v, out):
    key = os.environ.get("ELEVENLABS_API_KEY"); p = os.path.join(STUDIO, ".env")
    if not key and os.path.exists(p): key = dict(l.strip().split("=", 1) for l in open(p) if "=" in l).get("ELEVENLABS_API_KEY")
    if not key: stop(f"Put ELEVENLABS_API_KEY=... in {p} (the user does this themselves, never in chat)")
    q = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{v['id']}/with-timestamps", json.dumps({"text": text, "model_id": v.get("model", "eleven_v4")}).encode(), {"xi-api-key": key, "Content-Type": "application/json"})
    try: r = json.load(urllib.request.urlopen(q, timeout=120))
    except urllib.error.HTTPError as e: stop(f"ElevenLabs {e.code}: {e.read()[:300].decode(errors='replace')}")
    open(out, "wb").write(base64.b64decode(r["audio_base64"])); a = r.get("alignment") or {}
    return list(zip(a.get("characters", []), a.get("character_start_times_seconds", []), a.get("character_end_times_seconds", [])))
def chartimes(text, W, x):
    """Seconds per character: from the service's word times, or spread over the voiced parts when there are none."""
    n = len(text); xs, ys, i = [], [], 0
    for w, a, b in W:
        j = text.find(w, i)
        if not w.strip() or j < 0: continue
        xs += [j, j + len(w) - .01]; ys += [a, b]; i = j + len(w)
    if len(xs) > 2 and xs[-1] > n * .6: return np.interp(np.arange(n), xs, ys)
    h = SR // 100; e = np.array([np.sqrt((x[k:k + h] ** 2).mean()) for k in range(0, len(x) - h, h)]); c = np.cumsum(e > e.max() * .06).astype(float)
    return np.interp(np.arange(n) / n, c / max(1, c[-1]), np.arange(len(c)) / 100)
def speak(d, ep, ch, lead=.15, gap=None):
    """-> lines with t0, t1, ct (absolute) and samples x. Unchanged lines come from the cache."""
    c = os.path.join(d, "cache"); os.makedirs(c, exist_ok=True); t = lead; out = []; prev = None
    for n, l in enumerate(ep["lines"], 1):
        if not l.get("say"): stop(f"line {n} has no 'say'")
        who = l.get("who") or next(iter(ch["cast"])); 
        if who not in ch["cast"]: stop(f"line {n}: '{who}' is not in the cast {list(ch['cast'])}")
        text = plain(l["say"]); read = plain(l.get("read", l["say"])); v = ch["cast"][who]["voice"]
        own = next((p for e in ("wav", "mp3", "m4a") if os.path.exists(p := os.path.join(d, "voice", f"{n:02d}.{e}"))), None)
        if own: p, W = own, []
        else:
            k = os.path.join(c, hashlib.md5(json.dumps([read, v]).encode()).hexdigest()[:12]); p = k + ".mp3"
            if not os.path.exists(k + ".json"): save(k + ".json", (eleven if v["engine"] == "elevenlabs" else edge)(read, v, p))
            W = load(k + ".json")
        x = pcm(p); ct = chartimes(read, W, x)
        if read != text: ct = np.interp(np.linspace(0, 1, len(text)), np.linspace(0, 1, len(ct)), ct)
        a = np.flatnonzero(np.abs(x) > np.abs(x).max() * .03); i0 = max(0, a[0] - SR // 50); x = x[i0:a[-1] + SR // 12]
        x = x * (.12 / (np.sqrt((x[np.abs(x) > .02 * np.abs(x).max()] ** 2).mean()) + 1e-9)); f = 240; x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f)
        if prev: t += float(l.get("gap", gap or (.3 if prev == who else .34)))
        dur = len(x) / SR; ct = np.clip(ct - i0 / SR, 0, dur)
        out.append(dict(who=who, text=text, t0=t, t1=t + dur, ct=[float(q) for q in ct + t], x=x)); t += dur; prev = who
    return out, t + .7
ROUND, WIDE, OPEN, SHUT = set("โอวูุouwOUW"), set("เีิึืไใยeiyEIY"), set("าแะัำaA"), set("มบปพmbpMBP")
def mouths(L, dur):
    """[[t, shape]]: X rest, M shut, S small, O round, E wide, A open; picked by loudness and the letter being said."""
    R = {}
    for l in L:
        x, cues, last = l["x"], R.setdefault(l["who"], []), None; h = SR // 12; pk = np.percentile(np.abs(x), 98)
        for k in range(0, len(x), h):
            lv = np.sqrt((x[k:k + h] ** 2).mean()) / pk; t = l["t0"] + k / SR; i = max(0, int(np.searchsorted(l["ct"], t + .04)) - 1); near = l["text"][i:i + 2]
            s = "X" if lv < .07 else "M" if near[:1] in SHUT and near[:1] and lv < .3 else "O" if set(near) & ROUND else "E" if set(near) & WIDE and lv < .45 else "A" if lv > .34 or (set(near) & OPEN and lv > .2) else "S"
            if s != last: cues.append([round(t, 3), s]); last = s
        cues.append([round(l["t1"], 3), "X"])
    return R
# ---- sound effects (earshot library, or computed here without it) and the master ----
rng = np.random.default_rng(7)
def _t(d): return np.arange(int(d * SR)) / SR
def _band(x, lo, hi):
    F = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); F *= np.exp(-.5 * ((np.log(np.maximum(f, 1)) - np.log((lo * hi) ** .5)) / (np.log(hi / lo) / 2)) ** 2); y = np.fft.irfft(F, len(x)); return y / (np.abs(y).max() + 1e-9)
# name: (recording in the library, level against the old computed sound, where its loudest moment sits after the cue)
REAL = {"whoosh": ("whoosh/airy swish/fast swipe/hand", .2, .12), "hit": ("boom/heavy", .5, .02), "pop": ("pop/mouth", .2, .02), "ding": ("tick/glass", .16, .0), "riser": ("cymbal/reverse", .2, 1.15),
        "shutter": ("shutter/film shutter/mirror", .16, .02), "key": ("typing_key/thock typing_key/crisp typing_key/deep", .16, .0), "click": ("click/mouse", .16, .0), "clap": ("clapperboard/clap", .3, .0), "drum": ("bass_drum/orchestral", .5, .0)}
def library():
    try:
        import earshot.sounds as e; return e
    except Exception: return None
def real(n, k=0):
    """(sound, seconds from its start to its loudest moment, where that moment goes); n = a name above or any library id such as door/creak. Takes rotate so repeats differ."""
    e = library(); ids, lv, at = REAL.get(n, (n, .25, 0)); ids = ids.split(); i = ids[k % len(ids)]
    if not e or "/" not in i: return None
    f = os.path.join(ROOT, ".cache", "sfx", i.replace("/", "_") + f"-{k % 3}.npy")
    if not os.path.exists(f):
        try: y = e.render(i, seed=k % 3)[0]
        except Exception: stop(f"no sound called {i}: look it up with  clip.py sounds WORDS")
        os.makedirs(os.path.dirname(f), exist_ok=True); np.save(f, np.asarray(y, np.float32))
    y = np.load(f).astype(float); y = y.mean(1) if y.ndim > 1 else y; y *= lv / (np.abs(y).max() + 1e-9); return y, np.abs(y).argmax() / SR if n in REAL else 0, at
def sound(n):
    if n == "whoosh": t = _t(.4); return .16 * _band(rng.standard_normal(len(t)), 500, 4000) * np.sin(np.pi * t / .4) ** 2
    if n == "hit": t = _t(.45); return .5 * np.sin(2 * np.pi * (52 * t + 3.2 * (1 - np.exp(-t * 28)))) * np.exp(-t * 9) + .16 * _band(rng.standard_normal(len(t)), 800, 5000) * np.exp(-t * 45)
    if n == "pop": t = _t(.12); return .2 * np.sin(2 * np.pi * (420 * t + 1800 * t * t)) * np.exp(-t * 35)
    if n == "ding": t = _t(.9); return .13 * (np.sin(2 * np.pi * 1318 * t) + .4 * np.sin(2 * np.pi * 2637 * t)) * np.exp(-t * 6)
    if n == "riser": t = _t(1.2); return .13 * _band(rng.standard_normal(len(t)), 900, 7000) * (t / 1.2) ** 2.5
    if n == "static": t = _t(.35); return .12 * _band(rng.standard_normal(len(t)), 1500, 9000) * (np.sin(2 * np.pi * 27 * t) > -.2)
    return sound("hit" if n in ("drum", "clap") else "pop") if n in REAL else stop(f"unknown sound {n}: " + " ".join([*REAL, "static"]) + ", or a library id from  clip.py sounds WORDS")
def mix(d, L, cues, dur, music=None, music_db=-22, ambience=None):
    import wave
    N = int(dur * SR); vo = np.zeros(N); fx = np.zeros(N); bank = {}
    def put(b, x, t): i = int(t * SR); x = x[max(0, -i):]; i = max(0, i); x = x[:max(0, N - i)]; b[i:i + len(x)] += x
    for l in L: put(vo, l["x"], l["t0"])
    for t, n, *g in sorted(cues, key=lambda c: c[0]):
        k = bank[n] = bank.get(n, -1) + 1; r = real(n, k); cut = g[1] if len(g) > 1 else 0; g = g[0] if g else 1
        if r and cut:   # trimmed, starts where its first loud moment is
            x = r[0]; a = int(np.argmax(np.abs(x) > .25 * np.abs(x).max())); x = x[max(0, a - 480):][:int(cut * SR)].copy(); m = min(len(x) // 2, SR // 6); x[-m:] *= np.linspace(1, 0, m); put(fx, x * g, t - .01)
        elif r: put(fx, r[0] * g, t + r[2] - r[1])
        else: put(fx, sound(n) * g, t)
    if ambience:
        r = real(ambience) or stop("ambience needs the sound library: run  clip.py setup"); x = np.resize(r[0], N); t = np.arange(N) / SR; fx += x * .012 / (np.sqrt((x ** 2).mean()) + 1e-9) * np.clip(t / .6, 0, 1) * np.clip((dur - t) / 1, 0, 1)
    near = np.convolve(np.abs(vo) > .01, np.ones(SR // 5) / (SR // 5), "same").clip(0, 1); fx *= 1 - .35 * near
    y = np.stack([vo + fx] * 2, 1)
    if music:
        m = pcm(music, 2); m = np.tile(m, (-(-N // len(m)), 1))[:N]; w = SR // 4
        duck = np.convolve(np.abs(vo) > .01, np.ones(w) / w, "same"); t = np.arange(N) / SR
        y += m * (10 ** (music_db / 20) / (np.sqrt((m ** 2).mean()) + 1e-9) * (1 - .45 * duck) * np.clip(t / .5, 0, 1) * np.clip((dur - t) / 1.2, 0, 1))[:, None]
    y /= max(1, np.abs(y).max() / .97); raw = os.path.join(d, "cache", "premaster.wav")
    with wave.open(raw, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype("<i2").tobytes())
    base = "highpass=f=80,acompressor=threshold=-18dB:ratio=2.5:attack=8:release=160,loudnorm=I=-14:TP=-1.5:LRA=9"
    e = run(["ffmpeg", "-hide_banner", "-i", raw, "-af", base + ":print_format=json", "-f", "null", "-"]).stderr; j = json.loads(e[e.rindex("{"):e.rindex("}") + 1])
    run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", base + f":measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true", "-ar", str(SR), os.path.join(d, "build", "sound.wav")])
