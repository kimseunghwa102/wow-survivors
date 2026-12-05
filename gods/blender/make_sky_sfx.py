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


# ───────────────────────── WOW BUILDING BREAKER — Japanese sound set ─────────────────────────
MIYAKO = [62, 63, 67, 69, 70, 74, 75, 79, 81, 82, 86]      # D Eb G A Bb (the koto's in-scale)
YO = [62, 64, 67, 69, 71, 74, 76, 79, 81, 83, 86]          # D E G A B (festival yo-scale)
_KS = {}


def ks(f, d, decay=0.996, bright=0.5, seed=0):
    """Karplus-Strong plucked string (koto / shamisen)"""
    key = (round(f, 2), round(d, 3), decay, bright, seed)
    if key in _KS:
        return _KS[key].copy()
    n = int(SR * d)
    p = max(2, int(SR / f))
    r = np.random.default_rng(seed)
    buf = r.uniform(-1, 1, p)
    buf = lp(buf, 1500 + 6000 * bright) if p > 32 else buf
    out = np.zeros(n)
    i = 0
    prev = 0.0
    for k in range(n):
        v = buf[i]
        out[k] = v
        nv = decay * (bright * v + (1 - bright) * 0.5 * (v + prev))
        prev = v
        buf[i] = nv
        i += 1
        if i >= p:
            i = 0
    out *= np.minimum(1, (d - T(d)) * 8)
    _KS[key] = out
    return out.copy()


def koto(m, d=1.4, vel=1.0, seed=0):
    x = ks(note(m), d, 0.9965, 0.55, seed) * 0.6 + ks(note(m) * 1.003, d, 0.996, 0.4, seed + 1) * 0.25
    return x * vel


def shamisen(m, d=0.5, vel=1.0, seed=0):
    """bright, buzzy, short: a plectrum snap + string with the sawari buzz"""
    x = ks(note(m), d, 0.992, 0.85, seed)
    buzz = np.tanh(x * 3) * 0.35
    snap = bp(noise(0.02), 2000, 8000) * expdec(int(SR * 0.02), 200) * 0.6
    return mix(x * 0.6 + buzz, snap) * vel


def taiko(d=0.8, f0=95, f1=48, vel=1.0, k=5.0):
    n = int(SR * d)
    body = osc(sweep(f0, f1, d), d) * expdec(n, k) * 1.0
    skin = lp(noise(d), 600) * expdec(n, 22) * 0.5
    slap = bp(noise(0.03), 300, 2500) * expdec(int(SR * 0.03), 90) * 0.5
    return softclip(mix(body, skin, slap), 1.4) * vel


def kara(vel=0.5):
    """the taiko's wooden rim click (ka)"""
    d = 0.08
    n = int(SR * d)
    return (sum(osc(f, d) * expdec(n, 70) for f in (1650, 2780)) * 0.4 + bp(noise(d), 1500, 6000) * expdec(n, 120) * 0.5) * vel


def hyoshigi(vel=1.0):
    """two hardwood clappers: the sharp KAN that opens a kabuki act"""
    d = 0.5
    n = int(SR * d)
    tone = sum(a * osc(f, d) * expdec(n, k) for f, a, k in ((1890, 1.0, 26), (3070, 0.6, 34), (4410, 0.3, 45), (950, 0.25, 30)))
    click = bp(noise(0.01), 2000, 9000) * expdec(int(SR * 0.01), 300)
    return reverb(mix(tone * 0.5, click), 0.9, 0.22) * vel


def kane(f=880, d=0.6, vel=1.0):
    """chanchiki: the small festival hand gong"""
    n = int(SR * d)
    x = sum(a * osc(f * r, d) * expdec(n, k) for r, a, k in ((1, 1, 9), (1.47, 0.6, 12), (2.09, 0.5, 15), (2.56, 0.3, 18), (3.9, 0.25, 24)))
    return mix(x * 0.3, bp(noise(0.015), 3000, 10000) * expdec(int(SR * 0.015), 200) * 0.4) * vel


def bonsho(f=98, d=5.0):
    """the great temple bell: a deep hum with slowly beating partials"""
    n = int(SR * d)
    t = T(d)
    x = np.zeros(n)
    for r, a, k in ((0.5, 0.5, 0.5), (1.0, 1.0, 0.8), (1.0035, 0.8, 0.8), (2.0, 0.45, 1.3), (2.76, 0.3, 1.8), (3.48, 0.2, 2.4), (5.2, 0.12, 3.5)):
        x += a * np.sin(2 * np.pi * f * r * t) * np.exp(-k * t)
    strike = lp(noise(0.08, 'brown'), 400) * expdec(int(SR * 0.08), 40) * 0.6
    return reverb(mix(x * 0.5, strike), 2.0, 0.25)


def fue(m, d, vib=5.5, vel=1.0, glide_from=None):
    """shinobue bamboo flute: breathy sine with vibrato and a slide into the note"""
    n = int(SR * d)
    t = T(d)
    f = np.full(n, note(m))
    if glide_from is not None:
        g = np.clip(t / 0.08, 0, 1)
        f = note(glide_from) * (1 - g) + note(m) * g
    f = f * (1 + 0.012 * np.sin(2 * np.pi * vib * t) * np.clip((t - 0.15) / 0.2, 0, 1))
    tone = osc(f, d) + 0.18 * osc(f * 2, d) + 0.06 * osc(f * 3, d)
    breath = bp(noise(d), note(m) * 1.5, min(12000, note(m) * 6)) * 0.12
    env = np.minimum(1, t / 0.04) * np.minimum(1, (d - t) / 0.06)
    return (tone * 0.5 + breath) * env * vel


def s_slash():
    """katana: a fast whoosh and the steel ring - shakin!"""
    d = 0.5
    n = int(SR * d)
    sw = sweep_noise = bp(noise(d), 2500, 11000) * np.sin(np.pi * np.clip(T(d) / 0.22, 0, 1)) ** 2 * (T(d) < 0.22) * 0.9
    ring = sum(a * osc(f, d) * expdec(n, k) for f, a, k in ((3150, 0.5, 9), (4720, 0.35, 12), (6810, 0.22, 16), (8990, 0.12, 20)))
    ring = at(ring * 0.35, 0.05, d)
    return reverb(mix(sw, ring), 0.6, 0.15)


def s_crack():
    """a floor takes a hit: a wooden KON + a little taiko thud"""
    d = 0.35
    n = int(SR * d)
    wood = sum(a * osc(f, d) * expdec(n, k) for f, a, k in ((720, 1.0, 30), (1460, 0.5, 40), (2380, 0.3, 55)))
    return softclip(mix(wood * 0.6, taiko(0.3, 150, 80, 0.6, 14), bp(noise(d), 800, 5000) * expdec(n, 50) * 0.5), 1.4)


def s_break():
    """a floor breaks: the big DON of an o-daiko, rubble, and a shamisen flourish"""
    d = 1.6
    n = int(SR * d)
    don = taiko(1.4, 90, 42, 1.3, 3.2)
    rubble = np.zeros(n)
    for k in range(22):
        t0 = 0.05 + rng.random() * 0.8
        c = bp(noise(0.05), 600 + rng.random() * 3000, 7000) * expdec(int(SR * 0.05), 45) * (0.2 + rng.random() * 0.35)
        rubble += at(c, t0, d)[:n]
    sh = np.zeros(n)
    for i, m in enumerate((74, 79, 81)):
        sh += at(shamisen(m, 0.4, 0.5, i), 0.06 + i * 0.07, d)[:n]
    return reverb(softclip(mix(don, rubble, sh), 1.3), 1.0, 0.18)


def s_guard():
    """the push-back: a struck temple gong + a taiko hit"""
    d = 1.6
    gong = kane(330, d, 1.0) * 1.4
    return reverb(mix(gong, taiko(0.6, 120, 60, 0.9, 7)), 1.2, 0.25)


def s_land():
    """the building lands on you: a deep o-daiko and a falling rumble"""
    d = 2.4
    n = int(SR * d)
    body = lp(noise(d, 'brown'), 280) * expdec(n, 2.2) * 1.8
    return reverb(softclip(mix(taiko(2.0, 70, 30, 1.6, 2.0), body), 1.6), 1.4, 0.25)


def s_heart():
    """a heart lost: three falling koto notes in the in-scale"""
    d = 1.5
    out = np.zeros(int(SR * d))
    for i, m in enumerate((75, 70, 67)):
        out += at(koto(m, 1.0, 0.8, i), i * 0.16, d)[:len(out)]
    return reverb(out, 1.2, 0.25)


def s_clear():
    """a building demolished: the temple bell + a rising koto sweep"""
    d = 3.0
    out = bonsho(196, d) * 0.7
    out = np.pad(out, (0, max(0, int(SR * d) - len(out))))[:int(SR * d)]
    for i, m in enumerate(MIYAKO[:8]):
        out += at(koto(m + 12, 1.0, 0.45, i), 0.05 + i * 0.06, d)[:len(out)]
    return out


def s_coin():
    """gold: the suzu bells of a shrine"""
    d = 0.7
    out = np.zeros(int(SR * d))
    for k in range(7):
        f = 2600 + rng.random() * 2400
        b = sum(a * osc(f * r, 0.4) * expdec(int(SR * 0.4), kk) for r, a, kk in ((1, 1, 14), (2.4, 0.4, 20), (3.9, 0.2, 28)))
        out += at(b * 0.18, rng.random() * 0.18, d)[:len(out)]
    return reverb(out, 0.6, 0.2)


def s_level():
    """a new sword: a full koto glissando and a fue call"""
    d = 2.2
    out = np.zeros(int(SR * d))
    for i, m in enumerate(MIYAKO):
        out += at(koto(m, 1.2, 0.55, i), i * 0.045, d)[:len(out)]
    out += at(fue(86, 0.9, vel=0.35, glide_from=81), 0.55, d)[:len(out)]
    return reverb(out, 1.4, 0.25)


def s_wave():
    """a new stage: KAN ... KAN-KAN of the hyoshigi and a taiko roll"""
    d = 1.6
    out = np.zeros(int(SR * d))
    for t0 in (0.0, 0.45, 0.62):
        out += at(hyoshigi(0.9), t0, d)[:len(out)]
    for k in range(6):
        out += at(taiko(0.4, 110, 60, 0.35 + k * 0.08, 8), 0.8 + k * 0.08, d)[:len(out)]
    return out


def s_alarm():
    """danger: a quick mokugyo wood-block tick"""
    d = 0.25
    n = int(SR * d)
    return sum(a * osc(f, d) * expdec(n, k) for f, a, k in ((560, 1.0, 26), (1290, 0.4, 40))) * 0.6


def s_down():
    """game over: a long fue sigh falling and the temple bell"""
    d = 3.2
    out = bonsho(110, d) * 0.6
    out = np.pad(out, (0, max(0, int(SR * d) - len(out))))[:int(SR * d)]
    out += at(fue(74, 0.6, vel=0.35), 0.0, d)[:len(out)]
    out += at(fue(70, 0.6, vel=0.32, glide_from=74), 0.55, d)[:len(out)]
    out += at(fue(67, 1.2, vel=0.3, glide_from=70), 1.1, d)[:len(out)]
    return out


def music_breaker():
    """a matsuri (summer festival) loop: shamisen riff, shinobue melody, taiko, chanchiki — 16 bars at 132 bpm"""
    bpm = 132
    beat = 60 / bpm
    bars = 16
    d = bars * 4 * beat
    n = int(SR * d)
    out = np.zeros(n)
    r = np.random.default_rng(5)
    # the shamisen ostinato (8ths), two-bar phrase over the yo-scale
    riff = [62, 69, 74, 69, 71, 69, 67, 64, 62, 69, 74, 76, 74, 71, 69, 67]
    for b in range(bars):
        t0 = b * 4 * beat
        for k in range(8):
            m = riff[(b % 2) * 8 + k] - (0 if b % 8 < 6 else 2 if k % 2 else 0)
            out += at(shamisen(m, beat * 0.9, 0.28 if k % 2 == 0 else 0.2, k), t0 + k * beat / 2, d)[:n]
        # taiko: DON . DON-DON . ka-ra
        pat = [(0, 'don'), (1, 'ka'), (1.5, 'ka'), (2, 'don'), (2.5, 'don'), (3, 'ka'), (3.5, 'don' if b % 4 == 3 else 'ka')]
        for (bt, kind) in pat:
            hit = taiko(0.5, 100, 52, 0.55, 6) if kind == 'don' else kara(0.25)
            out += at(hit, t0 + bt * beat, d)[:n]
        # chanchiki on the off-beats
        for k in range(4):
            out += at(kane(1320, 0.25, 0.12 if k % 2 else 0.07), t0 + k * beat + beat / 2, d)[:n]
    # shinobue melody: 4-bar phrases, rests between
    phrases = [
        [(79, 1), (81, 0.5), (83, 0.5), (81, 1), (79, 1), (76, 2), (74, 2)],
        [(74, 1), (76, 1), (79, 1.5), (81, 0.5), (83, 2), (81, 1), (79, 1)],
        [(86, 1.5), (83, 0.5), (81, 1), (79, 1), (81, 1), (79, 1), (76, 2)],
        [(74, 1), (76, 0.5), (79, 0.5), (76, 1), (74, 1), (74, 4)],
    ]
    for ph in range(4):
        t = (ph * 4) * 4 * beat
        prev = None
        for (m, ln) in phrases[ph]:
            out += at(fue(m, ln * beat * 0.95, vel=0.22, glide_from=prev), t, d)[:n]
            prev = m
            t += ln * beat
    out = reverb(out, 1.3, 0.2)[:n]
    out = np.tanh(out / np.abs(out).max() * 1.3) * 0.8
    path = os.path.join(OUT, 's_music.wav')
    with wave.open(path, 'w') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((out * 32767).astype(np.int16).tobytes())
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', path, '-b:a', '112k', os.path.join(OUT, 's_music.mp3')], check=True)
    os.remove(path)


def ambience():
    """a gentle 24 s loop: breeze through the trees and the odd furin wind chime"""
    d = 24.0
    n = int(SR * d)
    t = T(d)
    wind = lp(noise(d, 'pink'), 900) * (0.5 + 0.5 * np.sin(2 * np.pi * t / 8.0) ** 2) * 0.25
    out = wind.copy()
    r = np.random.default_rng(11)
    for k in range(9):
        t0 = 1.0 + k * 2.5 + r.random() * 1.2
        f = 2400 + r.random() * 600
        ch = sum(a * osc(f * rr, 2.0) * expdec(int(SR * 2.0), kk) for rr, a, kk in ((1, 1, 2.5), (2.71, 0.4, 4), (5.1, 0.15, 7)))
        out += at(ch * 0.07, t0, d)[:n]
    # fade the edges into each other for a seamless loop
    m = int(SR * 1.0)
    out[:m] = out[:m] * np.linspace(0, 1, m) + out[-m:] * np.linspace(1, 0, m)
    out = out[:-m]
    out = out / np.abs(out).max() * 0.6
    path = os.path.join(OUT, 's_amb.wav')
    with wave.open(path, 'w') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((out * 32767).astype(np.int16).tobytes())
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', path, '-b:a', '64k', os.path.join(OUT, 's_amb.mp3')], check=True)
    os.remove(path)


if __name__ == '__main__':
    for name, fn in [('s_slash', s_slash), ('s_crack', s_crack), ('s_break', s_break), ('s_guard', s_guard), ('s_land', s_land),
                     ('s_heart', s_heart), ('s_clear', s_clear), ('s_coin', s_coin), ('s_level', s_level), ('s_wave', s_wave), ('s_alarm', s_alarm), ('s_down', s_down)]:
        S.save(name, fn())
    music_breaker()
    ambience()
