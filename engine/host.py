"""Character pictures: cut out of a flat background, and a drawn mouth that the engine can move."""
import os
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
    im = im.crop(box); im = im.resize((round(im.width * 1100 / im.height), 1100), Image.LANCZOS)
    os.makedirs(place(name), exist_ok=True); p = f"{place(name)}/{pose}.png"; im.save(p); im.save(f"{place(name)}/{pose}.src.png"); grid(im, f"{place(name)}/{pose}-grid.jpg")
    print(f"saved {p}\nLook at {place(name)}/{pose}-grid.jpg, then: clip.py mouth {name} {pose} X Y WIDTH (percent of the picture)")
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
