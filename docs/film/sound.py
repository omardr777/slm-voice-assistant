"""Step 3 of the film: voices + music + sounds -> build/sound.wav, then joined with build/picture.mp4 -> mohammeds-trip.mp4

    .venv/bin/python docs/film/sound.py      (Windows: .venv/Scripts/python)
Every sound is placed from the same word times as the picture. Music and recordings are downloaded once (credits: CREDITS.md).
"""
import json
import subprocess
import sys
import urllib.request
from pathlib import Path

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

D = Path(__file__).resolve().parent
B, SR = D / "build", 48000
FILES = {"music": "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Airport%20Lounge.mp3",
         "street": "https://bigsoundbank.com/UPLOAD/mp3/0608.mp3",
         "pass": "https://bigsoundbank.com/UPLOAD/mp3/1800.mp3",
         "air": "https://bigsoundbank.com/UPLOAD/mp3/1801.mp3"}
TL = json.loads((B / "timeline.js").read_text(encoding="utf-8").removeprefix("window.TL="))
MUSIC = .4  # music volume in both parts: 1 = the first version, .4 = 40% (chosen by Omar), 0 = none
S = {s["shot"]: s for s in TL["shots"]}
rng = np.random.default_rng(4)
mix = np.zeros((int((TL["length"] + .5) * SR), 2))


def at(shot):
    return S[shot]["start"]


def word(shot, i):
    return S[shot]["start"] + S[shot]["words"][i][1]


def load(path, seconds=None):
    cmd = ["ffmpeg", "-v", "error", "-i", str(path), *(["-t", str(seconds)] if seconds else []), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(float)


def fetch(name, seconds=None):
    path = B / "src" / f"{name}.mp3"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(urllib.request.Request(FILES[name], headers={"User-Agent": "Mozilla/5.0"})) as r:
            path.write_bytes(r.read())
    return load(path, seconds)


def add(x, t, gain=1.0, pan=0.0):
    x = np.asarray(x, float)
    if x.ndim == 1:
        x = np.column_stack([x * np.sqrt((1 - pan) / 2), x * np.sqrt((1 + pan) / 2)]) * 1.2
    i = int(round(t * SR))
    if i < 0:
        x, i = x[-i:], 0
    x = x[:len(mix) - i]
    mix[i:i + len(x)] += gain * x


def T(seconds):
    return np.arange(int(seconds * SR)) / SR


def band(x, lo=None, hi=None, order=2):
    if lo:
        x = sosfilt(butter(order, lo, "high", fs=SR, output="sos"), x, axis=0)
    return sosfilt(butter(order, hi, "low", fs=SR, output="sos"), x, axis=0) if hi else x


def pluck(f, seconds=.9, bright=.35):
    t = T(seconds)
    return (np.sin(2 * np.pi * f * t) * np.exp(-5 * t) + bright * np.sin(4 * np.pi * f * t) * np.exp(-9 * t) + .12 * np.sin(2 * np.pi * 5.4 * f * t) * np.exp(-22 * t)) * np.clip(t / .003, 0, 1)


def thud(f=52, seconds=.6, snap=.4):
    t = T(seconds)
    return np.sin(2 * np.pi * (f * t + 90 * (1 - np.exp(-28 * t)) / 28)) * np.exp(-8 * t) + snap * band(rng.normal(size=t.size), 700, 5200) * np.exp(-70 * t)


def click(f=2400, level=1.0):
    t = T(.05)
    return level * (band(rng.normal(size=t.size), f * .6, f * 1.6) * np.exp(-190 * t) * 1.6 + .3 * np.sin(2 * np.pi * f * .4 * t) * np.exp(-130 * t))


def air(seconds, peak=.6, lo=300, hi=2600):
    t = np.linspace(0, 1, int(seconds * SR))
    return band(rng.normal(size=t.size), lo, hi) * np.where(t < peak, (t / peak) ** 2.4, ((1 - t) / (1 - peak)) ** 1.8)


def cricket():
    t = T(.42)
    gate = np.clip(np.sin(2 * np.pi * 27 * t) * 3, 0, 1) * np.sin(np.pi * t / .42) ** .5
    return .5 * (np.sin(2 * np.pi * 4300 * t) + .4 * np.sin(2 * np.pi * 4460 * t)) * gate


def room(x, wet=.12, seconds=.5):
    t = T(seconds)
    ir = np.column_stack([band(rng.normal(size=t.size), 250, 5000) * np.exp(-11 * t) for _ in range(2)])
    ir /= np.sqrt((ir ** 2).sum(0))
    return np.column_stack([np.pad(x, (0, len(t))) + wet * fftconvolve(np.pad(x, (0, len(t))), ir[:, c])[:len(x) + len(t)] for c in range(2)])


def fade(x, a=.01, b=.01):
    n = len(x)
    t = np.arange(n) / SR
    return x * (np.clip(t / a, 0, 1) * np.clip((n / SR - t) / b, 0, 1))[:, None]


def master(x, seconds, name, fade_out):
    """Writes build/<name>.wav at the same loudness for both parts."""
    x = x[:int(seconds * SR)]
    (B / f"{name}.raw").write_bytes(fade(x / max(1, np.abs(x).max() / .97), .005, fade_out).astype(np.float32).tobytes())
    raw = ["-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(B / f"{name}.raw")]
    log = subprocess.run(["ffmpeg", "-hide_banner", *raw, "-af", "loudnorm=print_format=json", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    loud = float(json.loads(log[log.rindex("{"):log.rindex("}") + 1])["input_i"])
    subprocess.run(["ffmpeg", "-v", "error", "-y", *raw, "-af", f"volume={-16 - loud}dB,alimiter=limit=0.7:attack=2:release=60:level=disabled",
                    str(B / f"{name}.wav")], check=True)
    print(f"{name}.wav ready")


def main(join=True):
    global mix
    theft, flip = at("theft") + .2, at("joke") + .3
    hit = word("cancelled", 1) - .28  # just after "Done."

    # voices, all at the same loudness
    speech = np.zeros(len(mix))
    for name, s in S.items():
        if not s["sub"]:
            continue
        v = band(load(B / f"voice/{name}.wav").mean(1), 70)
        loud = np.sqrt(np.mean(v[np.abs(v) > .02] ** 2))
        v *= .13 / loud
        add(room(v, {"ask": .2, "filled": .2, "slots": .1, "cancelled": .1}.get(name, .05)), s["start"] + s["before"])
        i = int((s["start"] + s["before"]) * SR)
        speech[i:i + len(v)] += np.abs(v)
    talk = np.clip(fftconvolve(speech, np.ones(SR // 4) / (SR // 4))[:len(mix)] / .05, 0, 1)

    # music: open in the street, small and far away in the cafe, open again with the relief, dead stop at the joke
    song = fetch("music", 75)
    song /= np.sqrt(np.mean(song ** 2))
    bar = 4 * 60 / 129
    bed = np.zeros_like(mix)

    def play(start, end, source, gain, hi=None, a=.02, b=.03):
        x = fade(song[int(source * SR):int((source + end - start) * SR)].copy(), a, b)
        x = band(x, 260, hi) if hi else x
        i = int(start * SR)
        bed[i:i + len(x)] += gain * x

    play(0, theft, 0, .06, a=.3)
    play(at("cafe") + .45, at("cancelled"), 8 * bar, .04, hi=1300, a=1.2, b=.4)
    play(at("relief") + .1, flip, 16 * bar, .068, a=.5, b=.012)
    mix += MUSIC * bed * (1 - .62 * talk)[:, None]

    street = fetch("street", 40)[20 * SR:]
    street = fade(street[:int(theft * SR)] / np.sqrt(np.mean(street ** 2)), .6, .05)
    add(street, 0, .02)

    # the street and the theft
    for i, (k, f) in enumerate(((7, 587.3), (9, 740), (12, 880))):
        add(pluck(f), word("street", k) - .06, .10, -.1 + .3 * i)
        add(air(.35, .7), word("street", k) - .3, .025)
    swoosh = fetch("pass")
    peak = np.argmax(np.convolve(np.abs(swoosh).mean(1), np.ones(2000), "same")) / SR
    add(swoosh / np.abs(swoosh).max(), theft - peak, .55)
    add(thud(46, 1.0, .6), theft, .5)
    t = T(at("cafe") - theft)
    add((np.sin(2 * np.pi * 55 * t) + .7 * np.sin(2 * np.pi * 58.3 * t)) * np.clip(t / .15, 0, 1) * np.clip((t[-1] - t) / .5, 0, 1), theft, .05)
    n = 0
    while at("shock") + .76 + n * .86 < at("cafe") - .5:
        for d, g in ((0, .3), (.2, .18)):
            add(thud(50, .3, .02), at("shock") + .76 + n * .86 + d, g)
        n += 1
    for i in range(3):
        add(pluck((523, 440, 349)[i], .5, .1), word("shock", -1) - .12 + .16 * i, .07, (-.5, .5, -.4)[i])

    # the cafe: lamp, laptop, password, microphone
    c = at("cafe")
    for d in (.22, .33, .42):
        add(click(1500), c + d, .16, -.4)
    add(air(.5, .6, 200, 1200), c + .6, .05, -.2)
    add(click(700), c + 1.12, .12, -.2)
    for i in range(8):
        add(click(2000 + 250 * (i % 3)), c + 1.38 + i * .055, .07 + .02 * (i % 2), .1)
    add(pluck(659.3, .7), c + 1.98, .07, .2)
    tap = c + 2.95
    add(click(1800), tap, .2, .2)
    add(pluck(784, 1.1), tap + .05, .10, .2)
    add(pluck(1174.7, 1.2), tap + .17, .10, .3)
    add(air(.7, .75, 300, 1800), at("slots") - .5, .07)

    # the two questions, the answers, the card
    for q in (word("slots", 2), word("slots", 8)):
        add(pluck(880, .35, .1), q - .12, .05, .3)
    lands = [word("filled", 1) + .42] + [word("filled", i) + .42 for i in (5, 6, 7, 8)]
    for i, (l, f) in enumerate(zip(lands, (587.3, 659.3, 740, 880, 987.8))):
        add(air(.4, .85, 500, 3000), l - .38, .035, -.2 + .1 * i)
        add(pluck(f, .8), l, .11, .3)
        add(click(1300), l, .06, .3)
    for f in (587.3, 740, 880, 1174.7):
        add(pluck(f, 1.3), lands[-1] + .16, .055, .1)
    card = fetch("air")
    peak = np.argmax(np.convolve(np.abs(card).mean(1), np.ones(2000), "same")) / SR
    add(card / np.abs(card).max(), at("cancelled") - peak, .22)
    add(thud(58, .8, 1.3), hit, .6)
    add(band(rng.normal(size=int(.25 * SR)), 1500, 7000) * np.exp(-26 * T(.25)), hit + .004, .10)
    add(air(.5, .8, 200, 1500), at("relief") - .4, .08)

    # relief, the new phone, and silence for the joke
    p = at("phone")
    for i, f in enumerate((660, 784, 988)):
        add(pluck(f, .3, .05), p + .75 + .16 * i, .07, -.4 + .15 * i)
    add(pluck(494, .5, .1), p + 1.4, .07, .3)  # the question mark
    n = word("phone", -1) - .32
    for i, f in enumerate((880, 1108.7, 1318.5, 1760)):
        add(pluck(f, 1.2), n + .07 * i, .06, .3)
    add(pluck(2093, .5, .5), n + .42, .035, .5)
    add(air(.3, .7, 500, 3500), flip - .12, .09, .3)
    add(thud(62, .6, .9), flip + .13, .38, .15)
    land = flip + .1 + (5.1 + np.sqrt(5.1 ** 2 + 44 * 4.2)) / 22
    for d, g in ((0, .24), (.285, .09)):
        add(click(1700), land + d, g, .5)
        add(pluck(415, .25, .2), land + d, g * .5, .5)
    end = word("joke", -1)
    for d in (.75, 1.5):
        add(cricket(), end + d, .07, .55)

    master(mix, TL["length"], "sound", .05)
    if join and (B / "picture.mp4").exists():
        film = D / "mohammeds-trip.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(B / "picture.mp4"), "-i", str(B / "sound.wav"), "-c:a", "aac", "-b:a", "192k",
                        "-vf", "hqdn3d=2:2:6:6", "-c:v", "libx264", "-preset", "slow", "-crf", "24", "-x264-params", "aq-mode=3", "-pix_fmt", "yuv420p",
                        "-movflags", "+faststart", "-shortest", str(film)], check=True)
        print(film.name, f"{film.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main(join="sound-only" not in sys.argv)  # sound-only: don't touch mohammeds-trip.mp4
