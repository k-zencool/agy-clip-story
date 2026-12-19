"""clip.py COMMAND
  setup                              install everything (once)
  voices LANG                        free voices, e.g. voices th
  say NAME "text"                    hear one cast member (writes an mp3)
  host NAME POSE PICTURE             cut a character out of its flat background
  mouth NAME POSE X Y WIDTH [--patch] place the moving mouth (percent of the picture)
  face NAME POSE HX HY HS  X1 Y1 X2 Y2 EW   head centre and size, both eyes, eye width (percent)
  lips NAME POSE SHEET               fit the drawn sheet of six mouths
  props                              list the props; props SHEET name name ... adds your own
  channel                            check channel.json
  new ID                             start an episode
  add ID KEY URL_FILE_OR_NUMBER      add a video (makes its scene sheet) or a picture
  find ID "words" ["words" ...]      look for free videos (English words work best)
  sounds WORDS                       search the 800 sound effects
  scenes ID KEY FROM TO              scene sheet of one part only
  make ID                            voices + edit + one check sheet
  look ID T1 [T2 ...]                frames at these seconds, large
  render ID                          final clip, cover, caption -> episodes/ID/out/"""
import glob, os, shutil, sys, tempfile, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
def setup():
    os.makedirs(CACHE, exist_ok=True); os.makedirs(os.path.join(STUDIO, "episodes"), exist_ok=True); tools()
    if node_major() < 22: print("installing Node inside the skill"); run([sys.executable, "-m", "pip", "install", "-q", "nodejs-wheel"]); tools()
    if node_major() < 22: stop("Node 22 or newer is needed: https://nodejs.org")
    if not os.path.exists(f"{CACHE}/gsap.min.js"): open(f"{CACHE}/gsap.min.js", "wb").write(urllib.request.urlopen(GSAP, timeout=60).read())
    if not os.path.exists(f"{CACHE}/face.onnx"): open(f"{CACHE}/face.onnx", "wb").write(urllib.request.urlopen(YUNET, timeout=60).read())
    print("getting the renderer and its browser (first time takes a few minutes)"); hf("browser", "ensure", cwd=ROOT)
    import host
    t = tempfile.mkdtemp(); host.page(t, 200, 200, "<b data-fit='190'>ทดสอบ</b>", 1); host.shot(t, 0, f"{t}/x.png"); shutil.rmtree(t); print("setup OK. Studio folder:", STUDIO)
def check():
    c = channel()
    if not c.get("cast"): stop("channel.json needs at least one entry in 'cast'")
    for n, k in c["cast"].items():
        if k.get("voice", {}).get("engine") not in ("edge", "elevenlabs") or not k["voice"].get("id"): stop(f"{n}: voice needs engine (edge or elevenlabs) and id")
        if isinstance(k.get("poses"), list): stop(f"{n}: poses is an object, name -> when to use it")
        for p in k.get("poses") or {}:
            for e, what, cmd in ((".png", "picture", "host"), (".lips.png", "drawn mouths", "face, then lips") if look(c) == "cine" else (".json", "mouth position", "mouth")):
                if not os.path.exists(os.path.join(STUDIO, "cast", n, p + e)): stop(f"{n}/{p}: {what} missing; run clip.py {cmd}")
    for k in ("backdrop", "music"):
        if c.get(k) and not str(c[k]).startswith("auto") and not os.path.exists(os.path.join(STUDIO, c[k])): stop(f"{k} not found: {c[k]}")
    print("channel OK:", c.get("name"), "|", ", ".join(c["cast"]))
def frames(d, T, out, cols, w, eyes=None):
    from PIL import Image
    o = tempfile.mkdtemp(); hf("snapshot", ".", "--at", ",".join(f"{t:.2f}" for t in T), "--no-end", "-o", o, cwd=f"{d}/build"); g = sorted(x for x in glob.glob(f"{o}/**/*.png", recursive=True) if "sheet" not in os.path.basename(x))
    if len(g) != len(T): stop(f"{len(g)} of {len(T)} check frames came back")
    from PIL import ImageDraw
    F = []
    for q, (p, t) in enumerate(zip(g, T)):
        im = Image.open(p).convert("RGB")
        if eyes and eyes[q]: x, y = eyes[q]; dr = ImageDraw.Draw(im); dr.ellipse((x - 46, y - 46, x + 46, y + 46), outline="#00ff66", width=14)
        F.append((im, f"{t:.1f}"))
    sheet(F, out, cols, w); shutil.rmtree(o)
def look(c, ep=None):
    """cine = painted film with drawn mouths and props; fast = quick cuts of footage. Channels made before cine existed stay fast."""
    v = (ep or {}).get("look") or c.get("look") or ("cine" if any(os.path.exists(os.path.join(STUDIO, "cast", n, p + ".lips.png")) for n, k in c["cast"].items() for p in k.get("poses") or {}) else "fast")
    return v if v in ("cine", "fast") else stop("look is cine or fast")
def builder(i):
    import build, cine
    return (cine if look(channel(), episode(i)[1]) == "cine" else build).build(i)
def make(i):
    d, *_ = builder(i); S = [x for x in load(f"{d}/cache/timing.json")["shots"]]; Q = sorted((a + min(.7, (b - a) * .6), e) for a, b, e in S); k = -(-len(Q) // 40); Q = Q[::k]; T = [q[0] for q in Q]
    frames(d, T, f"{d}/check.jpg", 10, 170, [q[1] for q in Q]); print(f"Look at {d}/check.jpg" + (" (green ring = where the viewer looks)" if Q[0][1] else "") + (f" (every {k}th shot)" if k > 1 else ""))
def render(i):
    import build, re
    d, ep, ch = builder(i); os.makedirs(f"{d}/out", exist_ok=True); out = f"{d}/out/{i}.mp4"; r = hf("lint", ".", cwd=f"{d}/build"); hf("render", ".", "-q", "standard", "-f", 30 if look(ch, ep) == "cine" else 24, "-o", out, "--quiet", cwd=f"{d}/build"); build.cover(d, ep, ch)
    open(f"{d}/out/caption.txt", "w", encoding="utf-8").write(ep.get("caption", "") + build.credits(d, ep)); w, h, s = probe(out)
    e = run(["ffmpeg", "-hide_banner", "-nostats", "-i", out, "-vf", "blackdetect=d=0.4:pix_th=0.08,freezedetect=n=-60dB:d=1.2", "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
    bad = [f"black {a}s" for a in re.findall(r"black_start:([\d.]+)", e)] + [f"frozen {a}s" for a in re.findall(r"freeze_start: ([\d.]+)", e)]
    print(f"{out}  {w}x{h}  {s:.1f}s  {re.findall(r'I: +(-?[\d.]+) LUFS', e)[-1]} LUFS  peak {re.findall(r'Peak: +(-?[\d.]+)', e)[-1]} dBFS  " + ("CHECK: " + ", ".join(bad) if bad else "no black or frozen parts")); print("also:", ", ".join(sorted(os.listdir(f"{d}/out"))))
def main(a):
    c, a = (a[0], a[1:]) if a else ("help", [])
    if c == "setup": return setup()
    tools()
    if c == "sounds":
        import voice
        if not voice.library(): stop("the sound library is not installed: run  clip.py setup")
        from earshot.make import sounds
        for r in sounds(" ".join(a) or None)["sounds"]: print(f"{r['id']:26} {r['says'][0]}")
        return
    if c == "voices":
        import asyncio, edge_tts
        for v in asyncio.run(edge_tts.list_voices()):
            if v["ShortName"].lower().startswith(a[0].lower()): print(v["ShortName"], v["Gender"])
    elif c == "say":
        import voice
        v = channel()["cast"][a[0]]["voice"]; p = os.path.join(STUDIO, f"say-{a[0]}.mp3"); (voice.eleven if v["engine"] == "elevenlabs" else voice.edge)(a[1], v, p); print(p)
    elif c == "host": import host; host.cut(*a[:3])
    elif c == "mouth": import host; host.set_mouth(a[0], a[1], *map(float, a[2:5]), "--patch" in a)
    elif c == "face": import host; host.face(a[0], a[1], *map(float, a[2:10]))
    elif c == "lips": import host; host.lips(*a[:3])
    elif c == "props":
        import cine, host
        if a: host.props(a[0], a[1:])
        else: [print(f"{n:15} {s['about']}") for n, s in cine.props().items()]
    elif c == "channel": check()
    elif c == "new":
        check(); d = epdir(a[0])
        if os.path.exists(d): stop(f"{d} exists; not touching it")
        os.makedirs(d); shutil.copy(os.path.join(ROOT, "references", "episode.json"), d); print("made", f"{d}/episode.json")
    elif c in ("add", "film"): import film; d, _ = episode(a[0]); film.add(d, a[2], a[1])
    elif c == "find": import find; d, _ = episode(a[0]); find.find(d, a[1:7])
    elif c == "scenes": import film; d, _ = episode(a[0]); film.sheets(d, a[1], float(a[2]), float(a[3]))
    elif c == "make": make(a[0])
    elif c == "look": d, _ = episode(a[0]); T = [float(x) for x in a[1:9]]; frames(d, T, f"{d}/look.jpg", len(T), min(360, 1600 // len(T))); print(f"Look at {d}/look.jpg")
    elif c == "render": render(a[0])
    else: print(__doc__)
try: main(sys.argv[1:])
except Stop as e: sys.exit(f"STOP: {e}")
except (IndexError, KeyError) as e:
    if os.environ.get("CLIP_DEBUG"): raise
    sys.exit((f"STOP: missing field {e}" if isinstance(e, KeyError) else "STOP: an argument is missing") + ". See: clip.py help (CLIP_DEBUG=1 shows where)")
