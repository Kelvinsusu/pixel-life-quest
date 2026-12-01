"""Original 8-bit soundtrack + SFX synthesised with numpy. Driven by Timeline.music cues and Timeline.sfx."""
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

SR = 44100
N = 0
mus = fx = None
rng = np.random.default_rng(3)
def mf(m): return 440.0 * 2 ** ((m - 69) / 12)
def add(buf, t, s):
    a = int(t * SR); b = min(N, a + len(s))
    if b > a and a >= 0: buf[a:b] += s[:b - a]
def pulse(f, dur, duty=0.5, vol=0.2, dec=0.0, att=0.004, rel=0.02, sweep=None, vib=0.0):
    n = max(1, int(dur * SR)); t = np.arange(n) / SR
    ff = f * np.ones(n) if sweep is None else np.geomspace(sweep[0], sweep[1], n)
    if vib: ff = ff * (1 + vib * np.sin(2 * np.pi * 6 * t))
    ph = np.cumsum(ff) / SR
    s = np.where((ph % 1) < duty, 1.0, -1.0)
    e = np.ones(n)
    na = min(n, int(att * SR)); e[:na] = np.linspace(0, 1, na) if na else 1
    nr = min(n, int(rel * SR)); e[n - nr:] *= np.linspace(1, 0, nr) if nr else 1
    if dec: e *= np.exp(-t * dec)
    return s * e * vol
def tri(f, dur, vol=0.3, rel=0.02):
    n = max(1, int(dur * SR)); t = np.arange(n) / SR; ph = (f * t) % 1
    s = 4 * np.abs(ph - 0.5) - 1; s = np.round(s * 7.5) / 7.5
    e = np.ones(n); nr = min(n, int(rel * SR)); e[n - nr:] = np.linspace(1, 0, nr)
    return s * e * vol
def noise(dur, vol=0.2, dec=20, hp=None, lp=None, rate=1.0):
    n = max(1, int(dur * SR)); t = np.arange(n) / SR
    step = max(1, int(1 / rate)); r = np.repeat(rng.choice([-1.0, 1.0], n // step + 1), step)[:n]
    if hp: r = sosfilt(butter(2, hp / (SR / 2), 'high', output='sos'), r)
    if lp: r = sosfilt(butter(2, lp / (SR / 2), 'low', output='sos'), r)
    return r * np.exp(-t * dec) * vol
def kick(t, v=0.5):
    add(mus, t, pulse(1, 0.12, 0.5, v * 0.8, dec=25, sweep=(180, 50))); add(mus, t, noise(0.05, v * 0.3, 60, lp=800))
def snare(t, v=0.4): add(mus, t, noise(0.16, v, 22, hp=900, rate=0.5))
def hat(t, v=0.12): add(mus, t, noise(0.04, v, 90, hp=6000))

# ------------------------------------------------ composition
MEL = [[(72, 1), (76, 1), (79, 2), (81, 1), (79, 1), (76, 2)],
       [(77, 1), (76, 1), (74, 1), (72, 1), (74, 4)],
       [(72, 1), (76, 1), (79, 2), (84, 1), (83, 1), (81, 2)],
       [(79, 2), (76, 1), (74, 1), (72, 4)],
       [(81, 2), (81, 1), (79, 1), (77, 2), (76, 1), (74, 1)],
       [(76, 2), (77, 1), (79, 1), (81, 3), (None, 1)],
       [(77, 1), (76, 1), (74, 1), (76, 1), (77, 2), (74, 1), (71, 1)],
       [(72, 2), (67, 2), (72, 4)]]
CH = [[(0, 'M'), (0, 'M')], [(5, 'M'), (7, 'M')], [(0, 'M'), (0, 'M')], [(7, 'M'), (0, 'M')],
      [(9, 'm'), (9, 'm')], [(9, 'm'), (5, 'M')], [(2, 'm'), (7, 'M')], [(0, 'M'), (0, 'M')]]
def minorize(m, key):
    d = (m - key) % 12
    return m - 1 if d in (4, 9, 11) else m
def theme(t0, t1, key=0, bpm=150, minor=False, mel=True, arp=True, bass=True, drums=True, vol=1.0, bars=None, octave=0, fade=0.15, rit=None, duty=0.25):
    e8 = 60 / bpm / 2
    t = t0; b = 0; order = bars or list(range(8))
    while t < t1 - 0.02:
        bi = order[b % len(order)]
        if rit: e8 = 60 / (bpm + (rit - bpm) * min(1, (t - t0) / (t1 - t0))) / 2
        # melody
        if mel:
            tt = t
            for m, l in MEL[bi]:
                if m is not None and tt < t1:
                    mm = m + key + octave
                    if minor: mm = minorize(mm, 60 + key)
                    d = min(l * e8 * 0.92, t1 - tt)
                    add(mus, tt, pulse(mf(mm), d, duty, 0.11 * vol, rel=0.03, vib=0.004 if l >= 2 else 0))
                tt += l * e8
        for h, (root, q) in enumerate(CH[bi]):
            th = t + h * 4 * e8
            if th >= t1: break
            r = 48 + root + key
            third = 4 if q == 'M' else 3
            if minor and q == 'M' and root in (0, 5, 7): third = 3 if root == 0 else third
            if bass:
                for k, iv in enumerate((0, 12, 7, 12)):
                    tk = th + k * e8
                    if tk < t1: add(mus, tk, tri(mf(r - 12 + iv), e8 * 0.9, 0.32 * vol))
            if arp:
                for k in range(8):
                    tk = th + k * e8 / 2
                    if tk < t1:
                        iv = (0, third, 7, 12)[k % 4]
                        mm = r + 12 + iv
                        if minor: mm = minorize(mm, 60 + key)
                        add(mus, tk, pulse(mf(mm), e8 * 0.45, 0.125, 0.045 * vol, dec=6))
            if drums:
                for k in range(4):
                    tk = th + k * e8
                    if tk >= t1: break
                    if k == 0: kick(tk, 0.45 * vol)
                    if k == 2: snare(tk, 0.28 * vol)
                    hat(tk, 0.07 * vol); hat(tk + e8 / 2, 0.04 * vol)
        t += 8 * e8; b += 1

def bonus(t0, t1, key=7, bpm=184):
    e16 = 60 / bpm / 4; t = t0; i = 0
    seq = [0, 4, 7, 12, 16, 12, 7, 4]
    prog = [0, 5, 7, 0]
    while t < t1:
        root = 60 + key + prog[(i // 16) % 4]
        add(mus, t, pulse(mf(root + seq[i % 8] + (12 if (i // 8) % 2 else 0)), e16 * 0.8, 0.25, 0.09, dec=4))
        if i % 4 == 0: add(mus, t, tri(mf(root - 24), e16 * 3.6, 0.32)); kick(t, 0.4)
        if i % 8 == 4: snare(t, 0.3)
        hat(t, 0.05)
        t += e16; i += 1

def jingle_intro(t):
    for i, m in enumerate([67, 72, 76, 79]): add(mus, t + i * 0.11, pulse(mf(m), 0.1, 0.5, 0.12))
    add(mus, t + 0.44, pulse(mf(84), 0.7, 0.5, 0.12, dec=2)); add(mus, t + 0.44, tri(mf(48), 0.7, 0.35))
    add(mus, t + 0.44, pulse(mf(76), 0.7, 0.25, 0.06, dec=2))

# ------------------------------------------------ SFX
def S(name, t):
    if name == 'jump': add(fx, t, pulse(0, 0.16, 0.5, 0.09, sweep=(330, 900), rel=0.05))
    elif name == 'coin': add(fx, t, pulse(mf(83), 0.06, 0.5, 0.07)); add(fx, t + 0.06, pulse(mf(88), 0.22, 0.5, 0.07, dec=10))
    elif name == 'bump': add(fx, t, pulse(0, 0.08, 0.5, 0.12, sweep=(220, 110)))
    elif name == 'stomp': add(fx, t, noise(0.1, 0.25, 30, lp=2500)); add(fx, t, pulse(0, 0.12, 0.5, 0.1, sweep=(500, 120)))
    elif name == 'power':
        for i, m in enumerate([72, 76, 79, 84, 76, 79, 84, 88, 79, 84, 88, 91]): add(fx, t + i * 0.045, pulse(mf(m), 0.05, 0.25, 0.07))
    elif name == '1up':
        for i, m in enumerate([84, 88, 91, 96, 100, 103]): add(fx, t + i * 0.08, pulse(mf(m), 0.08, 0.5, 0.08))
    elif name == 'fall': add(fx, t, pulse(0, 1.1, 0.5, 0.11, sweep=(900, 90), vib=0.04))
    elif name == 'gameover':
        for i, m in enumerate([72, 71, 70, 69]): add(fx, t + i * 0.32, pulse(mf(m), 0.3, 0.5, 0.1))
        add(fx, t + 1.3, pulse(mf(65), 1.0, 0.25, 0.09, dec=1.5)); add(fx, t + 1.3, pulse(mf(68), 1.0, 0.25, 0.07, dec=1.5)); add(fx, t + 1.3, tri(mf(41), 1.0, 0.35))
    elif name == 'beep': add(fx, t, pulse(mf(81), 0.08, 0.5, 0.08))
    elif name == 'select': add(fx, t, pulse(mf(88), 0.05, 0.5, 0.09)); add(fx, t + 0.06, pulse(mf(93), 0.12, 0.5, 0.09, dec=8))
    elif name == 'start':
        for i, m in enumerate([72, 79, 84]): add(fx, t + i * 0.07, pulse(mf(m), 0.07, 0.5, 0.09))
    elif name == 'intro': pass
    elif name == 'flag': add(fx, t, pulse(0, 0.8, 0.25, 0.08, sweep=(1400, 350)))
    elif name == 'clear':
        for i, m in enumerate([72, 76, 79, 84, 88, 91]): add(fx, t + i * 0.1, pulse(mf(m), 0.1, 0.5, 0.09))
        for i, m in enumerate([91, 93, 95]): add(fx, t + 0.6 + i * 0.16, pulse(mf(m), 0.15, 0.5, 0.09))
        add(fx, t + 1.08, pulse(mf(96), 1.2, 0.5, 0.09, dec=1.2)); add(fx, t + 1.08, tri(mf(48), 1.2, 0.35))
    elif name == 'firework': add(fx, t, noise(0.7, 0.22, 6, lp=3000, rate=0.3))
    elif name == 'grow': add(fx, t, pulse(0, 0.9, 0.25, 0.07, sweep=(220, 1400), vib=0.05))
    elif name == 'achieve':
        for i, m in enumerate([88, 91, 96]): add(fx, t + i * 0.06, pulse(mf(m), 0.07, 0.25, 0.05))
    elif name == 'glitch': add(fx, t, noise(0.18, 0.12, 8, hp=1500, rate=0.2)); add(fx, t + 0.05, pulse(mf(40 + int(t * 7) % 30 + 50), 0.08, 0.125, 0.06))
    elif name == 'zap': add(fx, t, pulse(0, 0.14, 0.25, 0.07, sweep=(1800, 600)))
    elif name == 'boom':
        add(fx, t, noise(1.4, 0.4, 3, lp=1800, rate=0.25)); add(fx, t, pulse(0, 0.6, 0.5, 0.15, dec=4, sweep=(200, 40)))
    elif name == 'jet': add(fx, t, noise(1.2, 0.16, 1.5, hp=600, lp=5000)); S('power', t)

# ------------------------------------------------ arrangement from cues
def fanfare(t):
    for i, m in enumerate([72, 76, 79, 84, 88, 91]): add(mus, t + 0.25 + i * 0.09, pulse(mf(m), 0.18, 0.125, 0.07, dec=8))
    add(mus, t + 0.8, pulse(mf(84), 1.2, 0.25, 0.08, dec=1.5)); add(mus, t + 0.8, tri(mf(48), 1.2, 0.3))

def menu(t0, t1):
    for k in range(int((t1 - t0 - 0.2) / 0.2)):
        tk = t0 + k * 0.2; add(mus, tk, pulse(mf([60, 64, 67, 72, 67, 64][k % 6] + 12), 0.12, 0.125, 0.04, dec=8))
        if k % 4 == 0: add(mus, tk, tri(mf([36, 41, 43, 36][(k // 4) % 4]), 0.7, 0.25))

def suspense(t0, t1):
    for k in range(int((t1 - t0 - 0.3) / 0.3)):
        tk = t0 + k * 0.3; add(mus, tk, tri(mf(45 if k % 2 == 0 else 44), 0.25, 0.3)); add(mus, tk + 0.15, pulse(mf(69), 0.08, 0.125, 0.03))

def final_chord(t, key=0):
    add(mus, t, tri(mf(36 + key), 2.6, 0.35))
    for m in (72, 76, 79, 84): add(mus, t + 0.2, pulse(mf(m + key), 2.8, 0.25, 0.05, dec=0.8))

def level(T0, T1, p):
    key = int(p.get('key', 0)); bpm = float(p.get('bpm', 150)); minor = bool(p.get('minor', False))
    vol = float(p.get('vol', 1.0)); duty = float(p.get('duty', 0.25)); mode = p.get('mode', 'run')
    kw = dict(key=key, minor=minor, vol=vol, duty=duty)
    if mode == 'fall':
        theme(T0, T0 + 3.5, bpm=bpm, **kw)
        theme(T0 + 3.6, T0 + 7.4, key=key, bpm=120, minor=True, drums=False, arp=False, rit=70, vol=0.8 * vol)
        for k in range(3): add(mus, T0 + 9.0 + k * 0.7, tri(mf(33), 0.18, 0.4)); add(mus, T0 + 9.25 + k * 0.7, tri(mf(33), 0.14, 0.3))
    elif mode == 'fly':
        if p.get('boss'):
            theme(T0, T0 + 3.0, key=7, bpm=176, duty=0.5)
            theme(T0 + 3.0, T0 + 6.3, key=4, bpm=184, minor=True, vol=0.9, bars=[4, 5, 6, 7])
            theme(T0 + 6.4, T1 - 0.05, key=7, bpm=176, bars=[2, 3, 6, 7], duty=0.5)
        else: theme(T0, T1 - 0.05, key=7, bpm=176, duty=0.5)
    elif mode == 'flag':
        theme(T0, T0 + (p.get('flag_t') or (T1 - T0 - 4.4)) + 0.25, bpm=bpm, **kw)
    elif mode == 'next':
        theme(T0, T1 - 4.0, key=key, bpm=min(bpm, 112), drums=False, vol=0.8 * vol, bars=[0, 1, 2, 3])
        theme(T1 - 4.0, T1 - 0.1, key=key, bpm=100, drums=False, vol=0.6 * vol, bars=[4, 5, 6, 7])
    elif p.get('bonus'):
        cut = T0 + (T1 - T0) * 0.55
        theme(T0, cut, bpm=bpm, **kw); bonus(cut, T1 - 0.05, key=(key + 7) % 12)
    else:
        theme(T0, T1 - 0.05, bpm=bpm, **kw)


def render(tl, out_wav):
    global N, mus, fx
    N = int(SR * (tl.dur + 2)); mus = np.zeros(N); fx = np.zeros(N)
    for kind, T0, T1, p in tl.music:
        if kind == 'presents': fanfare(T0)
        elif kind == 'title': theme(T0 + 0.2, T1 - 0.05, key=0, bpm=128, bars=[0, 1, 2, 3], drums=False, vol=0.9)
        elif kind == 'name': menu(T0 + 0.1, T1)
        elif kind == 'jingle': jingle_intro(T0)
        elif kind == 'level': level(T0, T1, p)
        elif kind == 'choice': suspense(T0, T1)
        elif kind == 'end':
            theme(T0, T1 - 3.0, key=0, bpm=120, bars=[4, 5, 6, 7], vol=0.85); final_chord(T1 - 2.9)
    for t, n in tl.sfx: S(n, t)
    mix = mus * 0.9 + fx
    mix = sosfilt(butter(1, 30 / (SR / 2), 'high', output='sos'), mix)[:int(SR * tl.dur)]
    fn = int(1.2 * SR); mix[-fn:] *= np.linspace(1, 0, fn)
    mix = mix / max(1e-6, np.max(np.abs(mix))) * 0.9
    wavfile.write(out_wav, SR, (np.stack([mix, mix], 1) * 32767).astype(np.int16))
