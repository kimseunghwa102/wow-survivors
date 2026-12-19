"""Korean street pieces for WOW Building Breaker: hanok shop houses (curved giwa roofs, dancheong, lattice windows,
Korean signboards), Euljiro-style neon signs, and an enterable Korean BBQ restaurant with grill tables."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc'
FONTB = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'

SHOP_NAMES = ['백반집', '전주집', '을지맥옥', '국밥집', '포장마차', '분식', '치킨호프', '노래방', '순대국', '떡볶이',
              '삼겹살', '냉면', '호프', '감자탕', '곱창', '족발', '칼국수', '닭갈비', '만두', '해장국']
NEON = [((60, 255, 120), (10, 40, 20)), ((255, 60, 170), (40, 5, 30)), ((255, 70, 60), (40, 8, 6)),
        ((90, 170, 255), (6, 16, 40)), ((255, 210, 70), (40, 30, 6)), ((190, 110, 255), (22, 8, 40))]


def _font(size, bold=False):
    return ImageFont.truetype(FONTB if bold else FONT, size, index=1)


def sign_wood(path, text, w=1024, h=256):
    """a carved wooden signboard: dark varnished board, golden letters, a thin frame"""
    im = Image.new('RGB', (w, h), (92, 52, 26))
    d = ImageDraw.Draw(im)
    r = np.random.default_rng(len(text))
    for y in range(0, h, 3):
        c = int(80 + 25 * math.sin(y * 0.11 + r.random()))
        d.line([(0, y), (w, y)], fill=(c + 14, int(c * 0.6), int(c * 0.3)))
    d.rectangle([6, 6, w - 7, h - 7], outline=(50, 26, 12), width=12)
    d.rectangle([22, 22, w - 23, h - 23], outline=(170, 120, 60), width=4)
    f = _font(int(h * 0.62))
    tw = d.textlength(text, font=f)
    x = (w - tw) / 2
    d.text((x + 4, h * 0.13 + 4), text, font=f, fill=(40, 20, 8))
    d.text((x, h * 0.13), text, font=f, fill=(250, 214, 120))
    im.save(path, quality=90)
    return path


def sign_neon(path, text, col, bg, vertical=True, w=256, h=1024):
    """a neon sign: dark box, glowing tube letters with a soft halo, a coloured border tube"""
    if not vertical:
        w, h = h, w
    base = Image.new('RGB', (w, h), bg)
    glow = Image.new('RGB', (w, h), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    n = len(text)
    if vertical:
        size = int(min(w * 0.78, (h - 80) / n * 0.92))
        f = _font(size)
        y = (h - n * size * 1.02) / 2
        for ch in text:
            tw = gd.textlength(ch, font=f)
            gd.text(((w - tw) / 2, y - size * 0.12), ch, font=f, fill=col)
            y += size * 1.02
    else:
        size = int(min(h * 0.62, (w - 80) / n * 0.95))
        f = _font(size)
        tw = gd.textlength(text, font=f)
        gd.text(((w - tw) / 2, (h - size) / 2 - size * 0.12), text, font=f, fill=col)
    gd.rectangle([10, 10, w - 11, h - 11], outline=col, width=8)
    halo = glow.filter(ImageFilter.GaussianBlur(14))
    out = Image.blend(base, halo, 0.0)
    a = np.asarray(base).astype(np.int32) + np.asarray(halo).astype(np.int32) * 9 // 10 + np.asarray(glow).astype(np.int32)
    core = np.asarray(glow).astype(np.int32)
    a = np.where(core.sum(2, keepdims=True) > 60, np.minimum(255, core + 120), a)     # white-hot tube cores
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(path, quality=92)
    return path


def tex_giwa(path, n=512):
    """dark grey Korean roof tiles: rows of round convex tiles (sugiwa) over concave ones, light at the crests"""
    x = np.arange(n)[None, :].repeat(n, 0).astype(float)
    y = np.arange(n)[:, None].repeat(n, 1).astype(float)
    ph = (x % 64) / 64.0
    crest = np.cos((ph - 0.5) * math.pi) ** 2
    rows = (y % 64) / 64.0
    lap = np.clip(1 - rows * 3.0, 0, 1) * 0.35
    v = 0.18 + 0.16 * crest - lap * 0.5
    r = np.random.default_rng(3).random((n // 64 + 1, n // 64 + 1))
    v = v * (0.9 + 0.2 * r[(y // 64).astype(int), (x // 64).astype(int)])
    c = np.stack([v * 0.95, v * 1.0, v * 1.08], 2)
    Image.fromarray(np.clip(c * 255, 0, 255).astype(np.uint8)).save(path, quality=90)
    return path


def tex_dancheong(path, w=512, h=128):
    """painted beams: green ground, red and white bands, a row of lotus-like rosettes"""
    im = Image.new('RGB', (w, h), (36, 120, 96))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w, 14], fill=(170, 40, 34))
    d.rectangle([0, h - 14, w, h], fill=(170, 40, 34))
    d.rectangle([0, 14, w, 20], fill=(240, 230, 210))
    d.rectangle([0, h - 20, w, h - 14], fill=(240, 230, 210))
    for cx in range(32, w, 64):
        cy = h // 2
        d.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], fill=(230, 120, 40))
        d.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], fill=(240, 230, 210))
        d.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=(200, 40, 40))
        d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=(250, 210, 60))
    im.save(path, quality=90)
    return path


def tex_changho(path, n=256):
    """lattice windows glowing warm from inside (the wood stays dark)"""
    im = Image.new('RGB', (n, n), (255, 214, 150))
    d = ImageDraw.Draw(im)
    for k in range(0, n + 1, n // 6):
        d.line([(k, 0), (k, n)], fill=(70, 40, 20), width=7)
        d.line([(0, k), (n, k)], fill=(70, 40, 20), width=7)
    d.rectangle([0, 0, n - 1, n - 1], outline=(60, 34, 16), width=14)
    im.save(path, quality=90)
    return path


def tex_meat(path, cooked=False, n=256):
    """pork belly: pink/white layered stripes (raw) or browned with grill marks (cooked)"""
    y = np.arange(n)[:, None].repeat(n, 1).astype(float)
    x = np.arange(n)[None, :].repeat(n, 0).astype(float)
    bands = (np.sin(y / n * math.pi * 7 + np.sin(x / 40) * 0.6) > 0.35).astype(float)
    if cooked:
        lean = np.array((0.55, 0.30, 0.16))
        fat = np.array((0.86, 0.66, 0.40))
    else:
        lean = np.array((0.86, 0.42, 0.42))
        fat = np.array((0.98, 0.90, 0.86))
    c = lean[None, None, :] * (1 - bands[..., None]) + fat[None, None, :] * bands[..., None]
    if cooked:
        marks = ((x + y * 0.3) % 48 < 6).astype(float)[..., None]
        c = c * (1 - marks * 0.6)
    Image.fromarray(np.clip(c * 255, 0, 255).astype(np.uint8)).save(path, quality=90)
    return path


def tex_menu(path, w=1024, h=512):
    """the menu board on the restaurant wall"""
    im = Image.new('RGB', (w, h), (24, 22, 20))
    d = ImageDraw.Draw(im)
    d.rectangle([8, 8, w - 9, h - 9], outline=(220, 170, 70), width=6)
    ft = _font(64)
    d.text((40, 24), '메 뉴  MENU', font=ft, fill=(255, 205, 90))
    items = [('삼겹살', '13,000'), ('목살', '14,000'), ('소갈비', '28,000'), ('김치찌개', '8,000'),
             ('된장찌개', '8,000'), ('냉면', '9,000'), ('소주', '5,000'), ('맥주', '5,000')]
    f = _font(46)
    for i, (a, b) in enumerate(items):
        cx = 50 + (i // 4) * 490
        cy = 120 + (i % 4) * 92
        d.text((cx, cy), a, font=f, fill=(245, 240, 230))
        tw = d.textlength(b, font=f)
        d.text((cx + 420 - tw, cy), b, font=f, fill=(255, 205, 90))
    im.save(path, quality=90)
    return path


def tex_tileends(path, w=512, h=64):
    """the eave edge: dark grey with a row of white-rimmed round tile ends (sumaksae)"""
    im = Image.new('RGB', (w, h), (48, 50, 56))
    d = ImageDraw.Draw(im)
    for cx in range(32, w, 64):
        d.ellipse([cx - 26, 6, cx + 26, 58], fill=(236, 234, 226))
        d.ellipse([cx - 17, 15, cx + 17, 49], fill=(70, 72, 80))
        d.ellipse([cx - 6, 26, cx + 6, 38], fill=(236, 234, 226))
    im.save(path, quality=90)
    return path


def tex_taegeuk_window(path, n=512):
    """a big warm-lit shop window with a red/blue taegeuk circle and a thin frame"""
    im = Image.new('RGB', (n, n), (255, 218, 160))
    d = ImageDraw.Draw(im)
    c, r = n // 2, n // 4
    d.pieslice([c - r, c - r, c + r, c + r], 180, 360, fill=(205, 40, 50))
    d.pieslice([c - r, c - r, c + r, c + r], 0, 180, fill=(30, 70, 160))
    d.ellipse([c - r, c - r // 2, c, c + r // 2], fill=(205, 40, 50))
    d.ellipse([c, c - r // 2, c + r, c + r // 2], fill=(30, 70, 160))
    d.rectangle([0, 0, n - 1, n - 1], outline=(60, 34, 16), width=20)
    d.line([(n // 2, 0), (n // 2, n)], fill=(60, 34, 16), width=10)
    im.save(path, quality=90)
    return path


def make_all(outdir):
    import os
    os.makedirs(outdir, exist_ok=True)
    p = lambda n: os.path.join(outdir, n)
    out = {'giwa': tex_giwa(p('giwa.jpg')), 'dancheong': tex_dancheong(p('dancheong.jpg')), 'changho': tex_changho(p('changho.jpg')),
           'tileends': tex_tileends(p('tileends.jpg')), 'taegeuk': tex_taegeuk_window(p('taegeuk.jpg')), 'menu': tex_menu(p('menu.jpg')),
           'meatR': tex_meat(p('meat_raw.jpg')), 'meatC': tex_meat(p('meat_cooked.jpg'), cooked=True)}
    for i, s in enumerate(SHOP_NAMES):
        out[f'ksign{i}'] = sign_wood(p(f'ksign{i}.jpg'), s)
        col, bg = NEON[i % len(NEON)]
        out[f'kneon{i}'] = sign_neon(p(f'kneon{i}.jpg'), s[:4], col, bg)
    out['ksignR'] = sign_wood(p('ksignR.jpg'), '한국식당', w=1024, h=300)
    return out


def tex_planks(path, w=512, h=512):
    """warm brown wall boards (vertical planks, varnished)"""
    r = np.random.default_rng(7)
    a = np.zeros((h, w, 3))
    for k in range(8):
        base = np.array((0.42, 0.24, 0.13)) * (0.8 + 0.35 * r.random())
        x0, x1 = k * 64, k * 64 + 64
        yy = np.arange(h)[:, None]
        xx = np.arange(x0, x1)[None, :]
        grain = 0.08 * np.sin(xx * 0.9 + np.sin(yy * 0.03 + k) * 6) + 0.05 * np.sin(yy * 0.2 + xx * 0.05)
        a[:, x0:x1] = base[None, None, :] * (1 + grain[..., None])
        a[:, x0:x0 + 3] *= 0.45
    Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)).save(path, quality=90)
    return path


def tex_floor(path, n=512):
    """dark grey stone floor tiles"""
    r = np.random.default_rng(9)
    a = np.zeros((n, n, 3))
    for i in range(4):
        for j in range(4):
            v = 0.16 + 0.05 * r.random()
            a[i * 128:(i + 1) * 128, j * 128:(j + 1) * 128] = (v, v * 0.98, v * 0.96)
    a += r.random((n, n, 1)) * 0.03
    a[::128, :] = 0.08
    a[:, ::128] = 0.08
    Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)).save(path, quality=90)
    return path


def tex_grate(path, n=512):
    """a round steel grill mesh (alpha png): rim + crossing wires"""
    im = Image.new('RGBA', (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = n / 2
    for k in range(-12, 13):
        x = c + k * 18
        h = math.sqrt(max(0, (n * 0.46) ** 2 - (x - c) ** 2))
        d.line([(x, c - h), (x, c + h)], fill=(190, 192, 196, 255), width=4)
        d.line([(c - h, x), (c + h, x)], fill=(170, 172, 176, 255), width=4)
    d.ellipse([c - n * 0.47, c - n * 0.47, c + n * 0.47, c + n * 0.47], outline=(210, 212, 216, 255), width=14)
    im.save(path)
    return path


def tex_belly(path, cooked=0, w=512, h=128):
    """one long strip of pork belly seen from above: lean / fat bands along the strip; cooked = browned + grill marks"""
    y = np.arange(h)[:, None].repeat(w, 1).astype(float)
    x = np.arange(w)[None, :].repeat(h, 0).astype(float)
    t = y / h
    band = ((np.sin(t * math.pi * 5 + np.sin(x / 70) * 0.8) > 0.2)).astype(float)
    if cooked:
        lean, fat = np.array((0.50, 0.27, 0.13)), np.array((0.88, 0.66, 0.36))
    else:
        lean, fat = np.array((0.82, 0.36, 0.38)), np.array((0.98, 0.88, 0.84))
    c = lean * (1 - band[..., None]) + fat * band[..., None]
    if cooked:
        c = c * (1 - ((x % 56) < 7)[..., None] * 0.55)
    edge = np.minimum(t, 1 - t)
    c = c * np.clip(edge * 10, 0.6, 1)[..., None]
    Image.fromarray(np.clip(c * 255, 0, 255).astype(np.uint8)).save(path, quality=90)
    return path


def tex_coal(path, n=256):
    """glowing charcoal seen from above: orange-hot cracks between dark lumps"""
    r = np.random.default_rng(5)
    pts = r.random((40, 2)) * n
    yy, xx = np.mgrid[0:n, 0:n]
    d1 = np.full((n, n), 1e9)
    d2 = np.full((n, n), 1e9)
    for p in pts:
        d = (xx - p[0]) ** 2 + (yy - p[1]) ** 2
        d2 = np.where(d < d1, d1, np.minimum(d2, d))
        d1 = np.minimum(d1, d)
    crack = np.clip(1 - (np.sqrt(d2) - np.sqrt(d1)) / 6, 0, 1)
    c = np.array((0.12, 0.08, 0.06)) * (1 - crack[..., None]) + np.array((1.0, 0.45, 0.08)) * crack[..., None]
    Image.fromarray(np.clip(c * 255, 0, 255).astype(np.uint8)).save(path, quality=90)
    return path


def make_resto(outdir):
    import os
    p = lambda n: os.path.join(outdir, n)
    return {'planks': tex_planks(p('planks.jpg')), 'floorT': tex_floor(p('floorT.jpg')), 'grateM': tex_grate(p('grate.png')),
            'bellyR': tex_belly(p('belly_r.jpg')), 'bellyC': tex_belly(p('belly_c.jpg'), 1), 'coalT': tex_coal(p('coal.jpg'))}
