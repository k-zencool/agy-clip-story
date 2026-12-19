"""Look for free-licence videos: Pexels and Pixabay (free keys in .env), Wikimedia Commons (no key)."""
import io, json, os, re, urllib.parse, urllib.request
from PIL import Image
from common import *
UA = {"User-Agent": "agy-clip-story/1.0 (video clip tool)"}
def key(n):
    p = os.path.join(STUDIO, ".env"); e = dict(l.strip().split("=", 1) for l in open(p) if "=" in l) if os.path.exists(p) else {}
    return os.environ.get(n) or e.get(n)
def get(u, h={}, raw=False):
    r = urllib.request.urlopen(urllib.request.Request(u, headers={**UA, **h}), timeout=40).read(); return r if raw else json.loads(r)
def pexels(q, n):
    k = key("PEXELS_API_KEY")
    if not k: return []
    R = get("https://api.pexels.com/videos/search?" + urllib.parse.urlencode(dict(query=q, per_page=n, orientation="portrait")), {"Authorization": k})["videos"]; out = []
    for v in R:
        F = sorted((f for f in v["video_files"] if f.get("height") and min(f["width"], f["height"]) <= 1100), key=lambda f: f["height"])
        if F: out.append(dict(url=F[-1]["link"], thumb=v["image"], w=F[-1]["width"], h=F[-1]["height"], dur=v["duration"], by=v["user"]["name"], lic="Pexels", page=v["url"]))
    return out
def pixabay(q, n):
    k = key("PIXABAY_API_KEY")
    if not k: return []
    R = get("https://pixabay.com/api/videos/?" + urllib.parse.urlencode(dict(key=k, q=q, per_page=max(3, n), safesearch="true")))["hits"]; out = []
    for v in R:
        f = v["videos"]["large"] if v["videos"].get("large", {}).get("url") else v["videos"]["medium"]
        out.append(dict(url=f["url"], thumb=f.get("thumbnail") or v["videos"]["medium"].get("thumbnail"), w=f["width"], h=f["height"], dur=v["duration"], by=v["user"], lic="Pixabay", page=v["pageURL"]))
    return out
def commons(q, n):
    R = get("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(dict(action="query", format="json", generator="search", gsrsearch=f"filetype:video {q}", gsrnamespace=6, gsrlimit=n * 3, prop="imageinfo", iiprop="url|size|extmetadata", iiurlwidth=400))).get("query", {}).get("pages", {}); out = []
    for p in sorted(R.values(), key=lambda p: p.get("index", 0)):
        i = p["imageinfo"][0]; m = i.get("extmetadata", {}); lic = m.get("LicenseShortName", {}).get("value", "")
        if not re.match(r"(CC0|Public domain|CC BY)", lic) or "NC" in lic or "ND" in lic or i.get("height", 0) < 700 or not 3 <= i.get("duration", 0) <= 900 or i["size"] > 400e6: continue
        out.append(dict(url=i["url"], thumb=i.get("thumburl"), w=i["width"], h=i["height"], dur=i["duration"], by=re.sub(r"<[^>]+>", "", m.get("Artist", {}).get("value", "")).strip()[:60], lic=lic, page=i["descriptionurl"]))
    return out[:n]
def find(d, queries):
    R, F = [], []
    for q in queries:
        for s, n in ((pexels, 8), (pixabay, 5), (commons, 6)):
            try: got = s(q, n)
            except Exception as e: print(f"{s.__name__}: {e}"); continue
            for v in got:
                if not v["thumb"] or any(x["url"] == v["url"] for x in R): continue
                try: im = Image.open(io.BytesIO(get(v["thumb"], raw=True))).convert("RGB")
                except Exception: continue
                c = Image.new("RGB", (320, 240)); im.thumbnail((320, 240)); c.paste(im, ((320 - im.width) // 2, (240 - im.height) // 2)); R.append(dict(v, q=q)); F.append((c, f"{len(R)} {q[:16]} {v['dur']:.0f}s {v['w']}x{v['h']}"))
    if not R: stop("nothing found; try simpler English words" + ("" if key("PEXELS_API_KEY") else ", or have the user put a free PEXELS_API_KEY in " + os.path.join(STUDIO, ".env")))
    R, F = R[:48], F[:48]; save(f"{d}/found.json", R); sheet(F, f"{d}/found.jpg", 8, 200)
    print(f"{len(R)} videos. Look at {d}/found.jpg, then: clip.py add ID KEY NUMBER" + ("" if key("PEXELS_API_KEY") else "  (a free PEXELS_API_KEY gives far better footage)"))
def fetch(d, n):
    R = load(f"{d}/found.json") if os.path.exists(f"{d}/found.json") else stop("run clip.py find first")
    if not 1 <= n <= len(R): stop(f"number 1 to {len(R)}")
    v = R[n - 1]; p = f"{d}/film/_dl{os.path.splitext(urllib.parse.urlparse(v['url']).path)[1] or '.mp4'}"; os.makedirs(f"{d}/film", exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(v["url"], headers=UA), timeout=180) as r, open(p, "wb") as f:
        while b := r.read(1 << 20): f.write(b)
    return p, v
