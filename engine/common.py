import glob, json, os, re, shutil, subprocess, sys
os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUDIO = os.path.abspath(os.path.expanduser(os.environ.get("CLIP_STUDIO", "~/clip-studio")))
CACHE = os.path.join(ROOT, ".cache"); HF = "hyperframes@0.10.49"; GSAP = "https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"
YUNET = "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx"
class Stop(Exception): pass
def stop(m): raise Stop(m)
def load(p): return json.load(open(p, encoding="utf-8"))
def save(p, d):
    with open(p, "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, indent=1)
def tools():
    """Put ffmpeg, ffprobe and node on PATH, from the system or from the packages in .venv."""
    b = os.path.dirname(sys.executable); add = [b]
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        from static_ffmpeg import run
        add.append(os.path.dirname(run.get_or_fetch_platform_executables_else_raise()[0]))
    if node_major() < 22: add.insert(0, b); os.environ["PATH"] = os.pathsep.join(add + [os.environ["PATH"]])
    else: os.environ["PATH"] = os.pathsep.join([os.environ["PATH"]] + add)
def node_major():
    n = shutil.which("node")
    if not n or not shutil.which("npx"): return 0
    m = re.match(r"v(\d+)", subprocess.run([n, "--version"], capture_output=True, text=True).stdout); return int(m[1]) if m else 0
def run(cmd, **k):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", **k)
    if r.returncode: stop(f"{os.path.basename(str(cmd[0]))} failed:\n" + "\n".join((r.stderr + r.stdout).strip().splitlines()[-8:]))
    return r
def hf(*a, cwd): return run([shutil.which("npx"), "--yes", HF, *map(str, a)], cwd=cwd, env={**os.environ, "HYPERFRAMES_NO_TELEMETRY": "1", "DO_NOT_TRACK": "1"})
def probe(p):
    s = json.loads(run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration", "-of", "json", p]).stdout)
    v = next((x for x in s["streams"] if x["codec_type"] == "video"), {}); return v.get("width", 0), v.get("height", 0), float(s["format"].get("duration", 0))
def channel():
    p = os.path.join(STUDIO, "channel.json")
    if not os.path.exists(p): stop(f"No channel yet ({p}). Do the first-run interview: references/first-run.md")
    return load(p)
def epdir(i):
    if not re.fullmatch(r"[\w-]+", i): stop("episode id: letters, digits, - and _ only")
    return os.path.join(STUDIO, "episodes", i)
def episode(i):
    d = epdir(i); p = os.path.join(d, "episode.json")
    if not os.path.exists(p): stop(f"No episode {i}. Run: clip.py new {i}")
    try: return d, load(p)
    except json.JSONDecodeError as e: stop(f"episode.json is not valid JSON: line {e.lineno} column {e.colno}: {e.msg}")
def sheet(frames, out, cols, w):
    """frames: [(PIL image, label)] -> one labelled contact sheet."""
    from PIL import Image, ImageDraw, ImageFont
    cols = min(cols, len(frames)); h = round(w * frames[0][0].height / frames[0][0].width); rows = -(-len(frames) // cols)
    S = Image.new("RGB", (cols * w, rows * h)); d = ImageDraw.Draw(S); f = ImageFont.load_default(size=15)
    for i, (im, t) in enumerate(frames):
        x, y = i % cols * w, i // cols * h; S.paste(im.convert("RGB").resize((w, h)), (x, y)); d.text((x + 4, y + 2), t, fill="yellow", font=f, stroke_width=2, stroke_fill="black")
    S.save(out, quality=82)
