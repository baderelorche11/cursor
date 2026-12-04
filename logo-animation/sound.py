import numpy as np, wave, sys
SR = 48000; DUR = 7.0; N = int(SR * DUR)
t = np.arange(N) / SR
rng = np.random.default_rng(3)
L = np.zeros(N); R = np.zeros(N)

def env(t0, a, d, length=None):
    x = t - t0
    e = np.where(x < 0, 0, np.where(x < a, x / max(a, 1e-4), np.exp(-(x - a) / d)))
    return e

def add(sig, pan=0.0, g=1.0):
    global L, R
    L += sig * g * np.sqrt((1 - pan) / 2); R += sig * g * np.sqrt((1 + pan) / 2)

def lowpass(x, fc):
    # simple one-pole, time-varying fc allowed
    fc = np.broadcast_to(fc, x.shape)
    a = np.exp(-2 * np.pi * fc / SR); y = np.zeros_like(x); s = 0.0
    for i in range(len(x)):
        s = (1 - a[i]) * x[i] + a[i] * s; y[i] = s
    return y

# 1) ambient pad (warm chord, D major-ish) fading in and out
pad = np.zeros(N)
for f, amp in [(73.42, .5), (110, .35), (146.83, .3), (185, .18), (220, .15), (293.66, .08)]:
    pad += amp * np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 0.2 * t))
pad *= np.clip(t / 1.5, 0, 1) * np.clip((DUR - t) / 1.2, 0, 1)
add(pad, 0, .09)

# 2) rising whoosh during ring draw (0.15 – 1.45 s), panned left→right
n = rng.standard_normal(N)
x = np.clip((t - 0.15) / 1.3, 0, 1)
fc = 300 + 5000 * x ** 2
w = lowpass(n, fc) * np.sin(np.pi * x) ** 1.5
add(w * np.clip(1 - 2 * np.abs(x - .5), 0, 1) ** 0 , 0, .0)  # placeholder (keeps API)
L += w * .55 * (1 - x); R += w * .55 * x

# 3) impact / boom when disc + globe land (~1.4 s)
x = t - 1.38
boom = np.where(x > 0, np.sin(2 * np.pi * (55 * x - 40 * x * x)) * np.exp(-x / .45), 0)
add(boom, 0, .9)
add(lowpass(n, 1200) * env(1.38, .005, .12), 0, .35)

# 4) golden shimmer chime at ring completion / globe (1.45 s) – bell partials
def bell(t0, f0, g, pan=0):
    x = t - t0; s = np.zeros(N)
    for k, (m, d) in enumerate([(1, 1.6), (2.76, .9), (5.4, .5), (8.93, .3)]):
        s += np.where(x > 0, np.sin(2 * np.pi * f0 * m * x) * np.exp(-x / d) / (k + 1), 0)
    add(s, pan, g)
bell(1.45, 880, .18, -.2); bell(1.5, 1318.5, .12, .25)

# 5) soft swishes for each text reveal
def swish(t0, dur, g, pan_from, pan_to):
    x = np.clip((t - t0) / dur, 0, 1)
    s = lowpass(rng.standard_normal(N), 800 + 4000 * x) * np.where((t > t0) & (t < t0 + dur), np.sin(np.pi * x) ** 2, 0)
    p = pan_from + (pan_to - pan_from) * x
    global L, R
    L += s * g * np.sqrt((1 - p) / 2); R += s * g * np.sqrt((1 + p) / 2)
swish(2.0, .8, .35, .7, -.7)     # Arabic title right→left
swish(2.6, .7, .22, 0, 0)        # subtitle from centre
swish(3.2, .8, .3, -.7, .7)      # English left→right

# 6) sparkle during shine sweep (4.2 – 5.2 s): random high pings
for i in range(26):
    t0 = 4.2 + i / 26 * 1.0 + rng.uniform(-.02, .02)
    f = rng.uniform(2500, 6000); pan = -1 + 2 * i / 25
    x = t - t0
    s = np.where(x > 0, np.sin(2 * np.pi * f * x) * np.exp(-x / .08), 0)
    add(s, pan, .05)
bell(4.25, 1760, .08, -.5); bell(4.7, 2349.3, .07, .5)

# 7) final soft resolve chord tail (5.2 s)
bell(5.2, 587.33, .1, 0); bell(5.22, 880, .07, 0)

st = np.stack([L, R], 1)
st *= np.clip((DUR - t) / .6, 0, 1)[:, None]
st /= np.max(np.abs(st)) / .89
with wave.open(sys.argv[1], 'wb') as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
    wf.writeframes((st * 32767).astype('<i2').tobytes())
