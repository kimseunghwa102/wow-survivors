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


def backdrop(W=1024, H=1024, top=91.2, seed=11):
    """only sky (soft gradient + a few gentle clouds): smooth at any distance, nothing that can look smeared up close"""
    ys = top * (1 - (np.arange(H) + 0.5) / H)
    Y = np.repeat(ys[:, None], W, 1)
    img = sky_grad(Y, top)
    n = pfbm(H, W, (H / 10, W / 12), seed, 5)
    band = sstep(0.25, 0.5, Y / top) * (1 - sstep(0.85, 1.0, Y / top) * 0.5)
    d = sstep(0.6, 0.8, n) * band * 0.55
    blend(img, d, np.array((1.0, 1.0, 1.0)))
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
