"""Write the film's music and sound effects as WAV files in public/audio.

Everything is synthesised here from sine waves and noise with a fixed seed, so the
sound is our own work and the same on every run. Needs numpy and scipy.

    python3 scripts/make_audio.py

Music: an ambient pad and a soft plucked pulse in F major at 100 BPM, 60 seconds,
levelled to -19 LUFS (ITU-R BS.1770). Its sections follow the scene starts in
src/Root.tsx. Effects are peak-limited below the music's own peak.
"""

from pathlib import Path

import numpy as np
from scipy.signal import butter, fftconvolve, lfilter, sosfilt

SR = 48_000
OUT = Path(__file__).resolve().parent.parent / "public" / "audio"
rng = np.random.default_rng(7)

BEAT = 0.6  # 100 BPM
EIGHTH = BEAT / 2
LENGTH = 60.5  # the film is 60.0 s; Root cuts the rest


def hz(midi: float) -> float:
    return 440.0 * 2 ** ((midi - 69) / 12)


def seconds(n: float) -> np.ndarray:
    return np.arange(int(n * SR)) / SR


def lowpass(x: np.ndarray, cutoff: float, order: int = 2) -> np.ndarray:
    return sosfilt(butter(order, cutoff, "low", fs=SR, output="sos"), x, axis=-1)


def highpass(x: np.ndarray, cutoff: float, order: int = 2) -> np.ndarray:
    return sosfilt(butter(order, cutoff, "high", fs=SR, output="sos"), x, axis=-1)


def bandpass(x: np.ndarray, low: float, high: float) -> np.ndarray:
    return sosfilt(butter(2, [low, high], "band", fs=SR, output="sos"), x, axis=-1)


def place(track: np.ndarray, sound: np.ndarray, at: float) -> None:
    """Add a stereo sound into a stereo track at a time in seconds."""
    start = int(at * SR)
    end = min(track.shape[1], start + sound.shape[1])
    if end > start:
        track[:, start:end] += sound[:, : end - start]


def stereo(mono: np.ndarray, pan: float = 0.0) -> np.ndarray:
    """Equal-power pan, -1 left to 1 right."""
    angle = (pan + 1) * np.pi / 4
    return np.stack([mono * np.cos(angle), mono * np.sin(angle)])


def reverb(x: np.ndarray, length: float = 2.8, mix: float = 0.3, tone: float = 5000) -> np.ndarray:
    t = seconds(length)
    tail = np.exp(-t / (length / 6.5))
    ir = np.stack([rng.standard_normal(t.size) * tail, rng.standard_normal(t.size) * tail])
    ir = lowpass(ir, tone) / np.sqrt(np.sum(ir**2) / 2)
    wet = np.stack([fftconvolve(x[c], ir[c])[: x.shape[1]] for c in range(2)])
    return x * (1 - mix) + wet * mix * 0.5


# ---------------------------------------------------------------- loudness (BS.1770)

def lufs(x: np.ndarray) -> float:
    """Integrated loudness of a stereo signal, with the standard gates."""
    shelf = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285],
                    [1.0, -1.69065929318241, 0.73248077421585], x, axis=-1)
    weighted = lfilter([1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621], shelf, axis=-1)
    block, hop = int(0.4 * SR), int(0.1 * SR)
    powers = np.array([
        np.sum(np.mean(weighted[:, i:i + block] ** 2, axis=1))
        for i in range(0, weighted.shape[1] - block, hop)
    ])
    loud = -0.691 + 10 * np.log10(powers + 1e-12)
    gated = powers[loud > -70]
    relative = -0.691 + 10 * np.log10(np.mean(gated)) - 10
    final = powers[(loud > -70) & (loud > relative)]
    return float(-0.691 + 10 * np.log10(np.mean(final)))


# ---------------------------------------------------------------- music

# Chords in F major, voiced for the pad. The pulse plays the same notes an octave up.
CHORDS = {
    "Fmaj7": [53, 57, 60, 64],
    "Am7": [52, 55, 57, 60],
    "Dm9": [50, 53, 57, 60, 64],
    "Bbmaj7": [50, 53, 57, 58],
    "Gm7": [50, 53, 55, 58],
    "Csus": [48, 53, 55, 60],
    "Fmaj9": [53, 57, 60, 64, 67],
}
ROOT = {"Fmaj7": 41, "Am7": 45, "Dm9": 38, "Bbmaj7": 46, "Gm7": 43, "Csus": 36, "Fmaj9": 41}

# (start in seconds, chord). Times sit on the eighth-note grid near each scene start:
# Launch 5.6, Reveal 9.4, RunLines 12.6, ModelReads 17.2, CodeChecks 22.0, Injection 26.0,
# Caught 30.0, Results 34.2, Learns 38.8, Rerun 43.8, Audit 47.0, Search 51.0, EndCard 54.2.
PROGRESSION = [
    (0.0, "Fmaj7"), (2.4, "Am7"), (4.8, "Dm9"), (7.2, "Bbmaj7"),
    (9.6, "Fmaj7"), (12.0, "Am7"), (14.4, "Dm9"), (16.8, "Bbmaj7"),
    (19.2, "Fmaj7"), (21.6, "Am7"), (24.0, "Bbmaj7"),
    (26.1, "Gm7"), (28.5, "Dm9"), (30.0, "Bbmaj7"), (32.1, "Csus"),
    (34.2, "Fmaj7"), (36.6, "Am7"), (39.0, "Dm9"), (41.4, "Bbmaj7"),
    (43.8, "Fmaj7"), (46.2, "Am7"), (48.6, "Gm7"), (51.0, "Bbmaj7"), (52.8, "Csus"),
    (54.3, "Fmaj9"),
]

# Sections: when the pulse plays, how bright the pad is, and whether the soft kick runs.
PULSE_ON, TENSE, FULL, RESOLVE = 9.6, 26.1, 34.2, 54.3


def chord_at(time: float) -> str:
    return [name for start, name in PROGRESSION if start <= time][-1]


def brightness(time: float) -> float:
    if time < PULSE_ON:
        return 900 + 900 * time / PULSE_ON
    if TENSE <= time < FULL:
        return 1300
    if time >= RESOLVE:
        return 2600
    return 2200 if time < TENSE else 2900


def pad() -> np.ndarray:
    track = np.zeros((2, int(LENGTH * SR)))
    for i, (start, name) in enumerate(PROGRESSION):
        end = PROGRESSION[i + 1][0] if i + 1 < len(PROGRESSION) else LENGTH
        hold = end - start
        release = 1.6 if i + 1 < len(PROGRESSION) else 0.1
        t = seconds(hold + release)
        envelope = np.minimum(1, t / 0.9) * np.clip((hold + release - t) / release, 0, 1)
        voice = np.zeros((2, t.size))
        for note in CHORDS[name]:
            for side, cents in ((-0.7, -7), (0.7, 6), (0.0, 0)):
                f = hz(note + cents / 100)
                phase = rng.uniform(0, 2 * np.pi)
                wave = sum(np.sin(2 * np.pi * f * n * t + phase * n) / n**2 for n in range(1, 7))
                wobble = 1 + 0.08 * np.sin(2 * np.pi * 0.17 * t + phase)
                voice += stereo(wave * wobble, side)
        voice = lowpass(voice * envelope, brightness(start))
        place(track, voice, start)
    return track


def pluck(f: float, velocity: float) -> np.ndarray:
    t = seconds(0.9)
    envelope = (1 - np.exp(-t / 0.002)) * np.exp(-t / 0.2)
    wave = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t) + 0.1 * np.sin(6 * np.pi * f * t)
    return lowpass(wave * envelope * velocity, 4200)


def pulse() -> np.ndarray:
    track = np.zeros((2, int(LENGTH * SR)))
    pattern = [0, 2, 1, 3, 2, 1, 3, 2]
    step = 0
    time = PULSE_ON
    while time < RESOLVE + 2.4:
        notes = [n + 12 for n in CHORDS[chord_at(time)]][:4]
        accent = 1.0 if step % 2 == 0 else 0.72
        if time >= RESOLVE:
            # A last rising arpeggio, then the pad rings alone.
            k = int(round((time - RESOLVE) / EIGHTH))
            if k < 5:
                note = sorted(n + 12 for n in CHORDS["Fmaj9"])[k]
                place(track, stereo(pluck(hz(note), 0.8 - 0.1 * k), 0.3 * (-1) ** k), time)
        elif TENSE <= time < FULL:
            if step % 2 == 0:
                note = notes[pattern[step % 8] % 2 * 2]
                place(track, stereo(pluck(hz(note), 0.6), 0.25 * (-1) ** (step // 2)), time)
        else:
            note = notes[pattern[step % 8] % len(notes)]
            velocity = accent * (0.75 if time < FULL else 0.9) * rng.uniform(0.9, 1.05)
            place(track, stereo(pluck(hz(note), velocity), 0.3 * (-1) ** step), time)
        step += 1
        time = round(time + EIGHTH, 6)
    # Ping-pong echo on a dotted eighth.
    delay = int(BEAT * 0.75 * SR)
    echo = np.zeros_like(track)
    source = track.copy()
    for gain in (0.32, 0.16, 0.08):
        source = np.roll(source[::-1], delay, axis=1)  # swap sides and delay
        source[:, :delay] = 0
        echo += source * gain
    return lowpass(track + lowpass(echo, 2600), 5000)


def sub() -> np.ndarray:
    track = np.zeros((2, int(LENGTH * SR)))
    for i, (start, name) in enumerate(PROGRESSION):
        if start < 4.8:
            continue
        end = PROGRESSION[i + 1][0] if i + 1 < len(PROGRESSION) else LENGTH
        t = seconds(end - start + 0.3)
        envelope = np.minimum(1, t / 0.25) * np.clip((end - start + 0.3 - t) / 0.3, 0, 1)
        f = hz(ROOT[name])
        wave = np.sin(2 * np.pi * f * t) + 0.15 * np.sin(4 * np.pi * f * t)
        place(track, stereo(wave * envelope), start)
    return track


def kick() -> np.ndarray:
    track = np.zeros((2, int(LENGTH * SR)))
    t = seconds(0.4)
    sweep = 2 * np.pi * np.cumsum(45 + 80 * np.exp(-t / 0.03)) / SR
    hit = np.sin(sweep) * np.exp(-t / 0.16)
    beat = FULL
    while beat < RESOLVE - 0.01:
        place(track, stereo(hit), beat)
        beat = round(beat + BEAT, 6)
    return track


def pump(length: int) -> np.ndarray:
    """A gentle duck on every beat of the full section, so the pad breathes with the kick."""
    t = np.arange(length) / SR
    since = np.mod(t - FULL, BEAT)
    gain = 1 - 0.22 * np.exp(-since / 0.14)
    return np.where((t >= FULL) & (t < RESOLVE), gain, 1.0)


def music() -> np.ndarray:
    mix = 0.5 * pad() + 0.3 * pulse()
    length = mix.shape[1]
    mix = reverb(mix, mix=0.42) * pump(length)
    mix += 0.34 * sub() * pump(length) + 0.42 * kick()
    mix = highpass(mix, 30)
    return mix


# ---------------------------------------------------------------- effects

def click() -> np.ndarray:
    t = seconds(0.09)
    snap = highpass(rng.standard_normal(t.size), 2500) * np.exp(-t / 0.0015)
    body = np.sin(2 * np.pi * 1900 * t) * np.exp(-t / 0.006)
    thock = np.sin(2 * np.pi * 210 * t) * np.exp(-t / 0.018)
    return stereo(0.6 * snap + 0.5 * body + 0.7 * thock)


def tick(pitch: float) -> np.ndarray:
    t = seconds(0.05)
    snap = bandpass(rng.standard_normal(t.size), 2500, 7000) * np.exp(-t / 0.0012)
    ring = np.sin(2 * np.pi * pitch * t) * np.exp(-t / 0.005)
    return stereo(0.7 * snap + 0.5 * ring, rng.uniform(-0.2, 0.2))


def bit(pitch: float) -> np.ndarray:
    t = seconds(0.06)
    return stereo(np.sin(2 * np.pi * pitch * t) * (1 - np.exp(-t / 0.001)) * np.exp(-t / 0.012),
                  rng.uniform(-0.3, 0.3))


def whoosh(rising: bool) -> np.ndarray:
    t = seconds(0.7)
    shape = np.sin(np.pi * np.clip(t / 0.7, 0, 1)) ** 2
    if rising:
        shape = shape * np.clip(t / 0.45, 0, 1)
    noise = rng.standard_normal(t.size)
    # A one-pole low-pass whose cutoff sweeps up then down.
    cutoff = 400 + 3200 * np.sin(np.pi * np.clip(t / 0.7, 0, 1))
    alpha = 1 - np.exp(-2 * np.pi * cutoff / SR)
    out = np.empty_like(noise)
    y = 0.0
    for i, (x, a) in enumerate(zip(noise, alpha)):
        y += a * (x - y)
        out[i] = y
    out = highpass(out * shape, 180)
    pan = np.linspace(-0.6, 0.6, t.size) * (1 if rising else -1)
    angle = (pan + 1) * np.pi / 4
    return np.stack([out * np.cos(angle), out * np.sin(angle)])


def bell(f: float, decay: float = 0.6) -> np.ndarray:
    t = seconds(decay * 5)
    envelope = (1 - np.exp(-t / 0.002)) * np.exp(-t / decay)
    return (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / 0.2)
            + 0.12 * np.sin(2 * np.pi * 3.01 * f * t) * np.exp(-t / 0.1)) * envelope


def chime() -> np.ndarray:
    out = np.zeros((2, int(1.8 * SR)))
    place(out, stereo(bell(hz(84)), -0.2), 0)  # C6
    place(out, stereo(bell(hz(89)), 0.2), 0.075)  # F6
    return reverb(out, length=1.6, mix=0.3, tone=7000)


def pop() -> np.ndarray:
    t = seconds(0.12)
    f = 380 + 600 * np.exp(-t / 0.012)
    wave = np.sin(2 * np.pi * np.cumsum(f) / SR) * (1 - np.exp(-t / 0.001)) * np.exp(-t / 0.03)
    return stereo(wave)


def thud() -> np.ndarray:
    t = seconds(0.7)
    f = 42 + 60 * np.exp(-t / 0.05)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.22)
    hit = lowpass(rng.standard_normal(t.size), 900) * np.exp(-t / 0.02)
    low = lowpass(np.sin(2 * np.pi * hz(37) * t) + np.sin(2 * np.pi * hz(38) * t), 400) * np.exp(-t / 0.3)
    return reverb(stereo(body + 0.5 * hit + 0.25 * low), length=1.2, mix=0.2, tone=2000)


def blip() -> np.ndarray:
    out = np.zeros((2, int(0.4 * SR)))
    for at, note in ((0.0, 76), (0.09, 72)):  # E5 down to C5
        t = seconds(0.08)
        f = hz(note)
        wave = sum(np.sin(2 * np.pi * f * n * t) / n for n in (1, 3, 5))
        envelope = (1 - np.exp(-t / 0.002)) * np.exp(-t / 0.035)
        place(out, stereo(lowpass(wave * envelope, 3000)), at)
    return out


def swell() -> np.ndarray:
    """The app opening: a rising chord and air, cut at the top as the window lands."""
    length = 1.6
    t = seconds(length)
    rise = np.clip(t / 1.5, 0, 1) ** 2.4 * np.clip((length - t) / 0.08, 0, 1)
    tone = sum(np.sin(2 * np.pi * hz(n) * t + k) for k, n in enumerate([65, 69, 72, 76, 77, 81]))
    air = highpass(rng.standard_normal(t.size), 3000) * 0.4
    sweep = lowpass(tone + air, 6000)
    return reverb(stereo(sweep * rise), length=1.4, mix=0.25)


def sting() -> np.ndarray:
    """The end card: a bright F major hit, a soft low boom and a long shimmer."""
    out = np.zeros((2, int(4.0 * SR)))
    for k, note in enumerate([65, 69, 72, 76, 79, 84]):
        place(out, stereo(bell(hz(note), decay=0.9) * (1 - k * 0.08), (-1) ** k * 0.35), k * 0.012)
    t = seconds(1.5)
    boom = np.sin(2 * np.pi * np.cumsum(38 + 40 * np.exp(-t / 0.06)) / SR) * np.exp(-t / 0.4)
    place(out, stereo(boom * 1.2), 0)
    return reverb(out, length=3.0, mix=0.4, tone=8000)


# ---------------------------------------------------------------- write

def write(name: str, x: np.ndarray, peak: float) -> None:
    x = x / np.max(np.abs(x)) * peak
    data = (np.clip(x, -1, 1) * 32767).astype("<i2").T
    path = OUT / f"{name}.wav"
    with path.open("wb") as f:
        size = data.nbytes
        f.write(b"RIFF" + (36 + size).to_bytes(4, "little") + b"WAVEfmt ")
        f.write((16).to_bytes(4, "little") + (1).to_bytes(2, "little") + (2).to_bytes(2, "little"))
        f.write(SR.to_bytes(4, "little") + (SR * 4).to_bytes(4, "little"))
        f.write((4).to_bytes(2, "little") + (16).to_bytes(2, "little") + b"data")
        f.write(size.to_bytes(4, "little") + data.tobytes())


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    track = music()
    gain = 10 ** ((-19.0 - lufs(track)) / 20)
    track *= gain
    music_peak = float(np.max(np.abs(track)))
    write("music", track, music_peak)
    print(f"music: {lufs(track):.1f} LUFS, peak {20 * np.log10(music_peak):.1f} dBFS")

    # Every effect peaks below the music's own peak; scenes only turn them down from here.
    limit = music_peak * 0.9
    effects = {
        "click": click(), "pop": pop(), "chime": chime(), "thud": thud(), "blip": blip(),
        "swell": swell(), "sting": sting(), "whoosh": whoosh(True), "whoosh2": whoosh(False),
    }
    for k, pitch in enumerate((2600, 3000, 3400)):
        effects[f"tick{k + 1}"] = tick(pitch)
    for k, pitch in enumerate((2093, 2637, 3136)):
        effects[f"bit{k + 1}"] = bit(pitch)
    for name, sound in effects.items():
        write(name, sound, limit)
    print(f"{len(effects)} effects, each peaking at {20 * np.log10(limit):.1f} dBFS")


if __name__ == "__main__":
    main()
