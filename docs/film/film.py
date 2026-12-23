"""Draft film: the stills in keyframes/ + free Kokoro voices, sounds and subtitles -> mohammeds-trip-draft.mp4

First draw the stills (node shot.mjs N=64), then from the repo root:
    .venv/Scripts/python docs/film/film.py        (macOS/Linux: .venv/bin/python)
Shot lengths follow the voice, so editing a line re-times the film.
"""
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf
from kokoro import KPipeline

D = Path(__file__).resolve().parent
B = D / "build"
SR, FPS = 24000, 30
N, M, A = "af_heart", "am_michael", "af_bella"  # narrator, Mohammed, assistant

# shot, voice, spoken text, subtitle ("|" = new line), seconds before the line, seconds after it, camera push
SHOTS = [
    ("city", None, "", "", 3.4, 0, .05),
    ("meet", N, "This is Mohammed. He's traveling light: his phone, his passport, and his only bank card.",
     "This is Mohammed. He’s traveling light:|his phone, his passport, and his only bank card.", .6, .6, .04),
    ("theft", None, "", "", 1.7, 0, .10),
    ("shock", N, "In a split second, everything he needed was gone.", "In a split second, everything he needed was gone.", .8, .8, .06),
    ("cafe", None, "", "", 3.0, 0, .05),
    ("ask", M, "Cancel my card. Right now!", "“Cancel my card. Right now!”", .4, .5, .04),
    ("slots", A, "Is it credit or debit, and what are the last four digits?",
     "“Is it credit or debit, and what are the last four digits?”", .5, .4, .03),
    ("filled", M, "My debit card, ending in seven four one zero.", "“My debit card, ending in 7410.”", .3, .6, .03),
    ("cancelled", A, "Done. Your debit card ending in seven four one zero has been cancelled.",
     "“Done. Your debit card ending in 7410 has been cancelled.”", .7, .8, .05),
    ("relief", None, "", "", 3.0, 0, .04),
    ("phone", N, "There was just one thing Mohammed forgot. He needs a new phone...",
     "There was just one thing Mohammed forgot.|He needs a new phone…", .4, .5, .04),
    ("joke", N, "and he just cancelled his only card.", "…and he just cancelled his only card.", 1.2, 2.2, .06),
]


def tone(freqs, seconds, attack, release, level):
    t = np.arange(int(seconds * SR)) / SR
    wave = sum(np.sin(2 * np.pi * f * t) + .3 * np.sin(4 * np.pi * f * t) for f in freqs) / len(freqs)
    return level * wave * np.clip(t / attack, 0, 1) * np.clip((seconds - t) / release, 0, 1)


def swoosh(seconds=1.1):
    t = np.linspace(0, 1, int(seconds * SR))
    noise = np.convolve(np.random.default_rng(1).normal(size=t.size), np.ones(9) / 9, "same")
    return .9 * noise * np.exp(-((t - .35) / .16) ** 2)


def stamp():
    t = np.arange(int(.35 * SR)) / SR
    return .8 * np.sin(2 * np.pi * (60 + 90 * np.exp(-t * 40)) * t) * np.exp(-t * 14)


def main():
    B.mkdir(exist_ok=True)
    pipe, voices, lengths = KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M"), {}, {}
    for shot, voice, text, _, before, after, _ in SHOTS:
        audio = np.concatenate([np.asarray(r.audio) for r in pipe(text, voice=voice)]) if text else np.zeros(0)
        voices[shot] = audio
        lengths[shot] = round((before + len(audio) / SR + after) * FPS) / FPS

    start, clock = {}, 0.0
    for shot, *_ in SHOTS:
        start[shot], clock = clock, clock + lengths[shot]
    mix = np.zeros(int(clock * SR) + SR)

    def add(sound, at):
        i = int(at * SR)
        mix[i:i + len(sound)] += sound[:len(mix) - i]

    for shot, _, _, _, before, _, _ in SHOTS:
        add(voices[shot], start[shot] + before)
    warm = (130.8, 196.0, 246.9, 329.6)
    add(tone(warm, start["theft"], 1.2, .05, .07), 0)
    add(swoosh(), start["theft"])
    add(tone((55, 58.3), lengths["theft"] + lengths["shock"], .3, 1, .12), start["theft"])
    add(tone((659.3, 987.8), 1.0, .01, .9, .12), start["cafe"] + 2.2)
    add(tone((784, 1174.7), .7, .01, .6, .07), start["filled"] + lengths["filled"] - .5)
    add(stamp(), start["cancelled"] + .25)
    add(tone(warm, start["joke"] - start["relief"], 1, .05, .07), start["relief"])  # stops dead before the joke
    sf.write(B / "sound.wav", mix[:int(clock * SR)] / max(1, np.abs(mix).max() * 1.05), SR)

    def clip(row):
        shot, _, text, _, before, _, push = row
        frames = round(lengths[shot] * FPS)
        zoom = (f"[0:v]scale=3840:-2,zoompan=z='1+{push}*on/{frames}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2'"
                f":d={frames}:s=1920x1080:fps={FPS}[v]")
        args = ["-i", D / f"keyframes/{shot}.jpg"]
        if text:
            args += ["-i", B / f"{shot}-sub.png"]
            zoom += f";[v][1:v]overlay=enable='gte(t,{before - .1})'[v]"
        subprocess.run(["ffmpeg", "-v", "error", "-y", *args, "-filter_complex", zoom + ";[v]format=yuv420p[v]", "-map", "[v]",
                        "-frames:v", str(frames), "-c:v", "libx264", "-preset", "fast", "-crf", "25", B / f"{shot}.mp4"], check=True)

    (B / "subtitles.txt").write_text("\n".join(f"{r[0]}\t{r[3]}" for r in SHOTS if r[3]), encoding="utf-8")
    subprocess.run(["node", D / "subtitles.mjs"], check=True)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(clip, SHOTS))
    (B / "clips.txt").write_text("\n".join(f"file '{r[0]}.mp4'" for r in SHOTS), encoding="utf-8")
    out = D / "mohammeds-trip-draft.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-i", B / "clips.txt", "-i", B / "sound.wav", "-c:v", "copy",
                    "-af", "loudnorm=I=-16:TP=-1.5,aresample=48000", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out], check=True)
    print(f"{out.name}: {clock:.1f} s, {out.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
