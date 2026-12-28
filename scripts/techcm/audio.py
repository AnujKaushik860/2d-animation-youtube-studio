"""Sound for TechCM Studio films, made in code: synthesized effects, modern BGM & ambience beds, real CC0 foley
samples (assets/sfx.json), auto-looping BGM tracks, smooth lookahead voiceover ducking and a measurable mix report.

Every recipe is called by name from film.cue(t, "name", **kw) or film.bed("name", t0, t1, gain).
"""
import math, subprocess, wave
import numpy as np

from .core import unpack
from .film import ffmpeg

SR = 44100
_cache = {}


# ---------------------------------------------------------------- building blocks
def _t(dur):
    return np.arange(int(dur * SR)) / SR


def band(sig, lo=0, hi=SR / 2, soft=0.25):
    """FFT band-pass with soft shoulders (no scipy needed)."""
    n = len(sig)
    if n == 0:
        return sig
    F = np.fft.rfft(sig)
    f = np.fft.rfftfreq(n, 1 / SR)
    m = np.ones_like(f)
    if lo > 0:
        m *= np.clip((f - lo * (1 - soft)) / (lo * soft + 1e-9), 0, 1)
    if hi < SR / 2:
        m *= np.clip((hi * (1 + soft) - f) / (hi * soft + 1e-9), 0, 1)
    return np.fft.irfft(F * m, n)


def noise(dur, lo=20, hi=16000, seed=0):
    return band(np.random.default_rng(seed).standard_normal(int(dur * SR)), lo, hi)


def tone(freq, dur, shape="sine"):
    f = np.full(int(dur * SR), freq, float) if np.isscalar(freq) else np.asarray(freq, float)
    ph = np.cumsum(f) * math.tau / SR
    if shape == "saw":
        return sum(np.sin(ph * k) / k for k in range(1, 9)) * 0.6
    if shape == "tri":
        return np.sin(ph) + np.sin(ph * 3) / 9
    if shape == "square":
        return sum(np.sin(ph * k) / k for k in range(1, 10, 2)) * 0.75
    return np.sin(ph)


def sweep(f0, f1, dur, curve=1.0):
    return f0 + (f1 - f0) * np.linspace(0, 1, int(dur * SR)) ** curve


def env(n, a=0.005, r=0.2, hold=0.0, curve=2.0):
    """Attack / hold / release envelope over n samples (times in seconds)."""
    e = np.zeros(n)
    na = max(1, int(a * SR))
    nh = max(0, int(hold * SR))
    nr = max(1, n - na - nh)
    e[:na] = np.linspace(0, 1, na)[:len(e[:na])]
    if nh > 0:
        e[na:na + nh] = 1
    tail = np.linspace(1, 0, nr) ** curve
    e[na + nh:na + nh + nr] = tail[:len(e[na + nh:na + nh + nr])]
    return e


def bell_env(n, peak=0.5, sharp=2.0):
    x = np.linspace(0, 1, n)
    return np.where(x < peak, (x / peak) ** sharp, ((1 - x) / (1 - peak)) ** sharp)


def reverb(sig, decay=1.2, wet=0.3, seed=5, dark=4000):
    ir = noise(decay, 150, dark, seed) * np.exp(-np.linspace(0, 6, int(decay * SR)))
    n = len(sig) + len(ir)
    out = np.fft.irfft(np.fft.rfft(sig, n) * np.fft.rfft(ir, n), n)
    out *= (np.abs(sig).max() + 1e-9) / (np.abs(out).max() + 1e-9)
    dry = np.zeros(n)
    dry[:len(sig)] = sig
    return dry * (1 - wet * 0.5) + out * wet


def norm(sig, peak=1.0):
    return sig * (peak / (np.abs(sig).max() + 1e-9))


def loop_to(sig, n, xf=0.5):
    """Tile a bed/track to n samples with crossfades so the loop point cannot be heard."""
    if len(sig) == 0:
        return np.zeros(n)
    if len(sig) >= n + int(xf * SR):
        return sig[:n].copy()
    x = min(int(xf * SR), max(1, len(sig) // 4))
    L = max(1, len(sig) - x)
    out = np.zeros(n + len(sig))
    f = np.linspace(0, 1, x)
    pos = 0
    while pos < n:
        s = sig.copy()
        s[:x] *= f
        s[-x:] *= f[::-1]
        out[pos:pos + len(s)] += s
        pos += L
    return out[:n]


def sample(name, pitch=1.0, lowpass=None):
    """A real recording from the bundled set (e.g. 'footstep-wood-001', 'impactmetal-heavy-002', 'dooropen-1')."""
    key = (name, pitch, lowpass)
    if key not in _cache:
        try:
            p = unpack("sfx") / (name + ".ogg")
        except Exception:
            _cache[key] = impact(0.5, 0.25) if "step" not in name else impact(0.35, 0.12)
            return _cache[key]
        if not p.exists():
            raise KeyError(f"no recording named '{name}'. Have: {sorted(x.stem for x in unpack('sfx').glob('*.ogg'))[:200]}")
        raw = subprocess.run(
            [ffmpeg(), "-v", "error", "-i", str(p), "-f", "f32le", "-ac", "1", "-ar", str(int(SR / pitch)), "-"],
            capture_output=True,
        ).stdout
        s = np.frombuffer(raw, np.float32).astype(float)
        _cache[key] = band(s, 0, lowpass) if lowpass and len(s) else s
    return _cache[key]


# ---------------------------------------------------------------- effect recipes (mono arrays)
def whoosh(dur=0.55, lo=250, hi=5000, gain=1.0, seed=1):
    """Camera move / card slide. Longer + lower = heavier."""
    n = int(dur * SR)
    a, b = noise(dur, lo, lo * 3, seed), noise(dur, hi / 3, hi, seed + 1)
    x = np.linspace(0, 1, n)
    return (a * (1 - x) + b * x) * bell_env(n, 0.55, 2.2) * 0.7 * gain


def swish(dur=0.22, **k):
    return whoosh(dur, 900, 9000, k.get("gain", 0.6))


def swipe(dur=0.26, gain=0.65, seed=21):
    """Crisp UI / Shorts whip-swipe."""
    n = int(dur * SR)
    return (whoosh(dur, 600, 8500, 0.85, seed) + tone(sweep(320, 1400, dur, 1.4), dur) * bell_env(n, 0.4, 2.0) * 0.25) * gain


def impact(weight=1.0, dur=0.7):
    """Low hit under a slam, stamp or cut."""
    n = int(dur * SR)
    return (tone(sweep(95, 38, dur, 0.4), dur) * env(n, 0.002, dur, curve=3) + noise(dur, 80, 1800, 3) * env(n, 0.001, 0.09) * 0.5) * weight


def bass_hit(weight=1.0, dur=0.95):
    """Punchy cinematic sub thump for hook reveals and stat drops."""
    n = int(dur * SR)
    sub = tone(sweep(120, 36, dur, 0.35), dur) * env(n, 0.002, dur, curve=2.6)
    click = noise(0.04, 800, 4500, 9) * env(int(0.04 * SR), 0.001, 0.04)
    out = sub.copy()
    out[:len(click)] += click * 0.4
    return out * weight


def sub_drop(dur=1.6, weight=0.95):
    """Deep bass drop descending to 28 Hz for major turns."""
    n = int(dur * SR)
    return tone(sweep(92, 28, dur, 0.6), dur) * env(n, 0.01, dur, curve=1.8) * weight


def boom(dur=2.2, weight=1.0):
    n = int(dur * SR)
    return (tone(sweep(60, 30, dur, 0.5), dur) * env(n, 0.004, dur, curve=2.5) + noise(dur, 30, 220, 4) * env(n, 0.01, dur, curve=3) * 0.6) * weight


def riser(dur=2.0, gain=0.7):
    """Tension build into a reveal. End it exactly on the reveal frame."""
    n = int(dur * SR)
    x = np.linspace(0, 1, n)
    return (noise(dur, 400, 9000, 6) * x ** 2.2 * 0.5 + tone(sweep(110, 440, dur, 2), dur, "saw") * x ** 3 * 0.25) * gain


def tick(freq=2400, gain=0.5):
    n = int(0.03 * SR)
    return tone(freq, 0.03) * env(n, 0.001, 0.03) * gain


def type_hit(freq=1700, gain=0.45):
    """Crisp mechanical keystroke / counter tick."""
    n = int(0.035 * SR)
    return (tone(freq, 0.035) * 0.5 + noise(0.035, 1600, 6500, 14) * 0.6) * env(n, 0.001, 0.034) * gain


def keys(n=12, rate=22, seed=2, gain=0.5):
    """Typewriter / HUD type-on: one click per character at rate chars/sec."""
    r = np.random.default_rng(seed)
    out = np.zeros(int((n / rate + 0.2) * SR))
    for i in range(n):
        c = noise(0.035, 1500, 7000, int(r.integers(1e6))) * env(int(0.035 * SR), 0.001, 0.03) + tone(190, 0.035) * env(int(0.035 * SR), 0.001, 0.03) * 0.6
        p = max(0, int((i / rate + r.uniform(-0.006, 0.006)) * SR))
        out[p:p + len(c)] += c * r.uniform(0.6, 1)
    return out * gain


def stamp(weight=1.0):
    return impact(weight * 0.9, 0.5)[:int(0.5 * SR)] + np.pad(noise(0.12, 900, 5000, 8) * env(int(0.12 * SR), 0.001, 0.1), (0, int(0.38 * SR))) * 0.8


def scratch(dur=0.5, gain=0.5, seed=9):
    """Marker circle / underline being drawn."""
    n = int(dur * SR)
    w = 0.6 + 0.4 * np.sin(np.linspace(0, dur * 40, n) + np.random.default_rng(seed).uniform(0, 6))
    return noise(dur, 1800, 6500, seed) * w * bell_env(n, 0.3, 1.2) * gain


def paper(dur=0.3, gain=0.45, seed=11):
    return noise(dur, 1200, 7000, seed) * bell_env(int(dur * SR), 0.35, 1.5) * gain


def shutter(gain=0.6):
    c = noise(0.02, 2000, 9000, 12) * env(int(0.02 * SR), 0.001, 0.02)
    return np.concatenate([c, np.zeros(int(0.07 * SR)), c * 0.8]) * gain


def camera(gain=0.65):
    return shutter(gain)


def bubbles(n=7, dur=0.9, seed=3, gain=0.45):
    r = np.random.default_rng(seed)
    out = np.zeros(int((dur + 0.2) * SR))
    for _ in range(n):
        d = r.uniform(0.04, 0.09)
        f0 = r.uniform(350, 900)
        b = tone(sweep(f0, f0 * 1.8, d), d) * env(int(d * SR), 0.004, d)
        p = int(r.uniform(0, dur) * SR)
        out[p:p + len(b)] += b * r.uniform(0.4, 1)
    return band(out, 200, 3000) * gain


def splash(weight=1.0):
    return (noise(0.9, 500, 9000, 13) * env(int(0.9 * SR), 0.004, 0.9, curve=2.5) * 0.7 + np.pad(impact(0.7, 0.4), (0, int(0.5 * SR)))[:int(0.9 * SR)]) * weight


def sonar(freq=880, gain=0.5):
    return reverb(tone(freq, 0.12) * env(int(0.12 * SR), 0.002, 0.12), 2.2, 0.55, dark=3000) * gain


def blip(freq=1300, gain=0.35):
    a = tone(freq, 0.045) * env(int(0.045 * SR), 0.002, 0.04)
    return np.concatenate([a, tone(freq * 1.34, 0.06) * env(int(0.06 * SR), 0.002, 0.05)]) * gain


def notify(gain=0.42):
    """Two-note friendly YouTube card / callout chime."""
    a = tone(880, 0.14) * env(int(0.14 * SR), 0.003, 0.13)
    b = tone(1318.5, 0.32) * env(int(0.32 * SR), 0.003, 0.31)
    out = np.zeros(int(0.45 * SR))
    out[:len(a)] += a
    p = int(0.10 * SR)
    out[p:p + len(b)] += b
    return reverb(out, 0.9, 0.25, dark=5000) * gain


def chime(freq=1046.5, gain=0.4):
    """Bright harmonic shimmer chime."""
    n = int(0.9 * SR)
    s = (tone(freq, 0.9) * 0.6 + tone(freq * 1.5, 0.9) * 0.3 + tone(freq * 2.0, 0.9) * 0.2) * env(n, 0.004, 0.89, curve=2.4)
    return reverb(s, 1.2, 0.35, dark=6000) * gain


def sparkle(dur=0.6, gain=0.38, seed=29):
    """Ascending crystalline glissando arpeggio."""
    r = np.random.default_rng(seed)
    notes = [1046.5, 1318.5, 1568.0, 2093.0, 2637.0]
    out = np.zeros(int((dur + 0.5) * SR))
    for i, f in enumerate(notes):
        p = int(i * dur / len(notes) * SR)
        g = tone(f * r.uniform(0.998, 1.002), 0.28) * env(int(0.28 * SR), 0.002, 0.27)
        out[p:p + len(g)] += g
    return reverb(out, 0.9, 0.3, dark=7000) * gain


def level_up(gain=0.45):
    """Upward 4-note triad for positive milestone / chart peak."""
    notes = [523.25, 659.25, 783.99, 1046.5]
    out = np.zeros(int(0.75 * SR))
    for i, f in enumerate(notes):
        p = int(i * 0.08 * SR)
        g = tone(f, 0.24, "tri") * env(int(0.24 * SR), 0.003, 0.23)
        out[p:p + len(g)] += g
    return out * gain


def rewind(dur=0.55, gain=0.5):
    """Tape-stop / quick rewind zip."""
    n = int(dur * SR)
    return (tone(sweep(950, 180, dur, 1.6), dur, "saw") * 0.35 + noise(dur, 400, 4800, 44) * 0.4) * bell_env(n, 0.45, 1.8) * gain


def vinyl(dur=1.5, gain=0.25, seed=31):
    """Subtle warm vinyl dust crackle."""
    n = int(dur * SR)
    r = np.random.default_rng(seed)
    pops = (r.random(n) > 0.9994).astype(float) * r.uniform(0.4, 1.0, n)
    return (noise(dur, 150, 2200, seed) * 0.08 + band(pops, 800, 6000)) * gain


def data(dur=0.6, seed=4, gain=0.3):
    """HUD numbers ticking / readout chatter."""
    r = np.random.default_rng(seed)
    out = np.zeros(int(dur * SR))
    p = 0
    while p < len(out) - 2000:
        b = tone(r.choice([900, 1200, 1500, 1800, 2400]), 0.022) * env(int(0.022 * SR), 0.001, 0.02)
        out[p:p + len(b)] += b
        p += int(r.uniform(0.03, 0.06) * SR)
    return out * gain


def lock(gain=0.4):
    """Target reticle locking on: three rising beeps."""
    return np.concatenate([np.concatenate([tone(f, 0.06) * env(int(0.06 * SR), 0.002, 0.05), np.zeros(int(0.05 * SR))]) for f in (880, 1100, 1480)]) * gain


def heartbeat(gain=0.8):
    a = impact(0.8, 0.25)[:int(0.25 * SR)]
    return np.concatenate([a, np.zeros(int(0.03 * SR)), a * 0.7]) * gain


def sword(seed=1, gain=0.5):
    r = np.random.default_rng(seed)
    d = 0.7
    n = int(d * SR)
    ring = sum(tone(f * r.uniform(0.97, 1.03), d) * np.exp(-np.linspace(0, k, n)) for f, k in ((1250, 7), (2930, 9), (4120, 11), (5710, 14), (7900, 18)))
    return (ring * 0.25 + noise(d, 2500, 12000, seed) * env(n, 0.001, 0.05)) * gain


def swords(n=4, seed=2, gain=0.5):
    r = np.random.default_rng(seed)
    out = np.zeros(int((n * 0.22 + 1) * SR))
    for i in range(n):
        s = sword(seed + i, 1)
        p = int((i * 0.22 + r.uniform(0, 0.08)) * SR)
        out[p:p + len(s)] += s * r.uniform(0.5, 1)
    return out * gain


def hooves(dur=2.0, bpm=150, gain=0.5, seed=6):
    """Gallop: da-da-DUM pattern."""
    r = np.random.default_rng(seed)
    out = np.zeros(int((dur + 0.3) * SR))
    beat = 60 / bpm
    t = 0.0
    while t < dur:
        for off, g in ((0, 0.7), (0.13, 0.8), (0.26, 1)):
            h = (tone(sweep(140, 70, 0.07), 0.07) + noise(0.07, 300, 2500, int(r.integers(1e6))) * 0.6) * env(int(0.07 * SR), 0.001, 0.07)
            p = int((t + off * beat * 2) * SR)
            out[p:p + len(h)] += h[:len(out) - p] * g * r.uniform(0.7, 1)
        t += beat * 2
    return out[:int(dur * SR)] * gain * np.minimum(1, np.linspace(0, 6, int(dur * SR))) * np.minimum(1, np.linspace(6, 0, int(dur * SR)))


def cannon(weight=1.0):
    return reverb(boom(1.2, 1) + np.pad(noise(0.25, 400, 6000, 15) * env(int(0.25 * SR), 0.001, 0.25), (0, int(0.95 * SR))), 2.0, 0.4, dark=1800) * weight


def drum(weight=1.0):
    return reverb(tone(sweep(110, 62, 0.5, 0.3), 0.5) * env(int(0.5 * SR), 0.002, 0.5, curve=3) + noise(0.5, 100, 900, 16) * env(int(0.5 * SR), 0.001, 0.08) * 0.5, 1.4, 0.3, dark=1500) * weight


def drums(n=4, gap=0.5, weight=1.0):
    out = np.zeros(int((n * gap + 2.2) * SR))
    d = drum(weight)
    for i in range(n):
        p = int(i * gap * SR)
        out[p:p + len(d)] += d * (1.0 if i == n - 1 else 0.75)
    return out


def bell(freq=440, gain=0.4, dur=2.5):
    n = int(dur * SR)
    return sum(tone(freq * m, dur) * np.exp(-np.linspace(0, k, n)) * a for m, k, a in ((1, 5, 1), (2.76, 7, 0.5), (5.4, 9, 0.3), (8.93, 12, 0.18))) * gain


def horn(dur=2.2, freq=98, gain=0.5):
    n = int(dur * SR)
    return reverb(band(tone(freq, dur, "saw"), 60, 900) * env(n, 0.35, 0.5, hold=max(0.05, dur - 0.9)), 1.8, 0.35, dark=1500) * gain


def crowd(dur=3.0, gain=0.4, seed=7):
    n = int(dur * SR)
    lfo = 0.6 + 0.4 * np.sin(np.linspace(0, dur * 5, n)) * np.sin(np.linspace(0, dur * 1.7, n) + 1)
    return noise(dur, 250, 1800, seed) * lfo * bell_env(n, 0.35, 1.2) * gain


def thunder(dur=3.5, gain=0.8, seed=8):
    n = int(dur * SR)
    r = np.random.default_rng(seed)
    e = np.exp(-np.linspace(0, 4, n)) * (1 + 0.6 * np.sin(np.linspace(0, 30, n) + r.uniform(0, 6)))
    return noise(dur, 25, 300, seed) * e * gain


def glitch(dur=0.3, seed=5, gain=0.4):
    r = np.random.default_rng(seed)
    n = int(dur * SR)
    s = np.sign(noise(dur, 200, 8000, seed)) * 0.3
    hold = np.repeat(r.uniform(0, 1, n // 400 + 1), 400)[:n]
    return s * (hold > 0.45) * gain


def pop(gain=0.4):
    return tone(sweep(500, 1100, 0.05), 0.05) * env(int(0.05 * SR), 0.002, 0.05) * gain


def ding(freq=1568, gain=0.3):
    return bell(freq, gain, 1.2)


def arrow_fly(gain=0.45):
    return whoosh(0.35, 1500, 11000, gain, 14)


def ink(dur=1.6, gain=0.3):
    return noise(dur, 700, 5000, 17) * bell_env(int(dur * SR), 0.25, 1.0) * gain


def gunshot(weight=1.0):
    return reverb(noise(0.18, 300, 9000, 18) * env(int(0.18 * SR), 0.0005, 0.18, curve=3) + np.pad(impact(0.9, 0.3), (0, 0))[:int(0.18 * SR)], 1.6, 0.35, dark=2500) * weight


def step(surface="concrete", i=0, pitch=1.0):
    return sample(f"footstep-{surface}-00{i % 5}", pitch) * 0.8


def sfx(file="impactwood-medium-000", pitch=1.0, lowpass=None, gain=1.0):
    return sample(file, pitch, lowpass) * gain


RECIPES = {
    k: v
    for k, v in globals().items()
    if callable(v)
    and k
    in (
        "whoosh swish swipe impact bass_hit sub_drop boom riser tick type_hit keys stamp scratch paper shutter camera "
        "bubbles splash sonar blip notify chime sparkle level_up rewind vinyl data lock heartbeat sword swords "
        "hooves cannon drum drums bell horn crowd thunder glitch pop ding arrow_fly ink gunshot step sfx"
    ).split()
}


# ---------------------------------------------------------------- beds (looped ambience and music)
def _pad(freqs, dur, cut=900):
    n = int(dur * SR)
    s = sum(tone(f * d, dur, "saw") for f in freqs for d in (0.997, 1.003))
    return band(s, 40, cut) * env(n, dur * 0.3, dur * 0.3, hold=dur * 0.4, curve=1)


def bed_tile(name, seed=0):
    d = 12.0
    n = int(d * SR)
    x = np.linspace(0, d, n)
    if name == "underwater":
        return norm(noise(d, 30, 260, 21) * (0.7 + 0.3 * np.sin(x * 0.9)) + noise(d, 300, 900, 22) * 0.12 * (0.5 + 0.5 * np.sin(x * 0.5 + 1)), 0.5)
    if name == "surface":
        return norm(noise(d, 200, 3500, 23) * (0.45 + 0.35 * np.sin(x * math.tau / 6) ** 2) + noise(d, 60, 250, 24) * 0.4, 0.45)
    if name == "wind":
        return norm(noise(d, 150, 1200, 25) * (0.5 + 0.5 * np.sin(x * 0.7) * np.sin(x * 0.23 + 2)), 0.4)
    if name == "room":
        return norm(noise(d, 60, 500, 26), 0.12)
    if name == "air":
        return norm(noise(d, 500, 4000, 27), 0.08)
    if name == "rain":
        return norm(noise(d, 1500, 11000, 28) * (0.85 + 0.15 * np.sin(x * 3)) + noise(d, 200, 900, 29) * 0.3, 0.4)
    if name == "night":
        return norm(noise(d, 80, 400, 30) * 0.5 + tone(4300, d) * (np.sin(x * 38) > 0.6) * (np.sin(x * 2.1) > 0) * 0.05, 0.2)
    if name == "street":
        return norm(noise(d, 80, 900, 31) * (0.6 + 0.4 * np.sin(x * 0.4)), 0.25)
    if name == "battle":
        return norm(noise(d, 200, 1600, 32) * (0.6 + 0.4 * np.sin(x * 2.3) * np.sin(x * 0.7)) + noise(d, 40, 160, 33) * 0.5, 0.45)
    if name == "fire":
        return norm(noise(d, 300, 2500, 34) * 0.4 + (np.random.default_rng(35).random(n) > 0.9993) * 3.0, 0.3)
    if name == "projector":
        return norm((np.sin(x * math.tau * 24) > 0.82) * noise(d, 900, 4500, 36) * 0.8 + noise(d, 3000, 9000, 37) * 0.15, 0.3)
    if name == "drone":
        return norm(_pad([55, 82.4, 110], d, 500) + tone(55, d) * 0.5 * (0.8 + 0.2 * np.sin(x * 0.6)), 0.45)
    if name == "pulse":
        out = np.zeros(n)
        t_ = tone(73.4, 0.16) * env(int(0.16 * SR), 0.004, 0.16)
        for i in range(int(d / 0.3)):
            p = int(i * 0.3 * SR)
            out[p:p + len(t_)] += t_[:n - p] * (1 if i % 4 == 0 else 0.55)
        return norm(out + _pad([73.4, 110], d, 400) * 0.5, 0.4)
    if name == "lofi":
        chords = [[220, 261.63, 329.63, 392.0], [174.61, 220.0, 261.63, 329.63], [196.0, 246.94, 293.66, 349.23], [164.81, 196.0, 246.94, 293.66]]
        out = np.concatenate([band(sum(tone(f, d / 4, "tri") for f in ch), 60, 1100) * env(int(d / 4 * SR), 0.12, 0.35, hold=d / 4 - 0.5) for ch in chords])[:n]
        kick = tone(sweep(105, 44, 0.18, 0.4), 0.18) * env(int(0.18 * SR), 0.002, 0.17) * 0.6
        snare = noise(0.11, 900, 4200, 51) * env(int(0.11 * SR), 0.001, 0.1) * 0.28
        for b in range(16):
            p = int(b * 0.75 * SR)
            if p < n:
                seg_ = kick if b % 2 == 0 else snare
                out[p:p + len(seg_)] += seg_[:n - p]
        out += vinyl(d, 0.18)[:n]
        return norm(out, 0.38)
    if name == "synthwave":
        bass_notes = [55.0, 55.0, 65.41, 73.42]
        out = _pad([[110, 164.8, 220], [130.8, 196, 261.6], [146.8, 220, 293.7], [110, 164.8, 220]][0], d, 1300) * 0.35
        for i in range(48):
            p = int(i * 0.25 * SR)
            f = bass_notes[(i // 12) % len(bass_notes)]
            b = band(tone(f, 0.18, "saw"), 40, 650) * env(int(0.18 * SR), 0.004, 0.16) * 0.5
            out[p:p + len(b)] += b[:n - p]
        return norm(out, 0.38)
    if name == "tech":
        arp = [261.63, 329.63, 392.0, 523.25, 392.0, 329.63]
        out = _pad([130.81, 196.0, 261.63], d, 900) * 0.35
        for i in range(48):
            p = int(i * 0.25 * SR)
            g = tone(arp[i % len(arp)], 0.14, "tri") * env(int(0.14 * SR), 0.003, 0.13) * 0.25
            out[p:p + len(g)] += g[:n - p]
        return norm(out, 0.35)
    if name == "mystery":
        notes = [293.66, 349.23, 329.63, 261.63]
        out = _pad([73.42, 110.0, 146.83], d, 550) * 0.5
        for i, f in enumerate(notes):
            p = int(i * 3.0 * SR)
            g = reverb(tone(f, 0.9) * env(int(0.9 * SR), 0.01, 0.88), 1.6, 0.4, dark=2200) * 0.35
            out[p:p + len(g)] += g[:n - p]
        return norm(out, 0.36)
    if name == "cinematic":
        chords = [[110, 164.81, 220, 329.63], [87.31, 130.81, 174.61, 261.63], [98.0, 146.83, 196.0, 293.66], [82.41, 123.47, 164.81, 246.94]]
        out = np.concatenate([_pad(ch, d / 4, 1500) for ch in chords])[:n]
        return norm(reverb(out, 1.5, 0.25, dark=2600)[:n], 0.4)

    moods = dict(
        warm=[[220, 277.2, 329.6], [196, 246.9, 293.7], [174.6, 220, 261.6], [196, 246.9, 293.7]],
        sad=[[220, 261.6, 329.6], [174.6, 220, 261.6], [130.8, 196, 261.6], [196, 246.9, 293.7]],
        tense=[[110, 164.8, 220], [116.5, 174.6, 233.1], [110, 164.8, 220], [103.8, 155.6, 207.7]],
        hopeful=[[261.6, 329.6, 392], [196, 293.7, 392], [220, 261.6, 329.6], [174.6, 261.6, 349.2]],
        epic=[[73.4, 110, 146.8], [87.3, 130.8, 174.6], [65.4, 98, 130.8], [98, 146.8, 196]],
    )
    if name in moods:
        out = np.concatenate([_pad(ch, d / 4, 1400 if name != "epic" else 700) for ch in moods[name]])[:n]
        if name == "epic":
            dr = drum(1.0)
            for b in (0, 1.5, 3, 4.5, 6, 7.5, 9, 10.5, 11.25):
                p = int(b * SR)
                out[p:p + len(dr)] += dr[:n - p] * 0.9
        return norm(out, 0.4)
    raise KeyError(f"unknown bed '{name}'")


BEDS = "underwater surface wind room air rain night street battle fire projector drone pulse warm sad tense hopeful epic lofi synthwave tech mystery cinematic".split()


def _sidechain_envelope(voice_sig, attack_s=0.04, release_s=0.35, thresh=0.05):
    """Smooth asymmetric envelope follower (fast ducking attack, gentle swell release) for pro BGM sidechaining."""
    env_raw = np.abs(voice_sig)
    # downsample to 100 Hz control rate for ultra-fast smooth envelope follower
    hop = max(1, SR // 100)
    ctrl_len = (len(env_raw) + hop - 1) // hop
    padded = np.pad(env_raw, (0, ctrl_len * hop - len(env_raw)))
    peaks = padded.reshape(ctrl_len, hop).max(axis=1)
    att = math.exp(-hop / (SR * max(1e-3, attack_s)))
    rel = math.exp(-hop / (SR * max(1e-3, release_s)))
    ctrl = np.zeros_like(peaks)
    cur = 0.0
    for i, v in enumerate(peaks):
        coef = att if v > cur else rel
        cur = coef * cur + (1 - coef) * v
        ctrl[i] = cur
    # Shift slightly earlier by 20ms for lookahead ducking so voice entrance stays crystal clear
    shift = max(1, int(0.02 / (hop / SR)))
    ctrl = np.concatenate([ctrl[shift:], np.zeros(min(shift, len(ctrl)))])[:len(peaks)]
    full = np.interp(np.arange(len(voice_sig)), np.arange(len(ctrl)) * hop, ctrl)
    return np.clip(full / thresh, 0.0, 1.0)


# ---------------------------------------------------------------- the mix
class Mix:
    def __init__(self, dur, duck_amb=0.68, duck_fx=0.30):
        self.dur = dur
        self.n = int(dur * SR)
        self.fx = np.zeros((self.n, 2))
        self.amb = np.zeros((self.n, 2))
        self.vo = None
        self.log = []
        self.duck_amb = duck_amb
        self.duck_fx = duck_fx

    def _add(self, bus, sig, t, gain=1.0, pan=0.0):
        p = int(t * SR)
        if p >= self.n or len(sig) == 0:
            return
        if p < 0:
            sig = sig[-p:]
            p = 0
        sig = sig[:self.n - p]
        a = (pan + 1) * math.pi / 4
        bus[p:p + len(sig), 0] += sig * gain * math.cos(a) * 1.414
        bus[p:p + len(sig), 1] += sig * gain * math.sin(a) * 1.414

    def play(self, name, t, gain=1.0, pan=0.0, pitch=None, wet=0.0, **kw):
        """One effect at time t. pan -1..1. wet adds room reverb. Extra kwargs go to the recipe."""
        if name not in RECIPES:
            raise KeyError(f"unknown sound '{name}'. Have: {sorted(RECIPES)}")
        if pitch is not None and name in ("sfx", "step"):
            kw["pitch"] = pitch
        s = RECIPES[name](**kw)
        if pitch is not None and name not in ("sfx", "step"):
            idx = np.arange(0, len(s), pitch)
            s = np.interp(idx, np.arange(len(s)), s)
        if wet:
            s = reverb(s, 1.3, wet)
        self._add(self.fx, s, t, gain, pan)
        self.log.append((round(t, 2), name))

    def bed(self, name, t0=0.0, t1=None, gain=1.0, fade=1.0):
        t1 = self.dur if t1 is None else min(t1, self.dur)
        n = int((t1 - t0) * SR)
        if n <= 0:
            return
        if ("bed", name) not in _cache:
            _cache[("bed", name)] = bed_tile(name)
        s = loop_to(_cache[("bed", name)], n, 1.0)
        f = min(int(fade * SR), n // 2)
        if f > 0:
            s[:f] *= np.linspace(0, 1, f)
            s[-f:] *= np.linspace(1, 0, f)
        self._add(self.amb, s, t0, gain)
        self.log.append((round(t0, 2), "bed:" + name))

    def music_file(self, path, t0=0.0, gain=0.25, loop=True, fade_in=1.2, fade_out=2.0, t1=None):
        """User music track with auto-looping, smooth crossfades, fade in/out, and voice sidechain ducking."""
        raw = subprocess.run(
            [ffmpeg(), "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
            capture_output=True,
        ).stdout
        sig = np.frombuffer(raw, np.float32).astype(float)
        if len(sig) == 0:
            return
        t1 = self.dur if t1 is None else min(t1, self.dur)
        target_n = int((t1 - t0) * SR)
        if target_n <= 0:
            return
        s = loop_to(sig, target_n, 1.2) if loop else sig[:target_n].copy()
        fi = min(int(fade_in * SR), len(s) // 2)
        fo = min(int(fade_out * SR), len(s) // 2)
        if fi > 0:
            s[:fi] *= np.linspace(0, 1, fi)
        if fo > 0:
            s[-fo:] *= np.linspace(1, 0, fo)
        self._add(self.amb, s, t0, gain)
        self.log.append((round(t0, 2), "music_file"))

    def voice(self, path, at=0.0, gain_db=0.0, cleanup=True):
        """Load voiceover track with optional 80Hz high-pass rumble cleanup."""
        af = ["-af", "highpass=f=80"] if cleanup else []
        raw = subprocess.run(
            [ffmpeg(), "-v", "error", "-i", str(path), *af, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
            capture_output=True,
        ).stdout
        v = norm(np.frombuffer(raw, np.float32).astype(float), 0.8) * 10 ** (gain_db / 20)
        self.vo = np.zeros(self.n)
        p = int(at * SR)
        v = v[:self.n - p]
        self.vo[p:p + len(v)] = v

    def master(self):
        fx, amb = self.fx.copy(), self.amb.copy()
        if self.vo is not None:
            k = _sidechain_envelope(self.vo)[:, None]
            amb *= 1 - self.duck_amb * k
            fx *= 1 - self.duck_fx * k
            out = fx * 0.55 + amb * 0.5 + self.vo[:, None]
        else:
            out = fx * 0.8 + amb * 0.7
        pk = np.abs(out).max() + 1e-9
        return out * min(1.0, 0.89 / pk) if pk > 0.89 else out

    def export(self, path):
        o = (np.clip(self.master(), -1, 1) * 32767).astype("<i2")
        with wave.open(str(path), "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(o.tobytes())
        return path

    def report(self):
        """Numbers to state honestly in the delivery note (the model cannot listen)."""
        def db(x):
            return 20 * math.log10(max(1e-9, float(np.sqrt(np.mean(np.square(x))))))

        m = self.master()
        mono = m.mean(1)
        F = np.abs(np.fft.rfft(mono[:min(len(mono), SR * 60)]))
        f = np.fft.rfftfreq(min(len(mono), SR * 60), 1 / SR)
        cen = float((F * f).sum() / (F.sum() + 1e-9))
        return (
            f"audio: {self.dur:.1f}s | effects {len([l for l in self.log if not l[1].startswith('bed:') and l[1] != 'music_file'])} | "
            f"beds {len([l for l in self.log if l[1].startswith('bed:') or l[1] == 'music_file'])} | "
            f"voice {'yes' if self.vo is not None else 'no'} | master RMS {db(m):.1f} dBFS, peak {20 * math.log10(np.abs(m).max() + 1e-9):.1f} dBFS, "
            f"fx RMS {db(self.fx):.1f}, beds RMS {db(self.amb):.1f}, spectral centroid {cen:.0f} Hz"
        )
