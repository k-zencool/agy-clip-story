"""Source footage: download, black-bar and cut detection, contact sheets, and the pieces used in a clip."""
import hashlib, io, math, os, re, subprocess, sys
import numpy as np
from PIL import Image
from common import *
def grab(p, t, w=0):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, t):.3f}", "-i", p, "-frames:v", "1", *(["-vf", f"scale={w}:-2"] if w else []), "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True).stdout
    if not r: stop(f"no frame at {t:.2f}s in {p}")
    return Image.open(io.BytesIO(r)).convert("RGB")
def add(d, src, key):
    if not re.fullmatch(r"[A-Z]\w*", key): stop("footage key: a capital letter first, e.g. A")
    os.makedirs(f"{d}/film", exist_ok=True); out = f"{d}/film/{key}.mp4"; credit = None
    if src.isdigit(): import find; src, credit = find.fetch(d, int(src))
    if src.lower().endswith((".jpg", ".jpeg", ".png", ".webp")) and not src.startswith("http"):   # a still picture becomes 20 s of footage
        im = Image.open(os.path.expanduser(src)).convert("RGB"); k = min(1, 2160 / max(im.size)); im = im.resize((int(im.width * k) // 2 * 2, int(im.height * k) // 2 * 2), Image.LANCZOS); im.save(f"{d}/film/{key}.png")
        run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", "24", "-t", "20", "-i", f"{d}/film/{key}.png", "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-pix_fmt", "yuv420p", out])
        save(f"{d}/film/{key}.json", dict(area=[0, 0, *im.size], cuts=[0, 20], dur=20, url=src, still=True)); return print(f"{key}: picture {im.width}x{im.height}, use it as 'full {key} 0' or 'box {key} 0'")
    if re.match(r"https?://", src): run([sys.executable, "-m", "yt_dlp", "-q", "--no-playlist", "--force-overwrites", "-f", "bv*[height<=1080][vcodec^=avc1]/bv*[height<=1080]/b", "--remux-video", "mp4", "-o", out, src])
    elif "h264" in run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_name", "-of", "csv=p=0", os.path.expanduser(src)]).stdout: run(["ffmpeg", "-v", "error", "-y", "-i", os.path.expanduser(src), "-an", "-c:v", "copy", out])
    else: run(["ffmpeg", "-v", "error", "-y", "-t", "90", "-i", os.path.expanduser(src), "-vf", "scale='min(iw,2160)':-2", "-an", "-c:v", "libx264", "-crf", "16", "-preset", "fast", "-pix_fmt", "yuv420p", out])
    for q in os.listdir(f"{d}/film"):
        if q.endswith((".part", ".ytdl")): os.remove(f"{d}/film/{q}")
    if credit: os.remove(src); src = credit["page"]
    w, h, dur = probe(out)
    F = np.stack([np.asarray(grab(out, dur * (i + .5) / 30, 480).convert("L")) for i in range(30)])   # black bars: lines dark in most frames that are lit in the middle
    def lit(ax): q = np.percentile(F, 92, ax) > 12; return np.flatnonzero(q.mean(0) > .3 * q.mean(0).max())
    r, c = lit(2) * h // F.shape[1], lit(1) * w // F.shape[2]; px = h // F.shape[1] + 1
    area = [int(c[0]), int(r[0]) + (px if r[0] else 0), int(min(w, c[-1] + px) - c[0]), int(r[-1] - r[0] - (px if r[0] else -px))] if len(r) and len(c) and r[-1] - r[0] > h * .3 and c[-1] - c[0] > w * .3 else [0, 0, w, h]
    if abs(area[0] - (w - area[0] - area[2])) > w * .03: area[0], area[2] = 0, w   # real bars are the same on both sides
    if abs(area[1] - (h - area[1] - area[3])) > h * .03: area[1], area[3] = 0, h
    e = run(["ffmpeg", "-hide_banner", "-i", out, "-vf", "scale=320:-2,select='gt(scene,0.22)',showinfo", "-an", "-f", "null", "-"]).stderr
    cuts = [0.0] + [float(x) for x in re.findall(r"pts_time:([\d.]+)", e)] + [dur]
    save(f"{d}/film/{key}.json", dict(area=area, cuts=[round(x, 3) for x in cuts], dur=dur, url=src, credit=credit)); return sheets(d, key)
def sheets(d, key, a=0, b=1e9):
    """One frame from every scene of at least 0.6 s, labelled 'start (length)'."""
    p, I = f"{d}/film/{key}.mp4", load(f"{d}/film/{key}.json"); x, y, w, h = I["area"]; F = []
    for s, e in zip(I["cuts"], I["cuts"][1:]):
        if e - s < .6 or s < a or s > b: continue
        im = grab(p, (s + e) / 2).crop((x, y, x + w, y + h))
        def ok(i): return np.percentile(np.asarray(i.convert("L")), 95) > 40
        if e - s > 1.6:   # a soft transition hides inside this scene when its two ends look different: show both ends
            q = [grab(p, v).crop((x, y, x + w, y + h)) for v in (s + .4, e - .4)]; z = [np.asarray(i.convert("L").resize((24, 12)), np.float32) for i in q]
            if np.abs(z[0] - z[1]).mean() > 26:
                F += [(i, l) for i, l in zip(q, (f"{s:.1f} ({e - s:.1f}) a", f"{e - .4:.1f} end")) if ok(i)]; continue
        if ok(im): F.append((im, f"{s:.1f} ({e - s:.1f})"))
    if not F: stop("no usable scenes in that range")
    out = []
    for i in range(0, len(F), 70): out.append(f"{d}/film/{key}-sheet{i // 70 + 1}.jpg"); sheet(F[i:i + 70], out[-1], 7, 228)
    print(f"{key}: {I['dur']:.0f}s, {len(F)} scenes. Look at: " + " ".join(out))
_net = None
def look(a, b):
    """The point people look at in frame a (b = a moment later), in percent: a face, else what moves and stands out."""
    global _net
    h, w = a.shape[:2]; m = f"{CACHE}/face.onnx"
    if os.path.exists(m):
        import cv2
        if _net is None: _net = cv2.FaceDetectorYN.create(m, "", (w, h), .7)
        _net.setInputSize((w, h)); F = _net.detect(a[..., ::-1].copy())[1]
        if F is not None:
            f = max(F, key=lambda f: f[2] * f[3] * (1.3 - abs((f[0] + f[2] / 2) / w - .5))); x, y = (f[4] + f[6]) / 2, (f[5] + f[7]) / 2   # between the eyes
            if 0 < x < w and 0 < y < h: return [round(100 * float(x) / w, 1), round(100 * float(y) / h, 1)]
    s = 64; S = lambda z: np.asarray(Image.fromarray(z).resize((s, max(8, round(s * h / w))), Image.BOX), np.float32); A, B = S(a), S(b); from PIL import ImageFilter
    blur = lambda z, r: np.asarray(Image.fromarray(np.clip(z, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32); n = lambda z: z / (z.max() + 1e-6)
    g = A.mean(2); col = np.sqrt(((A - np.median(A.reshape(-1, 3), 0)) ** 2).sum(2)); mo = np.abs(A - B).mean(2); M = n(np.abs(g - blur(g, 6))) + .8 * n(col) + (1.6 * n(mo) if mo.max() > 12 else 0)
    Y, X = np.mgrid[:M.shape[0], :s]; M = blur(n(M * np.exp(-((X / s - .5) ** 2 / .16 + (Y / M.shape[0] - .45) ** 2 / .16))) * 255, 4); j = np.unravel_index(M.argmax(), M.shape); k = M * (np.hypot(Y - j[0], X - j[1]) < s * .16) ** 1
    return [round(100 * float((k * X).sum() / k.sum()) / s, 1), round(100 * float((k * Y).sum() / k.sum()) / M.shape[0], 1)]
def eye(d, key, t0, t1):
    """Where the viewer looks at the start and at the end of a piece of footage."""
    if not os.path.exists(f"{d}/film/{key}.json"): return [[50, 40], [50, 40]]
    p = f"{d}/film/{key}.eye.json"; M = load(p) if os.path.exists(p) else {}; I = load(f"{d}/film/{key}.json"); k = f"{t0:.1f}-{t1:.1f}"
    if k not in M:
        x, y, w, h = I["area"]; G = lambda t: np.asarray(grab(f"{d}/film/{key}.mp4", min(t, I["dur"] - .15)).crop((x, y, x + w, y + h)).resize((640, max(64, round(640 * h / w))))); t1 = max(t0 + .3, min(t1, min([c for c in I["cuts"] if c > t0 + .1] or [I["dur"]]) - .15))
        M[k] = [look(G(t0 + .12), G(t0 + .35)), look(G(t1 - .1), G(t1 - .35))]; save(p, M)
    return M[k]
def frame(d, key, W, H, e, T, cx=None):
    """Choose the cut-out so the point e (percent of the picture) lands as near as possible to T (pixels in W x H). -> (cx, cy, px, py)"""
    I = load(f"{d}/film/{key}.json") if os.path.exists(f"{d}/film/{key}.json") else dict(area=[0, 0, W, H]); w, h = I["area"][2:]
    cw, c = (h * W / H, h) if W / H < w / h else (w, w * H / W); X = min(w - cw, max(0, w * cx / 100 - cw / 2 if cx is not None else w * e[0] / 100 - T[0] / W * cw)); Y = min(h - c, max(0, h * e[1] / 100 - T[1] / H * c))
    return (X + cw / 2) / w * 100, (Y + c / 2) / h * 100, (w * e[0] / 100 - X) / cw * W, (h * e[1] / 100 - Y) / c * H
def clip(d, key, t, dur, W, H, cx, name, ban, warn, cy=None):
    """Cut [t, t+dur] of the output clip: slowed (not below 0.6x) to stay inside its scene, bars off, dark pictures lifted."""
    j = f"{d}/film/{key}.json"
    if not os.path.exists(j): stop(f"{name}: no footage '{key}'. Add it with: clip.py add")
    I = load(j); x, y, w, h = I["area"]; t = float(t)
    if t >= I["dur"]: stop(f"{name}: {key} is only {I['dur']:.1f}s long")
    start = max(c for c in I["cuts"] if c <= t + .08); t = max(t, start + .04) if start else t
    end = min([c for c in I["cuts"] if c > t + .08] or [I["dur"]]) - .05; sp = min(1, max(.6, (end - t) / dur)); use = dur * sp
    if t + use > end + .1: warn.append(f"{name}: scene {key} {t:.1f} has {end - t:.1f}s, needs {use:.1f}s; a cut shows at +{(end - t) / sp:.1f}s")
    for k, a, b in ban:
        if k == key and t < b and t + use > a: stop(f"{name}: {key} {t:.1f}-{t + use:.1f} touches the banned part {a}-{b}")
    if t + use > I["dur"] - .05: use = I["dur"] - .05 - t; sp = use / dur; 
    if sp < .35: stop(f"{name}: too little footage left at {key} {t:.1f}")
    if W / H < w / h: ch, cw = h, h * W / H
    else: cw, ch = w, w * H / W
    X = x + min(w - cw, max(0, w * cx / 100 - cw / 2)); Y = y + ((h - ch) * .35 if cy is None else min(h - ch, max(0, h * cy / 100 - ch / 2)))
    out = f"clip/{hashlib.md5(f'{key}{t}{use}{sp}{W}{H}{cx:.2f}{cy}{I}v5'.encode()).hexdigest()[:12]}.mp4"; p = f"{d}/build/{out}"
    dark = p + ".dark"
    if not os.path.exists(p):
        crop = f"crop={int(cw) // 2 * 2}:{int(ch) // 2 * 2}:{int(X)}:{int(Y)}"
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-t", str(use), "-i", f"{d}/film/{key}.mp4", "-vf", crop + ",fps=3,scale=160:160:flags=neighbor,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
        m = np.frombuffer(r, np.uint8).mean() if r and not I.get("still") else 90
        lit = bool(r) and np.percentile(np.frombuffer(r, np.uint8), 99.3) > 150   # dark on purpose with bright parts (screens, night lights): hardly touch it
        if m < 20: open(dark, "w").close()
        g = 1 if m >= 74 else min(1.12 if lit else 1.7, math.log(max(m, 4) / 255) / math.log(74 / 255))
        run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-t", str(use + .1), "-i", f"{d}/film/{key}.mp4", "-vf", f"{crop},scale={W}:{H}:flags=lanczos,eq=gamma={g:.3f}:saturation={1 + (g - 1) * .2:.3f},setpts=(PTS-STARTPTS)/{sp:.5f},fps=24", "-an", "-c:v", "libx264", "-crf", "18", "-preset", "fast", "-pix_fmt", "yuv420p", "-g", "24", p])
    if os.path.exists(dark): warn.append(f"{name}: {key} {t:.1f} is almost black even after brightening; pick another scene")
    return out
