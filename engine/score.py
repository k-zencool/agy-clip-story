"""An original quiet score, computed here, so no music licence is needed. Moods: warm, bright, tense."""
import os, wave
import numpy as np
SR = 48000; hz = lambda m: 440 * 2 ** ((m - 69) / 12)
MOODS = {"warm": (.55, [[53, 60, 64, 69], [55, 59, 62, 67], [52, 59, 62, 67], [57, 60, 64, 72]], 1), "bright": (.48, [[60, 64, 67, 72], [55, 62, 67, 71], [57, 60, 64, 69], [53, 60, 65, 69]], 1), "tense": (.75, [[45, 57, 60, 64], [45, 56, 59, 64], [41, 57, 60, 65], [40, 56, 59, 62]], 0)}
def write(d, dur, mood):
    if mood not in MOODS: from common import stop; stop(f"music is a file, null, or auto:{' auto:'.join(MOODS)}")
    out = os.path.join(d, "cache", f"score-{mood}-{dur:.2f}.wav")
    if os.path.exists(out): return out
    N = int(dur * SR); y = np.zeros((N, 2)); rng = np.random.default_rng(5); B, CH, groove = MOODS[mood]
    def put(x, t, g, pan=0): i = int(max(0, t) * SR); x = x[:max(0, N - i)]; y[i:i + len(x), 0] += x * g * np.cos((pan + 1) * np.pi / 4); y[i:i + len(x), 1] += x * g * np.sin((pan + 1) * np.pi / 4)
    ax = lambda s: np.arange(int(s * SR)) / SR
    def piano(m, s=3.2): t = ax(s); F = hz(m); return sum(1 / k ** 1.55 * np.sin(2 * np.pi * F * k * np.sqrt(1 + 3e-4 * k * k) * t + k) * np.exp(-t * (.6 + .34 * k) * (F / 260) ** .35) for k in range(1, 8) if F * k < 9000) * np.minimum(1, t / .003) * np.minimum(1, (s - t) / .05) * .6
    def pad(c, s): t = ax(s); return sum(np.sin(2 * np.pi * hz(m) * (1 + q) * t + m) + .3 * np.sin(4 * np.pi * hz(m) * (1 - q) * t) for m in c for q in (-.0015, .0015)) / len(c) / 2 * np.sin(np.pi * np.clip(t / s, 0, 1)) ** .6
    def pluck(m): t = ax(.7); F = hz(m); return (np.sin(2 * np.pi * F * t) + .35 * np.sin(4 * np.pi * F * t + 1)) * np.exp(-t * 7) * np.minimum(1, t / .002)
    def bass(m): t = ax(.55); return np.tanh(1.6 * np.sin(2 * np.pi * hz(m) * t)) * np.exp(-t * 3) * np.minimum(1, t / .006) * np.minimum(1, (.55 - t) / .05)
    t = ax(.3); kick = np.sin(2 * np.pi * (48 * t + 2.4 * (1 - np.exp(-t * 32)))) * np.exp(-t * 13); t = ax(.07); shk = np.diff(rng.standard_normal(len(t) + 1)) * .5 * np.exp(-t * 60); t = 0.; bar = 0
    while t < dur - 1:
        c = CH[bar % 4]; go = groove and bar >= 2 and t < dur - 5; put(pad(c, 4 * B + .8), t - .3, .15); put(piano(c[0] - 12 if c[0] > 48 else c[0], 4), t, .13)
        for b, n in enumerate([c[3], c[2]] if go else [c[3], c[2], c[1] + 12, c[2]]): put(piano(n + (12 if bar % 8 > 3 else 0)), t + b * B * (2 if go else 1), .10, .2 * (-1) ** b)
        if go:
            for e in range(8): put(pluck((c[1:] + [c[1] + 12])[[0, 2, 1, 3, 2, 1, 3, 2][e]] + 12), t + e * B / 2, .05 + .02 * (e % 4 == 0), .5 * (-1) ** e); put(shk, t + e * B / 2, .035 if e % 2 else .018, .3)
            for b, q in ((0, 0), (1.5, 0), (2, 7), (3.5, 0)): put(bass(c[0] - 12 + q), t + b * B, .11)
            for b in (0, 2): put(kick, t + b * B, .22)
        t += 4 * B; bar += 1
    n = int(1.8 * SR); ir = rng.standard_normal((n, 2)) * np.exp(-np.arange(n) / SR * 3)[:, None]; M = 1 << int(np.ceil(np.log2(N + n)))
    f = np.fft.rfftfreq(M, 1 / SR); lp = 1 / (1 + (f / 4500) ** 4); w = np.stack([np.fft.irfft(np.fft.rfft(y[:, k], M) * np.fft.rfft(ir[:, k], M) * lp, M)[:N] for k in (0, 1)], 1) / 70
    y = y + w * .6; y /= np.abs(y).max() / .8
    with wave.open(out, "wb") as o: o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR); o.writeframes((y * 32767).astype("<i2").tobytes())
    return out
