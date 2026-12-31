"""Build one lucky story: 4 pin/post images (1000x1500) + one YouTube Short (1080x1920).
Usage: python3 build.py story-<slug>.json [layout]
Output: ../media/<slug>/
"""
import json, os, sys, hashlib, subprocess, random, urllib.parse
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BASE)
UA = "winners-media/1.0 (projectshadowpages@gmail.com)"
WHITE, BLACK, YELLOW = (255, 255, 255), (0, 0, 0), (255, 214, 0)
CACHE = os.path.join(BASE, "cache"); os.makedirs(CACHE, exist_ok=True)
MUSIC = os.path.join(ROOT, "own-music")  # own generated tracks only, no third-party music

def font(w, s): return ImageFont.truetype(os.path.join(BASE, "fonts", f"Inter-{w}.otf"), s)

def commons(fname, width=1600):
    """Download a Commons file (thumb of given width; PNG for svg)."""
    fname = fname.replace(" ", "_")
    out = os.path.join(CACHE, fname.replace("/", "_") + (".png" if fname.lower().endswith(".svg") else ""))
    if os.path.exists(out) and os.path.getsize(out) > 1000: return out
    md = hashlib.md5(fname.encode()).hexdigest()
    q = urllib.parse.quote(fname)
    ext = ".png" if fname.lower().endswith(".svg") else ""
    urls = [f"https://upload.wikimedia.org/wikipedia/commons/thumb/{md[0]}/{md[:2]}/{q}/{w}px-{q}{ext}" for w in ([width] if width in (330, 500, 960, 1280, 1920) else []) + [1280, 960]]
    urls.append(f"https://upload.wikimedia.org/wikipedia/commons/{md[0]}/{md[:2]}/{q}")
    for u in urls:
        r = subprocess.run(["curl", "-s", "-f", "-L", "--max-time", "40", "--retry", "1", "--retry-delay", "5", "-A", UA, "-o", out, u])
        if r.returncode == 0 and os.path.getsize(out) > 1000: return out
    raise SystemExit("download failed: " + fname)

def open_photo(spec):
    """Open a Commons photo; optional "crop": [left, top, right, bottom] as fractions of the image."""
    im = Image.open(commons(spec["file"])).convert("RGB")
    if spec.get("crop"):
        l, t, r, b = spec["crop"]; im = im.crop((round(l * im.width), round(t * im.height), round(r * im.width), round(b * im.height)))
    return im

def fit_font(t, size, maxw, w="Medium"):
    """Largest font <= size (min 16) whose text fits maxw."""
    d = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    while size > 16 and d.textlength(t, font=font(w, size)) > maxw: size -= 1
    return font(w, size)

def cover_crop(im, w, h):
    s = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))

def wrap(d, text, f, maxw):
    lines, cur = [], ""
    for word in text.split():
        t = (cur + " " + word).strip()
        if d.textlength(t, font=f) <= maxw: cur = t
        else: lines.append(cur); cur = word
    if cur: lines.append(cur)
    return lines

def text_block(d, x, y, text, f, fill, maxw, lh=1.2, center_w=None):
    for l in wrap(d, text, f, maxw):
        xx = x if center_w is None else (center_w - d.textlength(l, font=f)) / 2
        d.text((xx, y), l, font=f, fill=fill); y += int(f.size * lh)
    return y

def darken(im, top=0.15, bottom=0.85):
    """Vertical dark gradient for readability."""
    g = Image.new("L", (1, 256))
    for i in range(256):
        t = i / 255
        g.putpixel((0, i), int(255 * (0.35 + 0.6 * abs(t - 0.45) * 1.6 if t > 0.45 else 0.55)))
    g = g.resize(im.size)
    black = Image.new("RGB", im.size, BLACK)
    return Image.composite(black, im, g.point(lambda v: min(v, 235)))

def colour_bar(d, x, y, w, h, cols):
    n = len(cols)
    if n == 0:
        return
    for i, c in enumerate(cols):
        d.rectangle([x + i * w // n, y, x + (i + 1) * w // n, y + h], fill=tuple(c))
    d.rectangle([x, y, x + w, y + h], outline=WHITE, width=3)

MAP_CREDIT = "Map: own graphic; borders: GSHHG (via Basemap)"
def render_map(spec, W, H, credit=True):
    """Dark map with route. spec: {bbox:[lon0,lat0,lon1,lat1], points:[{name,lat,lon,dx,dy}], route:[i,...], label}"""
    import math, io
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.basemap import Basemap
    lon0, lat0, lon1, lat1 = spec["bbox"]
    my = lambda la: math.log(math.tan(math.pi / 4 + math.radians(la) / 2))
    # widen bbox so it matches the W/H aspect in Mercator
    xs, ys = math.radians(lon1 - lon0), my(lat1) - my(lat0)
    want = W / H
    if xs / ys < want:
        ext = (ys * want - xs) / 2; lon0 -= math.degrees(ext); lon1 += math.degrees(ext)
    else:
        ext = (xs / want - ys) / 2; yc0, yc1 = my(lat0) - ext, my(lat1) + ext
        inv = lambda y: math.degrees(2 * math.atan(math.exp(y)) - math.pi / 2); lat0, lat1 = inv(yc0), inv(yc1)
    fig = plt.figure(figsize=(W / 100, H / 100), dpi=100); ax = fig.add_axes([0, 0, 1, 1])
    fig.patch.set_facecolor("#0b1622")
    bm = Basemap(projection="merc", llcrnrlon=lon0, llcrnrlat=lat0, urcrnrlon=lon1, urcrnrlat=lat1, resolution="l", ax=ax)
    bm.drawmapboundary(fill_color="#0b1622"); bm.fillcontinents(color="#2a2f36", lake_color="#0b1622")
    bm.drawcountries(color="#9aa3ad", linewidth=1.6); bm.drawstates(color="#6b7480", linewidth=1.0); bm.drawcoastlines(color="#9aa3ad", linewidth=1.0)
    k = W / 1080  # scale marks and labels with the image size
    pts = spec["points"]; xy = [bm(p["lon"], p["lat"]) for p in pts]
    r = spec.get("route", [])
    for a, b in zip(r, r[1:]):
        ax.annotate("", xy=xy[b], xytext=xy[a], arrowprops=dict(arrowstyle="-|>", color="#ffd600", lw=6 * k, linestyle="--", mutation_scale=44 * k, shrinkA=16 * k, shrinkB=16 * k))
    for p, (x, y) in zip(pts, xy):
        ax.plot(x, y, "o", ms=20 * k, color="#ffd600", mec="white", mew=3 * k)
        ax.annotate(p["name"], (x, y), xytext=(p.get("dx", 18) * k, p.get("dy", 14) * k), textcoords="offset points",
                    color="white", fontsize=p.get("fs", 24) * k, fontweight="bold", fontfamily="DejaVu Sans")
    if spec.get("label"):
        ax.text(0.5, 0.05, spec["label"], transform=ax.transAxes, ha="center", color="#ffd600", fontsize=32 * k, fontweight="bold")
    if credit: ax.text(0.98, 0.015, MAP_CREDIT, transform=ax.transAxes, ha="right", color="#c0c6cc", fontsize=11 * k, bbox=dict(facecolor="#0b1622", edgecolor="none", pad=3))
    buf = io.BytesIO(); fig.savefig(buf, format="png", dpi=100, facecolor=fig.get_facecolor()); plt.close(fig)
    buf.seek(0); return Image.open(buf).convert("RGB").resize((W, H))

class Club:
    def __init__(self, path, layout=None):
        self.c = json.load(open(path))
        self.out = os.path.join(ROOT, "media", self.c["slug"]); os.makedirs(self.out, exist_ok=True)
        self.acc = tuple(self.c["accent"])
        self.flag = Image.open(commons(self.c["flag_file"], 330)).convert("RGBA")
        self.logo = Image.open(os.path.join(BASE, "logo.png")).convert("RGB")
        self.crest = Image.open(commons(self.c["logo"]["file"], 600)).convert("RGBA") if self.c.get("logo") else None
        cv = self.c["cover"]
        self.cover = render_map(cv["map"], 1080, 1920, credit=False) if cv.get("map") else open_photo(cv)
        self.layout = layout or "A"

    def flag_img(self, h):
        f = self.flag.resize((round(self.flag.width * h / self.flag.height), h), Image.LANCZOS)
        bg = Image.new("RGB", f.size, WHITE); bg.paste(f, (0, 0), f)
        ImageDraw.Draw(bg).rectangle([0, 0, bg.width - 1, bg.height - 1], outline=(200, 200, 200), width=2)
        return bg

    def paste_logo(self, im, x, y, s):
        lg = self.logo.resize((s, s), Image.LANCZOS)
        m = Image.new("L", (s, s), 0); ImageDraw.Draw(m).ellipse([0, 0, s - 1, s - 1], fill=255)
        im.paste(lg, (x, y), m)

    # ---------- slides (generic W x H) ----------
    def slide_cover(self, W, H, short=False):
        im = darken(cover_crop(self.cover, W, H)); d = ImageDraw.Draw(im)
        m = 90 if short else 40
        self.paste_logo(im, m, m, 150 if not short else 170)
        fl = self.flag_img(70 if not short else 80); im.paste(fl, (W - m - fl.width, m + 30))
        f = font("ExtraBold", 104 if not short else 116)
        lines = self.c["hook"]; y = H * 0.50 - len(lines) * f.size * 1.08 / 2
        for l in lines:
            col = YELLOW if l.startswith("*") else WHITE; l = l.lstrip("*")
            while d.textlength(l, font=f) > W - 80: f = font("ExtraBold", f.size - 4)
            d.text(((W - d.textlength(l, font=f)) / 2, y), l, font=f, fill=col); y += int(f.size * 1.08)
        if self.c.get("hook_note"):
            fn = font("Medium", 38); t = "(" + self.c["hook_note"] + ")"
            d.text(((W - d.textlength(t, font=fn)) / 2, y + 10), t, font=fn, fill=WHITE); y += 60
        # club name: big, one line, short form in capitals
        t = self.c.get("short", self.c["name"]).upper()
        fn = font("ExtraBold", 120 if short else 110)
        while d.textlength(t, font=fn) > W - 90: fn = font("ExtraBold", fn.size - 4)
        y2 = H - (620 if short else 330)
        d.text(((W - d.textlength(t, font=fn)) / 2, y2), t, font=fn, fill=WHITE)
        colour_bar(d, (W - 360) // 2, y2 + int(fn.size * 1.25), 360, 30, self.c["colours"])
        cr = self.c["cover"]["credit"]; fc = fit_font(cr, 26, W - 60)
        d.text(((W - d.textlength(cr, font=fc)) / 2, H - (420 if short else 60)), cr, font=fc, fill=WHITE)
        return im

    def slide_profile(self, W, H, short=False):
        im = Image.new("RGB", (W, H), BLACK); d = ImageDraw.Draw(im)
        d.rectangle([0, 0, W, 14], fill=self.acc)
        m = 90 if short else 40
        self.paste_logo(im, m, m + 10, 120)
        fl = self.flag_img(70); im.paste(fl, (W - m - fl.width, m + 35))
        y = 230 if not short else 260
        y = text_block(d, 60, y, self.c["name"].upper(), font("ExtraBold", 70 if not short else 84), WHITE, W - 120, lh=1.1) + 20
        colour_bar(d, 60, y, W - 120, 40, self.c["colours"]); y += 90
        if self.crest is not None:
            ch = 200 if not short else 190
            cr = self.crest.resize((round(self.crest.width * ch / self.crest.height), ch), Image.LANCZOS)
            im.paste(cr, ((W - cr.width) // 2, y), cr); y += ch + 8
            fc = font("Medium", 22); t = self.c["logo"]["credit"]
            d.text(((W - d.textlength(t, font=fc)) / 2, y), t, font=fc, fill=WHITE); y += 50
        fk, fv, gap = (font("Bold", 30), font("SemiBold", 46), 26) if not short else (font("Bold", 38), font("SemiBold", 56), 32)
        for k, v in self.c["profile"]:
            d.text((60, y), k, font=fk, fill=self.acc); y += fk.size + 12
            y = text_block(d, 60, y, v, fv, WHITE, W - 120, lh=1.15) + gap
        return im

    def slide_fact(self, W, H, i, short=False):
        fct = self.c["facts"][i]
        if fct.get("map"):
            return self.slide_map(W, H, fct, short)
        if fct.get("photo"):
            im = open_photo(fct["photo"])
            im = ImageEnhance.Brightness(cover_crop(im, W, H)).enhance(0.38)
        else:  # no own photo: blurred, very dark cover photo as background
            im = cover_crop(self.cover, W, H).filter(ImageFilter.GaussianBlur(18))
            im = ImageEnhance.Brightness(im).enhance(0.22)
        d = ImageDraw.Draw(im)
        lay = self.layout
        d.rectangle([0, 0, W, 14], fill=self.acc)
        m = 90 if short else 40
        self.paste_logo(im, m, m + 10, 110)
        fl = self.flag_img(60); im.paste(fl, (W - m - fl.width, m + 35))
        fb = font("ExtraBold", 190 if not short else 210)
        while d.textlength(fct["big"], font=fb) > W - 100: fb = font("ExtraBold", fb.size - 8)
        y = H * (0.28 if not short else 0.27)
        fh, fbody = (font("ExtraBold", 62), font("Medium", 44)) if not short else (font("ExtraBold", 80), font("Medium", 58))
        if lay in ("A", "C"):
            d.text(((W - d.textlength(fct["big"], font=fb)) / 2, y), fct["big"], font=fb, fill=self.acc)
            y += fb.size * 1.15
            y = text_block(d, 0, y, fct["head"], fh, WHITE, W - 120, lh=1.1, center_w=W) + 40
            y = text_block(d, 0, y, fct["body"], fbody, WHITE, W - 140, lh=1.3, center_w=W)
        else:
            d.text((60, y), fct["big"], font=fb, fill=self.acc); y += fb.size * 1.15
            d.rectangle([60, y, 260, y + 10], fill=self.acc); y += 40
            y = text_block(d, 60, y, fct["head"], fh, WHITE, W - 120, lh=1.1) + 40
            y = text_block(d, 60, y, fct["body"], fbody, WHITE, W - 120, lh=1.3)
        if fct.get("photo"):
            t = fct["photo"]["credit"]; fc = fit_font(t, 24, W - 60)
            d.text(((W - d.textlength(t, font=fc)) / 2, H - (420 if short else 60)), t, font=fc, fill=WHITE)
        return im

    def slide_map(self, W, H, fct, short=False):
        im = Image.new("RGB", (W, H), BLACK); d = ImageDraw.Draw(im)
        d.rectangle([0, 0, W, 14], fill=self.acc)
        m = 90 if short else 40
        self.paste_logo(im, m, m + 10, 110)
        fl = self.flag_img(60); im.paste(fl, (W - m - fl.width, m + 35))
        fh, fbody = (font("ExtraBold", 62), font("Medium", 42)) if not short else (font("ExtraBold", 76), font("Medium", 52))
        y = 230 if not short else 270
        y = text_block(d, 0, y, fct["head"], fh, self.acc, W - 120, lh=1.1, center_w=W) + 30
        mh = 760 if not short else 820
        mp = render_map(fct["map"], W, mh); im.paste(mp, (0, int(y))); y += mh + 30
        text_block(d, 0, y, fct["body"], fbody, WHITE, W - 140, lh=1.3, center_w=W)
        return im

    def slide_story(self, W, H, short=False):
        st = self.c["story"]
        im = cover_crop(self.cover, W, H).filter(ImageFilter.GaussianBlur(14))
        im = ImageEnhance.Brightness(im).enhance(0.25); d = ImageDraw.Draw(im)
        d.rectangle([0, 0, W, 14], fill=self.acc)
        m = 90 if short else 40
        self.paste_logo(im, m, m + 10, 110)
        fl = self.flag_img(60); im.paste(fl, (W - m - fl.width, m + 35))
        y = H * (0.22 if not short else 0.24)
        fl_ = font("Bold", 40 if not short else 48); t = "THE STORY"
        d.text(((W - d.textlength(t, font=fl_)) / 2, y), t, font=fl_, fill=self.acc); y += fl_.size + 20
        d.rectangle([(W - 160) // 2, y, (W + 160) // 2, y + 8], fill=self.acc); y += 50
        fh, fb = (font("ExtraBold", 70), font("Medium", 46)) if not short else (font("ExtraBold", 86), font("Medium", 58))
        y = text_block(d, 0, y, st["head"], fh, WHITE, W - 120, lh=1.1, center_w=W) + 45
        text_block(d, 0, y, st["body"], fb, WHITE, W - 140, lh=1.35, center_w=W)
        return im

    def slide_end(self, W, H, short=False):
        im = Image.new("RGB", (W, H), BLACK); d = ImageDraw.Draw(im)
        s = 420 if not short else 560; self.paste_logo(im, (W - s) // 2, int(H * 0.16), s)
        y = int(H * 0.16) + s + 80
        y = text_block(d, 0, y, self.c["question"], font("ExtraBold", 70 if not short else 84), WHITE, W - 140, lh=1.15, center_w=W) + 50
        t = "A new lucky story every day"; f = font("Bold", 44 if not short else 56)
        d.text(((W - d.textlength(t, font=f)) / 2, y), t, font=f, fill=self.acc)
        return im

    # ---------- outputs ----------
    def post_images(self):
        W, H = 1000, 1500
        best = max(range(len(self.c["facts"])), key=lambda i: 1 if self.c["facts"][i].get("photo") else 0)
        imgs = [self.slide_cover(W, H), self.slide_story(W, H), self.slide_profile(W, H), self.slide_end(W, H)]
        paths = []
        for n, im in enumerate(imgs, 1):
            p = os.path.join(self.out, f"{self.c['slug']}-post-{n}.jpg"); im.save(p, quality=90); paths.append(p)
        return paths

    def short(self):
        W, H = 1080, 1920
        frames = [(self.slide_cover(W, H, True), 3.5), (self.slide_story(W, H, True), 7.5), (self.slide_profile(W, H, True), 7.0)]
        for i in range(len(self.c["facts"])):
            frames.append((self.slide_fact(W, H, i, True), 6.2))
        frames.append((self.slide_end(W, H, True), 3.0))
        for f in os.listdir(self.out):
            if f.startswith(self.c["slug"] + "-short-") and f.endswith(".jpg"): os.remove(os.path.join(self.out, f))
        tmp = os.path.join(self.out, "tmp"); os.makedirs(tmp, exist_ok=True)
        clips = []
        for n, (im, dur) in enumerate(frames):
            p = os.path.join(tmp, f"f{n:02d}.png"); im.save(p)
            c = os.path.join(tmp, f"c{n:02d}.mp4"); fr = int(dur * 30)
            # slow zoom-in (Ken Burns) for movement
            vf = (f"scale=2160:3840,zoompan=z='min(zoom+0.0004,1.04)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
                  f":d={fr}:s={W}x{H}:fps=30,format=yuv420p")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", p, "-vf", vf, "-frames:v", str(fr),
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", c], check=True)
            clips.append((c, dur))
        # crossfades
        inputs, filt, last, off = [], [], "[0:v]", 0.0
        for c, _ in clips: inputs += ["-i", c]
        for k in range(1, len(clips)):
            off += clips[k - 1][1] - 0.4
            lab = f"[v{k}]"
            filt.append(f"{last}[{k}:v]xfade=transition=fade:duration=0.4:offset={off:.2f}{lab}"); last = lab
        total = sum(d for _, d in clips) - 0.4 * (len(clips) - 1)
        def dur(f):
            r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", os.path.join(MUSIC, f)], capture_output=True, text=True)
            return float(r.stdout.strip() or 0)
        # only tracks long enough for this Short (shorter ones stay for shorter formats)
        tracks = sorted(f for f in os.listdir(MUSIC) if f.endswith(".mp3") and dur(f) >= total + 1)
        track = os.path.join(MUSIC, self.c["music"]) if self.c.get("music") else os.path.join(MUSIC, tracks[int(hashlib.md5(self.c["slug"].encode()).hexdigest(), 16) % len(tracks)])
        inputs += ["-i", track]
        filt.append(f"[{len(clips)}:a]atrim=0:{total:.2f},afade=t=in:d=0.5,afade=t=out:st={total-1.5:.2f}:d=1.5,volume=0.8[a]")
        out = os.path.join(self.out, f"{self.c['slug']}-short.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(filt),
                        "-map", last, "-map", "[a]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-profile:v", "high", "-preset", "veryfast", "-crf", "21",
                        "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "-t", f"{total:.2f}", out], check=True)
        # keep stills for checking
        for n, (im, _) in enumerate(frames): im.save(os.path.join(self.out, f"{self.c['slug']}-short-{n+1:02d}.jpg"), quality=85)
        subprocess.run(["rm", "-rf", tmp])
        return out, os.path.basename(track), total

if __name__ == "__main__":
    c = Club(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    posts = c.post_images(); vid, track, total = c.short()
    print(json.dumps({"posts": posts, "short": vid, "music": track, "seconds": round(total, 1)}, indent=1))
