"""Sound for part 2, then both parts joined -> mohammeds-trip-full.mp4  (part 1 itself is not changed)

    .venv/bin/python docs/film/platform_sound.py     (Windows: .venv/Scripts/python)
Needs: voice.py, voice.py 2, render.mjs, render.mjs part=2, sound.py. Every sound comes from build/events2.json, which the picture writes.
"""
import json
import subprocess

import numpy as np

import sound as k
from sound import B, D, SR, add, air, band, click, fade, load, pluck, room, thud

TL = json.loads((B / "timeline2.js").read_text(encoding="utf-8").removeprefix("window.TL="))
END = TL["length"]
NOTES = (440, 493.9, 587.3, 659.3, 740, 880)  # one calm scale, so any order of sounds fits together


def main():
    k.mix = np.zeros((int((END + .5) * SR), 2))
    speech = np.zeros(len(k.mix))
    for s in TL["shots"]:
        v = band(load(B / f"voice/{s['shot']}.wav").mean(1), 70)
        v *= .13 / np.sqrt(np.mean(v[np.abs(v) > .02] ** 2))
        t = s["start"] + s["before"]
        add(room(v, .05), t)
        speech[int(t * SR):int(t * SR) + len(v)] += np.abs(v)
    talk = np.clip(np.convolve(speech[::100], np.ones(120) / 120, "same").repeat(100)[:len(k.mix)] / .05, 0, 1)
    talk = np.pad(talk, (0, len(k.mix) - len(talk)))

    bar = 4 * 60 / 129
    song = k.fetch("music", 130)
    song /= np.sqrt(np.mean(song ** 2))
    bed = fade(song[int(24 * bar * SR):int((24 * bar + END - .3) * SR)].copy(), 1.5, 3.2)
    k.mix[int(.3 * SR):int(.3 * SR) + len(bed)] += k.MUSIC * .05 * bed * (1 - .6 * talk[int(.3 * SR):int(.3 * SR) + len(bed)])[:, None]

    step = 0
    for t, kind, _ in json.loads((B / "events2.json").read_text(encoding="utf-8")):
        if kind in ("pop", "tick", "feed", "good"):
            step += 1
        f = NOTES[step % len(NOTES)]
        if kind == "pop":
            add(pluck(f, .5, .15), t, .055)
        elif kind == "panel":
            add(air(.35, .7, 250, 1800), t - .15, .05)
            add(thud(95, .22, .15), t + .06, .16)
        elif kind == "rise":
            add(thud(58, .5, .1), t + .1, .22)
        elif kind == "line":
            add(air(.4, .5, 900, 4200), t, .022)
        elif kind == "tick":
            add(pluck(f * 2, .2, .05), t, .03)
        elif kind == "good":
            add(pluck(f, .45, .2), t, .06, .2)
        elif kind == "bad":
            add(pluck(220, .4, .6), t, .10, .2)
        elif kind == "drop":
            add(air(.45, .3, 200, 1200), t, .05, .3)
        elif kind == "slab":
            add(thud(72, .25, .5), t, .20)
        elif kind == "feed":
            add(pluck(f, .4, .1), t, .06)
            add(click(900), t, .05)
        elif kind == "land":
            add(thud(60, .6, .1), t, .28)
            for i, n in enumerate((587.3, 740, 880)):
                add(pluck(n, 1.2), t + .05 * i, .05)
        elif kind == "chime":
            add(pluck(880, 1), t, .06)
            add(pluck(1318.5, 1), t + .08, .045)
        elif kind == "ready":
            for i, n in enumerate((587.3, 740, 880, 1174.7)):
                add(pluck(n, 1.4), t + .05 * i, .05)
        elif kind == "ask":
            add(pluck(659.3, .4), t, .07, -.3)
            add(pluck(880, .6), t + .12, .07, -.3)
        elif kind == "voice":
            add(air(.6, .4, 500, 2500), t, .04, -.3)
        elif kind == "move":
            add(air(1.0, .5, 180, 1300), t - .5, .085)
        elif kind == "sweep":
            add(air(1.6, .6, 400, 3200), t, .045)
            for i, n in enumerate(NOTES):
                add(pluck(n, .8, .1), t + .12 + i * .24, .045, -.6 + .24 * i)

    k.master(k.mix, END, "sound2", .3)
    if (B / "picture2.mp4").exists():
        film = D / "mohammeds-trip-full.mp4"
        files = [x for n in ("picture.mp4", "sound.wav", "picture2.mp4", "sound2.wav") for x in ("-i", str(B / n))]
        subprocess.run(["ffmpeg", "-v", "error", "-y", *files, "-filter_complex",
                        "[0:v][1:a][2:v][3:a]concat=n=2:v=1:a=1[a][s];[a]hqdn3d=2:2:6:6[v]", "-map", "[v]", "-map", "[s]",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "24", "-x264-params", "aq-mode=3", "-pix_fmt", "yuv420p",
                        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k",
                        "-movflags", "+faststart", str(film)], check=True)
        print(film.name, f"{film.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
