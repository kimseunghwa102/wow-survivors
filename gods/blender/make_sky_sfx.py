"""WOW SKY ACES audio — all synthesised. python3 gods/blender/make_sky_sfx.py → gods/sounds/*"""
import os, subprocess, sys, wave
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'blender'))
import make_sfx as S  # noqa
from make_sfx import SR, T, expdec, osc, sweep, noise, bp, lp, hp, softclip, reverb, mix, at, note, bell  # noqa
OUT = os.path.join(HERE, '..', 'sounds')
os.makedirs(OUT, exist_ok=True)
S.OUT = OUT
rng = np.random.default_rng(7)


def s_gun():
    d = 0.12
    n = int(SR * d)
    crack = bp(noise(d), 900, 5000) * expdec(n, 45)
    thump = osc(sweep(180, 60, d), d) * expdec(n, 30) * 0.8
    return softclip(mix(crack, thump), 2.0)


def s_missile():
    d = 1.2
    n = int(SR * d)
    hiss = bp(noise(d), 1500, 6000) * np.minimum(1, T(d) * 12) * expdec(n, 2.2)
    whoosh = osc(sweep(300, 1400, d), d, 'saw') * 0.08 * expdec(n, 2.5)
    return reverb(mix(hiss, whoosh), 0.8, 0.2)


def s_boom():
    d = 1.6
    n = int(SR * d)
    body = lp(noise(d, 'brown'), 400) * expdec(n, 3.0) * 2.0
    crack = bp(noise(d), 800, 4000) * expdec(n, 14) * 0.8
    sub = osc(sweep(90, 30, d), d) * expdec(n, 4) * 0.8
    return reverb(softclip(mix(body, crack, sub), 1.6), 1.2, 0.25)


def s_hit():
    d = 0.25
    n = int(SR * d)
    clank = sum(osc(f, d) * expdec(n, 20) for f in (820, 1340, 2210)) * 0.3
    return mix(clank, bp(noise(d), 1000, 5000) * expdec(n, 40))


def s_lock():
    d = 0.1
    return osc(1320, d, 'sq') * 0.25 * np.minimum(1, (d - T(d)) * 60)


def s_locked():
    d = 0.5
    x = np.zeros(int(SR * d))
    for k in range(4):
        x += at(osc(1760, 0.08, 'sq') * 0.3, k * 0.11, d)
    return x


def s_coin():
    d = 0.4
    n = int(SR * d)
    return mix(at(bell(note(88), 0.3) * 0.5, 0, d), at(bell(note(95), 0.3) * 0.5, 0.07, d))


def s_level():
    d = 1.4
    x = np.zeros(int(SR * d))
    for k, m in enumerate((72, 76, 79, 84)):
        x += at(osc(note(m), 0.5, 'saw') * expdec(int(SR * 0.5), 5) * 0.25, k * 0.11, d)
    return reverb(lp(x, 4000), 1.2, 0.3)


def s_wave():
    d = 1.6
    n = int(SR * d)
    horn = sum(osc(note(m), d, 'saw') for m in (55, 62, 67)) * 0.15
    env = np.minimum(1, T(d) * 6) * np.minimum(1, (d - T(d)) * 3)
    return reverb(lp(horn, 1800) * env, 1.4, 0.3)


def s_alarm():
    d = 0.6
    t = T(d)
    return osc(sweep(700, 1100, d, 'lin'), d, 'sq') * 0.15 * (np.sin(2 * np.pi * 8 * t) > 0)


def s_down():
    d = 2.2
    n = int(SR * d)
    fall = osc(sweep(900, 120, d), d, 'saw') * expdec(n, 1.2) * 0.2
    return mix(fall, at(s_boom(), 0.9, d))


def music():
    """bright arcade-flight loop, 32 bars at 132 bpm"""
    bpm = 132
    beat = 60 / bpm
    bars = 16
    d = bars * 4 * beat
    n = int(SR * d)
    L = np.zeros(n)
    prog = [(57, 60, 64), (53, 57, 60), (55, 59, 62), (52, 55, 59)]
    for b in range(bars):
        ch = prog[b % 4]
        t0 = b * 4 * beat
        for k in range(8):
            m = ch[k % 3] + (12 if k % 4 == 3 else 0)
            L += at(osc(note(m), beat * 0.45, 'sq') * expdec(int(SR * beat * 0.45), 10) * 0.08, t0 + k * beat / 2, d)
        bass = osc(note(ch[0] - 24), beat * 4, 'saw') * 0.12
        L += at(lp(bass, 400) * np.minimum(1, (beat * 4 - T(beat * 4)) * 4), t0, d)
        for k in range(4):
            kick = osc(sweep(120, 45, 0.18), 0.18) * expdec(int(SR * 0.18), 18) * 0.5
            L += at(kick, t0 + k * beat, d)
            hat = hp(noise(0.05), 7000) * expdec(int(SR * 0.05), 60) * 0.12
            L += at(hat, t0 + k * beat + beat / 2, d)
    L = reverb(L, 1.0, 0.15)[:n]
    L = np.tanh(L / np.abs(L).max() * 1.2) * 0.8
    path = os.path.join(OUT, 's_music.wav')
    with wave.open(path, 'w') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((L * 32767).astype(np.int16).tobytes())
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', path, '-b:a', '96k', os.path.join(OUT, 's_music.mp3')], check=True)
    os.remove(path)


# ───────────────────────── WOW BUILDING BREAKER ─────────────────────────
def s_slash():
    d = 0.32
    n = int(SR * d)
    swish = bp(noise(d), 1800, 9000) * np.sin(np.pi * np.clip(T(d) / d, 0, 1)) ** 1.5 * 0.9
    ring = osc(sweep(2400, 1400, d), d) * expdec(n, 12) * 0.12
    return mix(swish, ring)


def s_crack():
    d = 0.22
    n = int(SR * d)
    hit = bp(noise(d), 600, 4000) * expdec(n, 30) * 1.2
    knock = osc(sweep(220, 90, d), d) * expdec(n, 22) * 0.9
    return softclip(mix(hit, knock), 1.8)


def s_break():
    d = 1.4
    n = int(SR * d)
    body = lp(noise(d, 'brown'), 900) * expdec(n, 3.2) * 1.6
    rubble = np.zeros(n)
    for k in range(26):
        t0 = rng.random() * 0.9
        c = bp(noise(0.06), 800 + rng.random() * 3000, 6000) * expdec(int(SR * 0.06), 40) * (0.3 + rng.random() * 0.5)
        rubble += at(c, t0, d)[:n]
    glass = bp(noise(d), 4000, 11000) * expdec(n, 5) * 0.25
    return reverb(softclip(mix(body, rubble, glass), 1.4), 1.0, 0.2)


def s_guard():
    d = 0.9
    n = int(SR * d)
    clang = mix(osc(620 * np.ones(n), d) * 0.5, osc(1240 * np.ones(n), d) * 0.3, osc(1870 * np.ones(n), d) * 0.2) * expdec(n, 6)
    thud = osc(sweep(140, 60, d), d) * expdec(n, 14) * 0.8
    return reverb(mix(clang, thud), 0.8, 0.25)


def s_land():
    d = 2.2
    n = int(SR * d)
    sub = osc(sweep(70, 26, d), d) * expdec(n, 2.2) * 1.2
    body = lp(noise(d, 'brown'), 300) * expdec(n, 2.0) * 2.0
    return reverb(softclip(mix(sub, body), 1.8), 1.4, 0.25)


def s_heart():
    d = 0.8
    seq = [(76, 0.0), (72, 0.14), (67, 0.28)]
    out = np.zeros(int(SR * d))
    for m, t0 in seq:
        out += at(osc(note(m), 0.3, 'sq') * expdec(int(SR * 0.3), 9) * 0.3, t0, d)[:len(out)]
    return out


def s_clear():
    d = 1.6
    out = np.zeros(int(SR * d))
    for i, m in enumerate((69, 72, 76, 81, 84)):
        out += at(bell(note(m), 0.9) * 0.35, i * 0.09, d)[:len(out)]
    return reverb(out, 1.2, 0.3)


def music_breaker():
    """an upbeat festival loop: pentatonic koto-like plucks, taiko, shaker, 16 bars at 140 bpm"""
    bpm = 140
    beat = 60 / bpm
    bars = 16
    d = bars * 4 * beat
    n = int(SR * d)
    out = np.zeros(n)
    scale = [62, 64, 67, 69, 71, 74, 76, 79]        # D major pentatonic-ish
    r = np.random.default_rng(3)
    melody = [scale[int(i)] for i in r.integers(0, len(scale), 64)]
    for b in range(bars):
        t0 = b * 4 * beat
        for k in range(8):
            m = melody[(b % 8) * 8 + k]
            a1 = osc(note(m), beat * 0.6, 'tri')
            a2 = osc(note(m + 12), beat * 0.6)
            nn = min(len(a1), len(a2))
            pl = a1[:nn] * expdec(nn, 7) * 0.16 + a2[:nn] * expdec(nn, 12) * 0.05
            out += at(pl, t0 + k * beat / 2, d)[:n]
        root = [50, 47, 43, 45][b % 4]
        bs = lp(osc(note(root), beat * 4, 'saw'), 300)
        env = np.minimum(1, (beat * 4 - T(beat * 4)) * 3)
        nn = min(len(bs), len(env))
        bass = bs[:nn] * 0.12 * env[:nn]
        out += at(bass, t0, d)[:n]
        for k in range(4):
            tk = osc(sweep(110, 55, 0.3), 0.3)
            taiko = tk * expdec(len(tk), 9) * (0.6 if k % 2 == 0 else 0.35)
            out += at(taiko, t0 + k * beat, d)[:n]
            sh = hp(noise(0.06), 6000)
            sh = sh * expdec(len(sh), 50) * 0.1
            out += at(sh, t0 + k * beat + beat / 2, d)[:n]
    out = reverb(out, 1.0, 0.15)[:n]
    out = np.tanh(out / np.abs(out).max() * 1.2) * 0.8
    path = os.path.join(OUT, 's_music.wav')
    with wave.open(path, 'w') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((out * 32767).astype(np.int16).tobytes())
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', path, '-b:a', '96k', os.path.join(OUT, 's_music.mp3')], check=True)
    os.remove(path)


if __name__ == '__main__':
    for name, fn in [('s_slash', s_slash), ('s_crack', s_crack), ('s_break', s_break), ('s_guard', s_guard), ('s_land', s_land),
                     ('s_heart', s_heart), ('s_clear', s_clear), ('s_coin', s_coin), ('s_level', s_level), ('s_wave', s_wave), ('s_alarm', s_alarm), ('s_down', s_down)]:
        S.save(name, fn())
    music_breaker()
