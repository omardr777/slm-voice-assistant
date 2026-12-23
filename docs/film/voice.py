"""Step 1 of the film: free Kokoro voices -> build/voice/<shot>.wav + build/timeline.js (shot starts, word times, loudness).

From the repo root: .venv/bin/python docs/film/voice.py       part 1, Mohammed's story   (Windows: .venv/Scripts/python)
                    .venv/bin/python docs/film/voice.py 2     part 2, how the platform works -> build/timeline2.js
Shot lengths follow the voice, so editing a line re-times the picture and the sound.
"""
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from kokoro import KPipeline

B = Path(__file__).resolve().parent / "build"
SR, FPS = 24000, 60
N, M, A = "af_heart", "am_michael", "af_bella"  # narrator, Mohammed, assistant

# shot, voice, spoken text, subtitle ("|" = new line), seconds before the line, seconds after it, speed
SHOTS = [
    ("street", N, "This is Mohammed. He's traveling light: his phone, his passport, and his only bank card.",
     "This is Mohammed. He’s traveling light:|his phone, his passport, and his only bank card.", 3.0, .75, 1),
    ("theft", None, "", "", 1.15, 0, 1),
    ("shock", N, "In a split second, everything he needed was gone.", "In a split second, everything he needed was gone.", .75, .7, .95),
    ("cafe", None, "", "", 3.5, 0, 1),
    ("ask", M, "Cancel my card! Right now!", "“Cancel my card. Right now!”", .35, .45, 1.08),
    ("slots", A, "Is it credit or debit, and what are the last four digits?",
     "“Is it credit or debit, and what are the last four digits?”", .7, .35, 1),
    ("filled", M, "My debit card, ending in seven four one zero.", "“My debit card, ending in 7410.”", .2, .75, 1),
    ("cancelled", A, "Done. Your debit card ending in seven four one zero has been cancelled.",
     "“Done. Your debit card ending in 7410 has been cancelled.”", .75, .6, 1),
    ("relief", None, "", "", 2.6, 0, 1),
    ("phone", N, "There was just one thing Mohammed forgot. He needs a new phone...",
     "There was just one thing Mohammed forgot.|He needs a new phone…", .3, .55, 1),
    ("joke", N, "and he just cancelled his only card.", "…and he just cancelled his only card.", 1.25, 2.4, .95),
]

# part 2: how the platform works, for any organization
PLATFORM = [
    ("intro", "Our platform gives an organization its own voice assistant. It works in two parts. Build it once, then use it every day.",
     "Our platform gives an organization its own voice assistant.|It works in two parts: build it once, then use it every day.", 1.0, .8),
    ("functions", "It starts with the organization. It lists what its app can do. We call these, functions.",
     "It starts with the organization.|It lists what its app can do. We call these functions.", .5, .7),
    ("generate", "From this list, a large AI model writes practice requests: the many different ways people could ask.",
     "From this list, a large AI model writes practice requests:|the many different ways people could ask.", .5, .9),
    ("check", "The platform checks them, and removes mistakes and repeats.", "The platform checks them,|and removes mistakes and repeats.", .8, 1.5),
    ("train", "The good ones train a small language model. Only one thin layer learns this organization.",
     "The good ones train a small language model.|Only one thin layer learns this organization.", .8, 1.0),
    ("test", "Then we test it on requests it has never seen, before anyone uses it.",
     "Then we test it on requests it has never seen,|before anyone uses it.", .7, 1.1),
    ("hear", "Now, someone speaks. The voice becomes text, and the small model picks the right function.",
     "Now someone speaks. The voice becomes text,|and the small model picks the right function.", .8, .9),
    ("act", "Fixed rules check the details, and ask if something is missing. Then the organization's app does the work, and the reply is spoken.",
     "Fixed rules check the details, and ask if something is missing.|Then the organization’s app does the work, and the reply is spoken.", .7, 1.0),
    ("map", "Build it once. Then every request takes the same path, and stays inside the organization.",
     "Build it once. Then every request takes the same path,|and stays inside the organization.", .7, 2.6),
]


def trim(x, level=.01, pad=.03):
    on = np.flatnonzero(np.abs(x) > level)
    a = max(0, on[0] - int(pad * SR))
    return x[a:on[-1] + int(.12 * SR)], a / SR


def main():
    (B / "voice").mkdir(parents=True, exist_ok=True)
    pipe, clock, out = KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M"), 0.0, []
    two = "2" in sys.argv[1:]
    for shot, voice, text, sub, before, after, speed in [(a, N, b, c, d, e, 1) for a, b, c, d, e in PLATFORM] if two else SHOTS:
        audio, words, loud = np.zeros(0), [], []
        if text:
            at = 0.0
            for r in pipe(text, voice=voice, speed=speed):
                words += [[t.text, at + t.start_ts, at + t.end_ts] for t in r.tokens if t.start_ts is not None and t.text.strip().isalnum() or "'" in t.text]
                audio = np.concatenate([audio, np.asarray(r.audio)])
                at = len(audio) / SR
            audio, cut = trim(audio)
            words = [[w, round(a - cut + before, 3), round(b - cut + before, 3)] for w, a, b in words]
            sf.write(B / f"voice/{shot}.wav", audio, SR)
            hop = SR // FPS
            rms = np.sqrt([np.mean(audio[i:i + hop * 2] ** 2) for i in range(0, len(audio), hop)])
            loud = np.round(np.convolve(rms / rms.max(), np.ones(3) / 3, "same"), 3).tolist()
        length = round((before + len(audio) / SR + after) * FPS) / FPS
        out.append(dict(shot=shot, start=round(clock, 4), length=length, before=before, voice=len(audio) / SR, words=words, loud=loud, sub=sub))
        clock += length
    data = dict(fps=FPS, length=round(clock, 4), shots=out)
    (B / ("timeline2.js" if two else "timeline.js")).write_text("window.TL=" + json.dumps(data), encoding="utf-8")
    for s in out:
        print(f"{s['start']:6.2f} {s['length']:5.2f} {s['shot']:10}", " ".join(f"{w}@{a:.2f}" for w, a, _ in s["words"]))
    print(f"{clock:.2f} s")


if __name__ == "__main__":
    main()
