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


if __name__ == '__main__':
    for name, fn in [('s_gun', s_gun), ('s_missile', s_missile), ('s_boom', s_boom), ('s_hit', s_hit), ('s_lock', s_lock), ('s_locked', s_locked),
                     ('s_coin', s_coin), ('s_level', s_level), ('s_wave', s_wave), ('s_alarm', s_alarm), ('s_down', s_down)]:
        S.save(name, fn(), -1.0)
    music()
    print('ok')
