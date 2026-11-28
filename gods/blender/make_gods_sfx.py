"""LAND OF THE GODS audio — all synthesised. python3 gods/blender/make_gods_sfx.py → gods/sounds/*"""
import os, subprocess, sys, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'blender'))
import make_sfx as S  # noqa
from make_sfx import SR, T, adsr, expdec, osc, sweep, noise, bp, lp, hp, sweep_filter, softclip, reverb, mix, at, note, bell  # noqa
import make_raid_sfx as RS  # noqa

OUT = os.path.join(HERE, '..', 'sounds')
os.makedirs(OUT, exist_ok=True)
S.OUT = OUT
rng = np.random.default_rng(1111)


def g_mine():
    """pick on gold-bearing rock: a sharp crack + a metallic ring + grit"""
    d = 0.7
    n = int(SR * d)
    crack = bp(noise(d, 'white'), 1200, 7000) * expdec(n, 60) * 1.2
    thud = at(osc(sweep(260, 90, 0.12), 0.12) * expdec(int(SR * 0.12), 8) * 0.8, 0, d)
    ring = sum(osc(f, d) * expdec(n, k) for f, k in ((2310, 14), (3420, 18), (4980, 22))) * 0.14
    grit = bp(noise(d, 'pink'), 600, 3000) * expdec(n, 12) * 0.25
    return reverb(mix(crack, thud, ring, grit), 0.8, 0.15)


def g_coin():
    d = 0.45
    n = int(SR * d)
    return reverb(mix(bell(2900, d, 1.4) * 0.5, at(bell(3870, d - 0.05, 1.2) * 0.4, 0.05, d)), 0.6, 0.2)


def g_offer():
    """coins pouring into the tower + a rising holy chord"""
    d = 2.8
    n = int(SR * d)
    pour = np.zeros(n)
    for _ in range(70):
        pour = mix(pour, at(bell(rng.uniform(2400, 4600), 0.22, 1.4) * rng.uniform(0.05, 0.14), rng.uniform(0, 1.6), d))
    chord = sum(osc(note(m), d, 'tri') for m in (62, 66, 69, 74)) * adsr(n, 0.5, 0.6, 0.6, 1.2) * 0.1
    sw = sweep_filter(noise(d, 'pink'), 300, 3000, q=3, kind='bp') * np.sin(np.pi * np.clip(T(d) / 1.8, 0, 1)) * 0.3
    return reverb(mix(pour, chord, sw), 2.4, 0.4)


def g_rise():
    """a new floor: stone grinding into place + a low horn"""
    d = 3.0
    n = int(SR * d)
    grind = sweep_filter(noise(d, 'brown'), 80, 600, q=2, kind='bp') * adsr(n, 0.2, 0.4, 0.7, 1.0) * 1.2
    boom = at(osc(sweep(70, 38, 1.2), 1.2) * expdec(int(SR * 1.2), 3) * 0.8, 0, d)
    horn = sum(osc(note(m) * (1 + 0.003 * np.sin(2 * np.pi * 4 * T(d))), d, 'saw') for m in (38, 45, 50))
    horn = lp(horn, 900) * adsr(n, 0.6, 0.5, 0.7, 1.2) * 0.18
    return reverb(mix(grind, boom, horn), 3.0, 0.4)


def g_tierup():
    """a whole tower transmutes: choir, bells, thunder"""
    d = 7.0
    n = int(SR * d)
    choir = sum(osc(note(m) * (1 + 0.004 * np.sin(2 * np.pi * 5 * T(d) + m)), d, 'saw') for m in (50, 57, 62, 66, 69, 74))
    choir = (bp(choir, 500, 900) * 0.6 + bp(choir, 1100, 1500) * 0.3 + bp(choir, 2400, 2900) * 0.1) * adsr(n, 1.2, 1.0, 0.7, 2.5) * 0.5
    bells = np.zeros(n)
    for k, m in enumerate((74, 78, 81, 86, 90, 93)):
        bells = mix(bells, at(bell(note(m), 3.0, 1.0) * 0.25, 0.4 + k * 0.18, d))
    thunder = lp(noise(d, 'brown'), 300) * expdec(n, 1.5) * 1.5
    return reverb(mix(choir, bells, thunder), 4.5, 0.45)


def g_heart():
    """the god notices you: a slow, huge heartbeat"""
    d = 1.3
    n = int(SR * d)
    x = np.zeros(n)
    for off, f, a in ((0, 55, 1.0), (0.26, 45, 0.75)):
        h = osc(sweep(f * 1.7, f, 0.3), 0.3) * expdec(int(SR * 0.3), 12) * a
        x = mix(x, at(h, off, d))
    return reverb(x, 1.2, 0.25)


def g_gaze():
    """the eyes turn red: a deep divine drone swelling"""
    d = 3.5
    n = int(SR * d)
    dr = sum(osc(note(m), d, 'saw') for m in (26, 27, 38)) * 0.5
    dr = sweep_filter(dr, 120, 900, q=2, kind='lp') * adsr(n, 1.2, 0.5, 0.8, 1.2)
    v = sum(osc(note(m), d, 'tri') for m in (50, 51, 57)) * adsr(n, 1.5, 0.5, 0.6, 1.2) * 0.12
    return reverb(mix(dr, v), 3.0, 0.45)


def g_grab():
    """the hand swoops down"""
    d = 1.6
    n = int(SR * d)
    w = sweep_filter(noise(d, 'pink'), 120, 2400, q=3, kind='bp') * np.sin(np.pi * np.clip(T(d) / 1.1, 0, 1)) ** 2 * 1.3
    slam = mix(at(osc(sweep(90, 30, 0.6), 0.6) * expdec(int(SR * 0.6), 6) * 1.4, 1.0, d), at(lp(noise(0.5, 'brown'), 400) * expdec(int(SR * 0.5), 8), 1.0, d))
    return reverb(mix(w, slam), 2.0, 0.35)


def g_devour():
    """the god eats you: a colossal growl + a crunch + a holy cluster"""
    d = 4.2
    g = RS.growl(3.2, 80, 26, 1.1) * 1.1
    crunch = np.zeros(int(SR * d))
    for k in range(6):
        c = bp(noise(0.12, 'white'), 600, 5000) * expdec(int(SR * 0.12), 30)
        crunch = mix(crunch, at(c, 1.0 + k * 0.09 + rng.uniform(0, 0.04), d))
    cl = sum(osc(note(m), d, 'saw') for m in (49, 50, 56, 57)) * 0.08
    cl = bp(cl, 300, 2000) * adsr(int(SR * d), 0.2, 0.5, 0.6, 1.8)
    return reverb(mix(at(g, 0, d), crunch, cl), 3.5, 0.45, 2200)


def g_full():
    """bag full: two low bells"""
    d = 1.2
    return reverb(mix(bell(note(57), d, 0.7) * 0.5, at(bell(note(52), d - 0.25, 0.7) * 0.5, 0.25, d)), 1.5, 0.3)


def music():
    """holy & ominous 120 s loop: drones in D, a distant choir, wind over the peaks, sparse bells"""
    d = 120.0
    n = int(SR * d)
    t = T(d)
    L = np.zeros(n)
    R = np.zeros(n)
    for (m, det, pan) in [(38, 0.002, -0.4), (38.05, -0.003, 0.4), (45, 0.0015, 0.0), (26, 0.0, 0.0)]:
        x = osc(note(m) * (1 + det), d, 'saw') * (0.5 if m != 26 else 0.7)
        x = lp(x, 420, 2) * (0.7 + 0.3 * np.sin(2 * np.pi * t / 19 + m))
        L += x * (1 - pan) * 0.5
        R += x * (1 + pan) * 0.5
    for k, chord in enumerate([(62, 66, 69), (61, 64, 69), (62, 67, 71), (59, 62, 66), (62, 66, 69, 73), (57, 62, 64)]):
        st = 3 + k * 19
        dd = 14
        c = sum(osc(note(m) * (1 + 0.004 * np.sin(2 * np.pi * 5 * T(dd) + m)), dd, 'saw') for m in chord)
        c = bp(c, 500, 900) * 0.6 + bp(c, 1100, 1500) * 0.3 + bp(c, 2500, 2900) * 0.1
        c = c * np.sin(np.pi * np.clip(T(dd) / dd, 0, 1)) ** 2 * 0.16
        L += at(c, st, d) * (0.8 if k % 2 else 1.0)
        R += at(c, st, d) * (1.0 if k % 2 else 0.8)
    for st in np.arange(5, d, 15):
        b = bell(note(74 + int(rng.integers(0, 3)) * 5), 5.0, 0.7) * 0.12
        L += at(b, st, d) * 0.7
        R += at(b, st + 0.02, d)
    wind = sweep_filter(noise(d, 'pink'), 250, 1400, q=2, kind='bp') * (0.5 + 0.5 * np.sin(2 * np.pi * t / 11)) * 0.22
    L += wind
    R += np.roll(wind, int(SR * 0.9))
    L, R = reverb(L, 4.0, 0.45, 2500)[:n], reverb(R, 4.0, 0.45, 2500)[:n]
    fl = int(SR * 3)
    for ch in (L, R):
        ch[:fl] = ch[:fl] * np.linspace(0, 1, fl) + ch[-fl:] * np.linspace(1, 0, fl)
    L, R = L[:n - fl], R[:n - fl]
    pk = max(np.abs(L).max(), np.abs(R).max())
    L, R = np.tanh(L / pk * 1.3) * 0.8, np.tanh(R / pk * 1.3) * 0.8
    path = os.path.join(OUT, 'g_music.wav')
    with wave.open(path, 'w') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.stack([L, R], 1) * 32767).astype(np.int16).tobytes())
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', path, '-b:a', '112k', os.path.join(OUT, 'g_music.mp3')], check=True)
    os.remove(path)
    print('g_music.mp3', round(len(L) / SR, 1), 's')


if __name__ == '__main__':
    for name, fn in [('g_mine', g_mine), ('g_coin', g_coin), ('g_offer', g_offer), ('g_rise', g_rise), ('g_tierup', g_tierup), ('g_heart', g_heart),
                     ('g_gaze', g_gaze), ('g_grab', g_grab), ('g_devour', g_devour), ('g_full', g_full)]:
        S.save(name, fn(), -1.0)
    music()
