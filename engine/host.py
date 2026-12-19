"""Character pictures: cut out of a flat background, and mouths: six drawn ones (cine look) or a vector one (fast look)."""
import os, re
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from common import *
def mouth(c="#2b1620"):
    o = f'fill="#641a2a" stroke="{c}" stroke-width="5"'; line = f'fill="none" stroke="{c}" stroke-width="6" stroke-linecap="round"'
    tong = '<ellipse cx="50" cy="{}" rx="{}" ry="{}" fill="#e9707f"/>'
    return {"X": f'<path d="M24 46Q50 62 76 46" {line}/>', "M": f'<path d="M29 50Q50 55 71 50" {line}/>',
            "S": f'<path d="M30 46Q50 42 70 46Q64 64 50 64Q36 64 30 46Z" {o}/>',
            "E": f'<path d="M18 42Q50 36 82 42Q76 70 50 70Q24 70 18 42Z" {o}/><path d="M24 44Q50 39 76 44L73 53Q50 50 27 53Z" fill="#fff"/>',
            "O": f'<ellipse cx="50" cy="52" rx="15" ry="19" {o}/>' + tong.format(63, 8, 5),
            "A": f'<path d="M22 36Q50 29 78 36Q78 84 50 84Q22 84 22 36Z" {o}/><path d="M28 38Q50 32 72 38L70 47Q50 43 30 47Z" fill="#fff"/>' + tong.format(73, 15, 7)}
def place(name): return os.path.join(STUDIO, "cast", name)
def cut(name, pose, src):
    """Key out the flat background (colour read from the corners), trim, 1100 px high."""
    im = Image.open(os.path.expanduser(src)).convert("RGBA"); a = np.asarray(im).astype(np.float32)
    if a[..., 3].min() > 200:
        s = max(6, min(a.shape[:2]) // 40); C = np.stack([a[:s, :s], a[:s, -s:]]).reshape(-1, 4)[:, :3]; bg = np.median(C, 0)   # top corners: feet may touch the bottom
        if np.abs(C - bg).mean() > 14: stop("The background is not one flat colour. Redraw it on solid #00FF00 (or #FF00FF when the character has green) and run this again.")
        rgb = a[..., :3]; dist = np.sqrt(((rgb - bg) ** 2).sum(2)); al = np.clip((dist - 60) / 70, 0, 1)
        if bg.max() - bg.min() > 90:   # strong key colour: take its spill off the edges
            hi = bg > bg.mean(); lim = rgb[..., ~hi].max(2); edge = np.asarray(Image.fromarray((al * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(9))) < 250
            for k in np.flatnonzero(hi): rgb[..., k] = np.where(edge, np.minimum(rgb[..., k], lim + 12), rgb[..., k])
        a[..., 3] = al * 255
    im = Image.fromarray(a.clip(0, 255).astype(np.uint8)); box = im.getchannel("A").point(lambda v: 255 * (v > 60)).getbbox()
    if not box or box[2] - box[0] < 80: stop("nothing left after removing the background")
    os.makedirs(place(name), exist_ok=True); im = im.crop(box); im.save(f"{place(name)}/{pose}.raw.png"); im = im.resize((round(im.width * 1100 / im.height), 1100), Image.LANCZOS); p = f"{place(name)}/{pose}.png"; im.save(p); im.save(f"{place(name)}/{pose}.src.png"); grid(im, f"{place(name)}/{pose}-grid.jpg")
    print(f"saved {p}\nLook at {place(name)}/{pose}-grid.jpg, then: clip.py face {name} {pose} HX HY HS X1 Y1 X2 Y2 EW (percent of the picture; first-run.md, part 3)")
def grid(im, out):
    g = Image.new("RGB", im.size, "#777"); g.paste(im, (0, 0), im); d = ImageDraw.Draw(g); f = ImageFont.load_default(size=22)
    for k in range(5, 100, 5):
        x, y = im.width * k / 100, im.height * k / 100; c = "#ff0" if k % 10 == 0 else "#bbb"; d.line((x, 0, x, im.height), fill=c); d.line((0, y, im.width, y), fill=c)
        if k % 10 == 0: d.text((x + 2, 2), str(k), fill="#ff0", font=f, stroke_width=2, stroke_fill="#000"); d.text((2, y + 2), str(k), fill="#ff0", font=f, stroke_width=2, stroke_fill="#000")
    g.thumbnail((700, 800)); g.save(out, quality=85)
def set_mouth(name, pose, x, y, w, patch):
    """Remember where the mouth goes. patch: paint skin over a mouth that is already in the picture."""
    b = f"{place(name)}/{pose}"
    if not os.path.exists(b + ".src.png"): stop(f"no picture {name}/{pose}; run clip.py host first")
    im = Image.open(b + ".src.png").convert("RGBA"); cx, cy, W = im.width * x / 100, im.height * y / 100, im.width * w / 100
    if patch:
        rx, ry = W * .62, W * .42; A = np.asarray(im).astype(np.float32); Y, X = np.mgrid[:im.height, :im.width]; r = np.sqrt(((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2)
        ring = (r > 1) & (r < 1.25) & (A[..., 3] > 250)
        if ring.sum() < 20: stop("the mouth spot is not on the character")
        k = np.clip((1.12 - r) / .24, 0, 1)[..., None] * (A[..., 3:] > 250); up = np.median(A[ring & (Y < cy)][:, :3], 0); dn = np.median(A[ring & (Y >= cy)][:, :3], 0); v = np.clip((Y - cy + ry) / (2 * ry), 0, 1)[..., None]
        A[..., :3] = A[..., :3] * (1 - k) + (up * (1 - v) + dn * v) * k; im = Image.fromarray(A.clip(0, 255).astype(np.uint8))
    im.save(b + ".png"); save(b + ".json", dict(x=x, y=y, w=w)); d = f"{place(name)}/preview"; os.makedirs(d, exist_ok=True); im.save(f"{d}/p.png")
    cells = "".join(f'<div style="position:relative;float:left;height:800px;width:{800 * im.width / im.height:.0f}px">{figure("p.png", dict(x=x, y=y, w=w), only=s)}</div>' for s in "XSA")
    page(d, 3 * round(800 * im.width / im.height), 800, f'<style>.m{{opacity:1!important}}</style>{cells}', 1); shot(d, 0, f"{b}-mouth.png"); print(f"Look at {b}-mouth.png (closed, small, open). Wrong place? Run again with other numbers; an old mouth showing? add --patch")
def figure(src, m, only=None, color="#2b1620"):
    g = "".join(f'<g class="m m{k}">{v}</g>' for k, v in mouth(color).items() if only in (None, k)) if m else ""
    s = f'<svg viewBox="0 0 100 100" style="position:absolute;left:{m["x"] - m["w"] / 2}%;width:{m["w"]}%;top:{m["y"]}%;transform:translateY(-50%);overflow:visible">{g}</svg>' if m else ""
    return f'<img src="{src}" alt="" style="height:100%;display:block">{s}'
def page(d, w, h, body, dur, js="", css="", gsap=True):
    import shutil
    os.makedirs(d, exist_ok=True); shutil.copy(f"{CACHE}/gsap.min.js", d); shutil.copy(f"{ROOT}/fonts/NotoSansThai.ttf", d)
    open(f"{d}/index.html", "w", encoding="utf-8").write(f'''<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>clip</title><script src="gsap.min.js"></script><style>
@font-face{{font-family:"Cap";src:url("NotoSansThai.ttf");font-weight:100 900}}
html,body{{margin:0;background:#000}} #root{{position:relative;width:{w}px;height:{h}px;overflow:hidden;background:#777;font-family:"Cap",sans-serif;font-weight:900;color:#fff}} .m{{opacity:0}}
{css}</style></head><body><div id="root" data-composition-id="main" data-start="0" data-duration="{dur}" data-width="{w}" data-height="{h}">
{body}
</div><script>
const tl=gsap.timeline({{paused:true}});
{js}
tl.set({{}},{{}},{dur});
window.__timelines=window.__timelines||{{}};window.__timelines["main"]=tl;
const fit=()=>document.querySelectorAll("[data-fit]").forEach(e=>{{const m=+e.dataset.fit;e.dataset.s=e.dataset.s||parseFloat(getComputedStyle(e).fontSize);e.style.fontSize=e.dataset.s+"px";const w=e.offsetWidth;if(w>m)e.style.fontSize=e.dataset.s*m/w*.98+"px"}});
fit();document.fonts.load('900 80px "Cap"','กA').then(fit);document.fonts.ready.then(fit);
</script></body></html>''')
def shot(d, t, out):
    import glob, shutil, tempfile
    o = tempfile.mkdtemp(); hf("snapshot", ".", "--at", t, "--no-end", "-o", o, cwd=d); g = sorted(x for x in glob.glob(f"{o}/**/*.png", recursive=True) if "sheet" not in x)
    if not g: stop("no snapshot came back")
    shutil.copy(g[0], out); shutil.rmtree(o)
# ---- the cine look: six mouths drawn by the image model, laid over the same face ----
def face(name, pose, x, y, s, x1, y1, x2, y2, es):
    """Head centre and size, both eyes and their width, in percent of the picture -> the sheet for the film and a reference picture of the head."""
    import cv2
    b = f"{place(name)}/{pose}"
    if not os.path.exists(b + ".src.png"): stop(f"no picture {name}/{pose}; run clip.py host first")
    im = cv2.imread(b + (".raw.png" if os.path.exists(b + ".raw.png") else ".src.png"), -1); h, w = im.shape[:2]; k = min(1900 / h, 1400 / w); W, H = round(w * k), round(h * k); im = cv2.resize(im, (W, H), interpolation=cv2.INTER_LANCZOS4); ox, oy = (1512 - W) // 2, 2688 - H
    C = np.zeros((2688, 1512, 4), np.uint8); C[oy:, ox:ox + W] = im; rgb, al = C[..., :3].copy(), C[..., 3]; hole = (al < 250).astype(np.uint8); grow = cv2.dilate(255 - hole * 255, np.ones((9, 9), np.uint8)); rgb = np.where(((hole > 0) & (grow > 0))[..., None], cv2.resize(cv2.inpaint(cv2.resize(rgb, (756, 1344)), cv2.resize(hole, (756, 1344), interpolation=cv2.INTER_NEAREST), 4, cv2.INPAINT_TELEA), (1512, 2688)), rgb)
    cv2.imwrite(b + ".big.png", np.dstack([rgb, al])); D = cv2.distanceTransform((cv2.resize(al, (756, 1344)) > 128).astype(np.uint8), cv2.DIST_L2, 5); cv2.imwrite(b + ".depth.png", (cv2.GaussianBlur(np.sqrt(D / D.max()), (0, 0), 16) * 255).astype(np.uint8))
    X = lambda v: (ox + v / 100 * W) / 2; Y = lambda v: (oy + v / 100 * H) / 2; S = s / 100 * W / 2; e = es / 100 * W / 4; q = [round(2 * (X(x) - S / 2)), round(2 * (Y(y) - S / 2)), round(2 * S)]
    save(b + ".face.json", dict(s=[756, 1344], eye=[[round(X(a), 1), round(Y(c), 1), round(e * 1.12, 1) if es else 0, round(e, 1) if es else 0] for a, c in ((x1, y1), (x2, y2))], neck=[round(X(x), 1), round(min(1343, Y(y) + S * .47), 1)], head=round(S, 1), crop=q, box=[0, 0, 1, 1]))
    flat = np.full((2688, 1512, 3), 216, np.float32); a = al[..., None] / 255; flat = flat * (1 - a) + rgb * a; P = np.full((q[2], q[2], 3), 216, np.float32); x0, y0 = max(0, q[0]), max(0, q[1]); x9, y9 = min(1512, q[0] + q[2]), min(2688, q[1] + q[2]); P[y0 - q[1]:y9 - q[1], x0 - q[0]:x9 - q[0]] = flat[y0:y9, x0:x9]
    cv2.imwrite(b + "-head.png", cv2.resize(P, (1024, 1024), interpolation=cv2.INTER_AREA)); G = P.copy(); z = q[2] / 1024
    for a, c in ((x1, y1), (x2, y2)): cv2.ellipse(G, (int(2 * X(a) - q[0]), int(2 * Y(c) - q[1])), (int(2.24 * e) or 1, int(2 * e) or 1), 0, 0, 360, (0, 0, 255), max(2, int(5 * z)))
    cv2.imwrite(b + "-head-check.jpg", cv2.resize(G, (500, 500), interpolation=cv2.INTER_AREA)); print(f"Look at {b}-head-check.jpg: whole head inside with a little room, red rings on the eyes. Then draw the mouth sheet from {b}-head.png (first-run.md, part 3) and run: clip.py lips {name} {pose} SHEET")
def lips(name, pose, sheet):
    """Sheet of 3x2 heads (closed, small, AH / EE, OH, OO) -> strip of mouths registered on the face."""
    import cv2
    b = f"{place(name)}/{pose}"
    if not os.path.exists(b + ".face.json"): stop(f"run clip.py face {name} {pose} first")
    F = load(b + ".face.json"); x0, y0, s = F["crop"]; big = cv2.imread(b + ".big.png", -1); a = big[..., 3:] / 255; flat = (big[..., :3] * a + 216 * (1 - a)).astype(np.uint8); T = cv2.warpAffine(flat, np.float32([[1, 0, -x0], [0, 1, -y0]]), (s, s), borderValue=(216,) * 3); g0 = cv2.cvtColor(T, cv2.COLOR_BGR2GRAY)
    sh = cv2.imread(os.path.expanduser(sheet)); 
    if sh is None: stop(f"cannot read {sheet}")
    h, w = sh.shape[0] // 2, sh.shape[1] // 3
    if not .8 < w / h < 1.25: stop(f"the sheet must be 3 square cells wide and 2 high (3:2), this one is {sh.shape[1]}x{sh.shape[0]}")
    R = []; score = []
    for i in range(6):
        r, q = divmod(i, 3); c = cv2.resize(sh[r * h + 2:(r + 1) * h - 2, q * w + 2:(q + 1) * w - 2], (w, h)); g = cv2.cvtColor(c, cv2.COLOR_BGR2GRAY); m = np.zeros_like(g); m[int(h * .08):int(h * .58), int(w * .05):int(w * .95)] = 255; A = np.float32([[w / s, 0, 0], [0, h / s, 0]])
        try: cc, A = cv2.findTransformECC(cv2.GaussianBlur(g0, (0, 0), 2), cv2.GaussianBlur(g, (0, 0), 1), A, cv2.MOTION_AFFINE, (3, 200, 1e-6), m, 5)
        except cv2.error: cc = 0
        score.append(cc); R.append(cv2.warpAffine(c, A, (s, s), flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE).astype(np.float32))
    if min(score) < .93: stop(f"cell {int(np.argmin(score)) + 1} does not show the same head (match {min(score):.2f}, needs .93). Draw the sheet again with {b}-head.png as the reference")
    u = s / 1024 * 1.28; bl = lambda z, r: cv2.GaussianBlur(z, (0, 0), r * u); D = [np.abs(bl(q, 2) - bl(R[0], 2)).max(2) * (np.arange(s)[:, None] > s * .5) for q in R]; masks = []
    for k in D:
        m = (k > 16).astype(np.uint8); n, lab, st, _ = cv2.connectedComponentsWithStats(m)
        for j in range(1, n):
            if st[j, 4] < 240 * u * u: m[lab == j] = 0
        masks.append(m)
    if not all(m.any() for m in masks[1:]): stop(f"mouth {1 + [bool(m.any()) for m in masks[1:]].index(False) + 1} looks closed: draw the sheet again, six clearly different mouths")
    al = [cv2.morphologyEx(cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(20 * u) | 1,) * 2)), cv2.MORPH_CLOSE, np.ones((int(23 * u),) * 2, np.uint8)).astype(np.float32) for m in masks]; al = [bl(m, 4.7) for m in al]; al[0][:] = 0; Y, X = np.where(np.max(al, 0) > .01); v0, v1, h0, h1 = max(0, Y.min() - 4), min(s, Y.max() + 5), max(0, X.min() - 4), min(s, X.max() + 5); out = []; pv = []; fix = bl(T.astype(np.float32), 21) - bl(R[0], 21)
    for q, m in zip(R, al): p = np.clip(q + fix, 0, 255); out.append(np.dstack([p, m * 255])[v0:v1, h0:h1]); pv.append(T * (1 - m[..., None]) + p * m[..., None])
    z = min(1, 1300 / (h1 - h0)); out = [cv2.resize(q, None, fx=z, fy=z, interpolation=cv2.INTER_AREA) for q in out]; cv2.imwrite(b + ".lips.png", np.hstack(out).clip(0, 255).astype(np.uint8)); F["box"] = [(x0 + int(h0)) / 2, (y0 + int(v0)) / 2, int(h1 - h0) / 2, int(v1 - v0) / 2]; save(b + ".face.json", F)
    cv2.imwrite(b + "-lips.jpg", cv2.resize(np.vstack([np.hstack(pv[:3]), np.hstack(pv[3:])]).clip(0, 255).astype(np.uint8), (900, 600), interpolation=cv2.INTER_AREA)); print(f"mouths ready. Look at {b}-lips.jpg once: six clean mouths, no seams")
def props(sheet, names):
    """A sheet of objects on flat green, in reading order -> one cut-out picture each, kept for every clip."""
    import cv2
    im = cv2.imread(os.path.expanduser(sheet)); P = os.path.join(STUDIO, "props"); os.makedirs(P, exist_ok=True)
    if im is None: stop(f"cannot read {sheet}")
    bad = [n for n in names if not re.fullmatch(r"[a-z][\w-]*", n) or n in load(os.path.join(ROOT, "props", "props.json"))]
    if bad: stop(f"prop names: small Latin letters, not the name of a built-in prop: {', '.join(bad)}")
    f = im.astype(np.float32); h, w = im.shape[:2]; bg = np.median(np.vstack([f[:8].reshape(-1, 3), f[-8:].reshape(-1, 3)]), 0); hi = bg > bg.mean()
    if bg.max() - bg.min() < 90: stop("the sheet needs one flat strong background: #00FF00 (or #FF00FF for green objects)")
    d = f[..., hi].min(2) - f[..., ~hi].max(2); a = 1 - np.clip((d - 25) / 110, 0, 1); band = cv2.dilate((a < .9).astype(np.uint8), np.ones((7, 7), np.uint8)) > 0; lim = f[..., ~hi].mean(2) + 6
    for k in np.flatnonzero(hi): f[..., k] = np.where(band, np.minimum(f[..., k], lim), f[..., k])
    cols = min(3, len(names)); rows = -(-len(names) // cols); n, lab, st, ce = cv2.connectedComponentsWithStats(cv2.dilate((a > .5).astype(np.uint8), np.ones((9, 9), np.uint8))); cells = {}
    for j in range(1, n):
        if st[j, 4] > w * h * 2e-4: cells.setdefault(min(rows - 1, int(ce[j][1] * rows / h)) * cols + min(cols - 1, int(ce[j][0] * cols / w)), []).append(j)
    if sorted(cells) != list(range(len(names))): stop(f"found objects in cells {[c + 1 for c in sorted(cells)]} of a {cols}x{rows} grid, but {len(names)} names were given")
    S = []
    for i, nm in enumerate(names):
        m = np.isin(lab, cells[i]); y, x = np.where(m); y0, y1, x0, x1 = max(0, y.min() - 3), y.max() + 4, max(0, x.min() - 3), x.max() + 4; c = cv2.resize(f[y0:y1, x0:x1].clip(0, 255), None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC); q = cv2.resize((a * m)[y0:y1, x0:x1].astype(np.float32), None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC); q = np.clip((q - .27) * 1.7, 0, 1) * 255
        o = np.dstack([c, q]).clip(0, 255).astype(np.uint8); z = min(1, 1100 / max(o.shape[:2])); o = cv2.resize(o, None, fx=z, fy=z, interpolation=cv2.INTER_AREA); cv2.imwrite(f"{P}/{nm}.webp", o, [cv2.IMWRITE_WEBP_QUALITY, 92]); g = Image.new("RGB", (o.shape[1], o.shape[0]), "#50326e"); r = Image.fromarray(cv2.cvtColor(o, cv2.COLOR_BGRA2RGBA)); g.paste(r, (0, 0), r); t = Image.new("RGB", (300, 300), "#50326e"); g.thumbnail((290, 290)); t.paste(g, (5, 5)); S.append((t, nm))
    sheet_ = os.path.join(P, "sheet.jpg"); common_sheet(S, sheet_, 6, 200); print(f"{len(names)} props saved. Look at {sheet_} once")
common_sheet = sheet
