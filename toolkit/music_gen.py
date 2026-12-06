"""usage: python3 music.py timing.json out.wav
Original synthwave/phonk-ish beat + scene-change impacts. 44.1k stereo WAV."""
import numpy as np, wave, json, sys
TIM = json.load(open(sys.argv[1]))
OUTWAV = sys.argv[2]

SR = 44100
DUR = TIM["duration"]
N = int(SR * DUR)
t_all = np.arange(N) / SR
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(7)

BPM = 141.2  # 8 beats = 3.4s, so bars line up with fact cuts
BEAT = 60 / BPM
CUTS = TIM["cuts"]
START = CUTS[1] if len(CUTS) > 1 else 2.8


def add(buf, start, sig, gain=1.0):
    i = int(start * SR)
    if i >= N: return
    j = min(N, i + len(sig))
    buf[i:j] += sig[: j - i] * gain


def both(start, sig, gain=1.0, pan=0.0):
    add(L, start, sig, gain * (1 - max(0, pan)))
    add(R, start, sig, gain * (1 + min(0, pan)))


def env(n, a=0.005, d=0.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / d)


def kick():
    n = int(0.45 * SR); t = np.arange(n) / SR
    f = 45 + 110 * np.exp(-t * 30)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.tanh(2.5 * np.sin(ph) * np.exp(-t * 6))


def snare():
    n = int(0.3 * SR); t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    noise = np.convolve(noise, [1, -0.9], "same")
    body = np.sin(2 * np.pi * 190 * t) * np.exp(-t * 25)
    return (0.7 * noise * np.exp(-t * 14) + 0.5 * body)


def hat(open_=False):
    n = int((0.25 if open_ else 0.06) * SR)
    x = rng.standard_normal(n); x = np.diff(np.concatenate([[0], x]))
    return x * env(n, 0.001, 0.08 if open_ else 0.015) * 0.5


def saw(freq, dur, detune=0.0):
    t = np.arange(int(dur * SR)) / SR
    out = 0
    for d in (-detune, 0, detune):
        out = out + (2 * ((t * freq * (1 + d)) % 1) - 1)
    return out / 3


def lowpass(x, a):
    y = np.zeros_like(x); s = 0.0
    for i in range(len(x)):
        s += a * (x[i] - s); y[i] = s
    return y


def note(m):
    return 440 * 2 ** ((m - 69) / 12)


# Chords: Am - F - C - G  (one chord per 2 beats... use per bar of 4 beats)
PROG = [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)]  # Am F C G
BASS = [45, 41, 36, 43]

# ---- intro riser (0 -> 2.8) ----
n = int(START * SR); t = np.arange(n) / SR
noise = rng.standard_normal(n)
riser = lowpass(noise, 0.02) * 0 + noise * (t / START) ** 2 * 0.18
sweep = np.sin(2 * np.pi * np.cumsum(200 + 1400 * (t / START) ** 2) / SR) * (t / START) ** 2 * 0.12
both(0, riser + sweep)
# intro pad (Am) quiet
for m in PROG[0]:
    p = saw(note(m), START, 0.006)
    p = lowpass(p, 0.03) * np.minimum(1, t / 0.6) * 0.18
    both(0, p, pan=0.3); both(0, p * 0.9, pan=-0.3)
# intro kicks on beats to hook (sparse)
for k in range(4):
    both(0.05 + k * 0.7, kick(), 0.55)

# ---- main groove ----
beats = int((DUR - START) / BEAT) + 1
for b in range(beats):
    tb = START + b * BEAT
    bar = (b // 4) % 4
    both(tb, kick(), 0.85)
    if b % 2 == 1:
        both(tb, snare(), 0.45)
    both(tb + BEAT / 2, hat(), 0.5, pan=0.4)
    both(tb, hat(), 0.25, pan=-0.4)
    if b % 4 == 3:
        both(tb + BEAT * 0.75, hat(True), 0.3, pan=0.4)
    # offbeat bass (classic synthwave 8ths)
    for e in range(2):
        f = note(BASS[bar] + (12 if e == 1 else 0))
        bs = saw(f, BEAT / 2 * 0.95, 0.003)
        bs = lowpass(bs, 0.08) * env(len(bs), 0.003, 0.12)
        both(tb + e * BEAT / 2, bs, 0.35)

# pads per bar (smoothed)
bar_len = BEAT * 4
nb = int((DUR - START) / bar_len) + 1
for i in range(nb):
    tb = START + i * bar_len
    for m in PROG[i % 4]:
        p = saw(note(m), bar_len, 0.007)
        tt = np.arange(len(p)) / SR
        p = lowpass(p, 0.035) * np.minimum(1, tt / 0.05) * np.minimum(1, (bar_len - tt) / 0.05) * 0.12
        both(tb, p, pan=0.35); both(tb, p, pan=-0.35)
    # arp lead
    for s in range(8):
        m = PROG[i % 4][s % 3] + 12 + (12 if s in (3, 7) else 0)
        ld = saw(note(m), BEAT / 2 * 0.8)
        ld = lowpass(ld, 0.15) * env(len(ld), 0.002, 0.09)
        both(tb + s * BEAT / 2, ld, 0.09, pan=0.5 if s % 2 else -0.5)
        # echo
        both(tb + s * BEAT / 2 + BEAT * 0.75, ld, 0.04, pan=-0.5 if s % 2 else 0.5)

# ---- impacts + whooshes at each cut ----
def impact():
    n = int(1.2 * SR); t = np.arange(n) / SR
    boom = np.sin(2 * np.pi * np.cumsum(35 + 80 * np.exp(-t * 12)) / SR) * np.exp(-t * 3)
    crack = rng.standard_normal(n) * np.exp(-t * 30)
    return np.tanh(1.8 * (boom + 0.4 * crack))


def whoosh(d=0.35):
    n = int(d * SR); t = np.arange(n) / SR
    x = rng.standard_normal(n)
    a = 0.02 + 0.25 * (t / d)
    y = np.zeros(n); s = 0.0
    for i in range(n):
        s += a[i] * (x[i] - s); y[i] = s
    return y * np.sin(np.pi * t / d) * 1.4


for c in CUTS:
    both(c, impact(), 0.55)
    if c > 0:
        both(c - 0.33, whoosh(), 0.6)

# outro fade
fade = np.ones(N); fl = int(1.2 * SR); fade[-fl:] = np.linspace(1, 0, fl)
st = np.stack([L * fade, R * fade], axis=1)
st = np.tanh(st * 1.2)
st = st / np.max(np.abs(st)) * 0.89
pcm = (st * 32767).astype(np.int16)
with wave.open(OUTWAV, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("ok")
