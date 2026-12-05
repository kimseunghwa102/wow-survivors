"""The painted far world for WOW Building Breaker's walls and ceiling — pure numpy, wraps around horizontally.
backdrop(W, H, top) -> float RGB array (H, W, 3): row 0 is the wall top (y = top m), the last row is the ground.
sky(W, H) -> the ceiling (clouds on blue, matching the wall top)."""
import math
import numpy as np
from scipy.ndimage import gaussian_filter

SKY_TOP = np.array((0.30, 0.55, 0.90))
SKY_MID = np.array((0.55, 0.74, 0.95))
SKY_LOW = np.array((0.96, 0.90, 0.86))


def pnoise(h, w, sigma, seed):
    """smooth noise that wraps in x (and y), 0..1"""
    r = np.random.default_rng(seed).standard_normal((h, w))
    g = gaussian_filter(r, (sigma[0], sigma[1]), mode='wrap')
    g = (g - g.min()) / (np.ptp(g) + 1e-9)
    return g


def pfbm(h, w, sigma, seed, octaves=5):
    out, amp, tot = np.zeros((h, w)), 0.5, 0.0
    for k in range(octaves):
        s = (max(0.6, sigma[0] / 2 ** k), max(0.6, sigma[1] / 2 ** k))
        out += amp * pnoise(h, w, s, seed + 17 * k)
        tot += amp
        amp *= 0.5
    return out / tot


def ridge1d(w, seed, scales):
    """a wrapping 1-D height profile: sum of random-phase harmonics"""
    r = np.random.default_rng(seed)
    u = np.arange(w) / w
    out = np.zeros(w)
    for (k, a) in scales:
        out += a * np.sin(2 * np.pi * (k * u + r.random()))
        out += 0.5 * a * np.abs(np.sin(2 * np.pi * (k * 2.3 * u + r.random())))
    return out


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def blend(img, mask, col):
    m = mask[..., None]
    img[:] = img * (1 - m) + col * m


def sky_grad(Y, top):
    t = np.clip(Y / top, 0, 1)[..., None]
    lo = np.clip(t / 0.28, 0, 1)
    c = SKY_LOW * (1 - lo) + SKY_MID * lo
    hi = np.clip((t - 0.28) / 0.72, 0, 1) ** 0.9
    return c * (1 - hi) + SKY_TOP * hi


def clouds(H, W, Y, top, seed):
    """soft painterly cumulus with a lit top and a cool shaded base"""
    n = pfbm(H, W, (H / 14, W / 22), seed, 6)
    n2 = pfbm(H, W, (H / 40, W / 60), seed + 5, 4)
    band = sstep(0.30, 0.48, Y / top) * (1 - sstep(0.80, 1.0, Y / top) * 0.6)
    d = sstep(0.56, 0.72, n * 0.8 + n2 * 0.2) * band
    lit = np.clip((n - np.roll(n, 6, 0)) * 14 + 0.6, 0.3, 1.0)       # brighter where the cloud rises above
    col = np.array((1.0, 0.99, 0.97))[None, None, :] * lit[..., None] + np.array((0.70, 0.76, 0.88))[None, None, :] * (1 - lit[..., None])
    return d, col


def backdrop(W=2048, H=1024, top=91.2, seed=11):
    ys = top * (1 - (np.arange(H) + 0.5) / H)
    Y = np.repeat(ys[:, None], W, 1)
    u = np.arange(W) / W
    img = sky_grad(Y, top)
    d, col = clouds(H, W, Y, top, seed)
    blend(img, d * 0.9, col)
    tex = pfbm(H, W, (H / 60, W / 120), seed + 2)
    fine = pfbm(H, W, (2.0, 3.0), seed + 3, 3)

    def haze(c, amount):
        hz = sky_grad(np.full_like(Y, 6.0), top)
        return c * (1 - amount) + hz * amount

    # ── Mt Fuji (twice around the box): concave slopes, a flat crater rim, a snow cap with drip streaks
    fuji = np.zeros(W)
    peak = np.zeros(W)
    for cx, h, w in ((0.22, 60.0, 0.30), (0.71, 50.0, 0.24)):
        dd = np.abs(((u - cx + 0.5) % 1.0) - 0.5) / w
        prof = h * np.clip(1 - dd, 0, 1) ** 1.9 * (1 - 0.05 * sstep(0, 0.06, -dd + 0.06))
        prof = np.minimum(prof, h * 0.965)
        peak = np.where(prof > fuji, h, peak)
        fuji = np.maximum(fuji, prof)
    fuji += np.where(fuji > 0, ridge1d(W, seed + 4, [(23, 0.25), (61, 0.12)]), 0)
    inF = Y <= fuji[None, :]
    slope = np.gradient(gaussian_filter(fuji, 6, mode='wrap'))
    shade = (0.95 - 0.16 * np.tanh(slope * W / 60))[None, :]
    rock = np.array((0.30, 0.36, 0.52))[None, None, :] * shade[..., None] * (0.9 + 0.15 * tex[..., None])
    streak = pnoise(H, W, (H / 10, 1.2), seed + 6)
    snowline = peak[None, :] * (0.66 + 0.12 * streak) + 1.2 * (fine - 0.5)
    snow = np.array((0.97, 0.98, 1.0))[None, None, :] * np.clip(shade * 1.05, 0.72, 1.06)[..., None]
    fc = np.where((Y > snowline)[..., None], snow, rock)
    fc = haze(fc, 0.42)
    img[inF] = fc[inF]

    # ── layered ranges: far blue ridges -> near green hills, each less hazy
    layers = [
        (26, [(3, 3.0), (7, 2.2), (17, 0.9), (41, 0.35)], (0.42, 0.52, 0.66), 0.55, seed + 10),
        (20, [(4, 2.4), (9, 1.6), (23, 0.7), (57, 0.3)], (0.36, 0.48, 0.52), 0.40, seed + 11),
        (15.5, [(5, 1.8), (11, 1.2), (29, 0.5), (71, 0.25)], (0.27, 0.40, 0.33), 0.24, seed + 12),
    ]
    for base, sc, col, hz, s in layers:
        prof = base + ridge1d(W, s, sc)
        inL = Y <= prof[None, :]
        depth = np.clip((prof[None, :] - Y) / 6.0, 0, 1)
        trees = pfbm(H, W, (1.2, 1.6), s + 1, 3)
        c = np.array(col)[None, None, :] * (0.82 + 0.3 * trees[..., None]) * (1 - 0.18 * depth[..., None])
        # mist pooling in the valleys at the foot of each range
        mist = sstep(base - 3.5, base - 6.5, Y) * 0.0 + (1 - sstep(base - 6, base - 2, Y)) * 0.5
        c = haze(c, np.clip(hz + mist[..., None] * 0.6, 0, 0.92))
        img[inL] = c[inL]

    # ── the near hills: forest with clumps of sakura, a pagoda and a castle on the skyline
    near = 12.5 + ridge1d(W, seed + 20, [(3, 1.0), (8, 0.7), (19, 0.35), (47, 0.15)])
    inN = Y <= near[None, :]
    canopy = pfbm(H, W, (1.0, 1.4), seed + 21, 3)
    pink = sstep(0.55, 0.62, pfbm(H, W, (5, 8), seed + 22, 4))
    green = np.array((0.22, 0.36, 0.22))[None, None, :] * (0.7 + 0.5 * canopy[..., None])
    sak = np.array((0.98, 0.76, 0.84))[None, None, :] * (0.78 + 0.3 * canopy[..., None])
    nc = green * (1 - pink[..., None]) + sak * pink[..., None]
    nc = haze(nc, 0.16)
    img[inN] = nc[inN]

    def pagoda(cx, base_y, s):
        x = (np.arange(W) - cx * W + W / 2) % W - W / 2       # px from the centre
        px_m = W / 96.0                                       # pixels per metre on the wall
        col = np.array((0.30, 0.22, 0.24))
        roofc = np.array((0.20, 0.20, 0.26))
        yb = base_y
        for k in range(5):
            bw = (2.4 - 0.32 * k) * s
            fh = 1.6 * s
            body = (np.abs(x)[None, :] < bw * 0.42 * px_m) & (Y >= yb) & (Y < yb + fh)
            img[body] = haze(col[None, None, :], 0.25)[0, 0]
            rw = bw * 0.95
            ry = yb + fh
            roof = (np.abs(x)[None, :] < rw * px_m) & (Y >= ry - 0.25 * s) & (Y < ry + 0.25 * s - np.abs(x)[None, :] / px_m * 0.15)
            img[roof] = haze(roofc[None, None, :], 0.25)[0, 0]
            yb = ry + 0.2 * s
        spire = (np.abs(x)[None, :] < 0.12 * s * px_m) & (Y >= yb) & (Y < yb + 2.6 * s)
        img[spire] = haze(np.array((0.55, 0.45, 0.25))[None, None, :], 0.2)[0, 0]

    for cx, s in ((0.40, 1.1), (0.88, 0.9)):
        i = int(cx * W)
        pagoda(cx, near[i] - 0.6, s)

    # a soft ground mist at the very foot of the wall, so the painted world sits behind the real street
    m = (1 - sstep(0.0, 2.4, Y))[..., None] * 0.35
    img = img * (1 - m) + np.array((0.92, 0.90, 0.88))[None, None, :] * m
    return np.clip(img, 0, 1)


def sky(W=640, H=896, seed=61):
    """the ceiling: the wall's sky colour at the top + soft clouds, so the box feels open"""
    n = pfbm(H, W, (H / 10, W / 8), seed, 6)
    d = sstep(0.55, 0.75, n)
    img = np.zeros((H, W, 3)) + SKY_TOP
    lit = np.clip((n - np.roll(n, 5, 0)) * 12 + 0.7, 0.4, 1.0)
    col = np.array((1.0, 0.99, 0.97))[None, None, :] * lit[..., None] + np.array((0.72, 0.78, 0.9))[None, None, :] * (1 - lit[..., None])
    blend(img, d * 0.75, col)
    return np.clip(img, 0, 1)


if __name__ == '__main__':
    from PIL import Image
    a = backdrop()
    Image.fromarray((a * 255).astype(np.uint8)).save('/tmp/backdrop_new.png')
    Image.fromarray((sky() * 255).astype(np.uint8)).save('/tmp/sky_new.png')
