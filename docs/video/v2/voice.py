"""Records the narration with Kokoro and writes build/voice.wav + build/timeline.json.

Every line is (id, voice, text, pause after in seconds). Word timings from Kokoro
drive the animation in scene.html, so editing a line re-times the picture too.
Run from the repo root: .venv/bin/python docs/video/v2/voice.py
"""
import json
from pathlib import Path

import numpy as np
import soundfile as sf
from kokoro import KPipeline

SR = 24000
OUT = Path(__file__).parent / "build"
N, CUST, BOT = "af_heart", "am_michael", "af_bella"  # narrator, customer, assistant

LINES = [
    ("hook_c", CUST, "Cancel my card.", 0.7),
    ("hook1", N, "Three words, and a bank card gets cancelled.", 0.35),
    ("hook2", N, "How does a computer turn a sentence into an action? Let's follow it, from the training data to the live call.", 0.8),

    ("chat1", N, "It starts with a conversation. The customer says something, and the assistant answers.", 0.5),
    ("chat2", N, "But our model doesn't answer with words. It answers with an action: the name of a function, and the details it needs.", 0.6),
    ("chat3", N, "Stack those turns in a list, and put one instruction on top. System, user, assistant. That is the standard chat format, and every training example we have looks like this.", 0.8),

    ("j1", N, "Here is a real one: the very first example in our training set. On the left, the chat. On the right, the same chat, the way the computer stores it.", 0.5),
    ("j2", N, "Each bubble becomes one entry, with two parts. The role says who is speaking. The content is what they said.", 0.6),
    ("j3", N, "The system entry comes first. It is the job description, and it is the same in every example.", 0.5),
    ("j4", N, "The user entry keeps the customer's exact words, mistakes included. Um. Like. Savin.", 0.6),
    ("j5", N, "Now, the assistant. Its content is empty, because our model doesn't talk. Instead, it makes a tool call.", 0.5),
    ("j6", N, "Inside is the name of the function, send to beneficiary. Then the arguments, taken from the customer's words. The amount: ninety-nine ninety-nine. The account: savings. And the person: Alex.", 0.6),
    ("j7", N, "At the end comes the list of tools: all sixteen functions the assistant is allowed to call.", 0.5),
    ("j8", N, "All of that together is one training example. The model studies thousands of them.", 0.9),

    ("slot1", N, "Each turn is a small exercise. The input is everything said so far. The output is the right function call.", 0.5),
    ("slot2", N, "Cancel my card. We know the action, but none of the details.", 0.4),
    ("slot3", N, "Debit card. One detail filled.", 0.4),
    ("slot4", N, "Ending in four four two two. Now two.", 0.4),
    ("slot5", N, "Stolen. And the form is complete.", 0.8),

    ("data1", N, "We wrote forty-two of these conversations by hand.", 0.4),
    ("data2", N, "Then large AI models wrote thousands of variations: different names, different amounts, different ways to ask.", 0.4),
    ("data3", N, "A checker threw out the wrong ones.", 0.5),
    ("data4", N, "We trained on two thousand, five hundred and eighty-seven of them, covering sixteen functions.", 0.7),
    ("messy0", N, "And they sound like real speech.", 0.4),
    ("messy_c", CUST, "Um, send like ninety-nine ninety-nine, to uh, Alex, from savin.", 0.5),
    ("messy1", N, "Messy words in. A clean call out.", 0.9),

    ("train1", N, "Now, training. We show the model a conversation, and cover the answer.", 0.4),
    ("train2", N, "It guesses. Wrong. So its dials turn a little.", 0.45),
    ("train3", N, "It guesses again. Closer.", 0.45),
    ("train4", N, "And again. Correct.", 0.5),
    ("train5", N, "Repeat that for eight hundred rounds, and it learns the pattern.", 0.8),

    ("lora1", N, "Our model is small: a hundred and thirty-five million numbers. And we don't even change all of them.", 0.4),
    ("lora2", N, "With a method called LoRA, we freeze the model, and train a thin strip beside each layer. Less than four percent of its size.", 0.5),
    ("lora3", N, "Merge the strips in, and we have a banking specialist that runs on a laptop.", 0.9),

    ("live0", N, "Now, the live call.", 0.5),
    ("live_c1", CUST, "Cancel my card.", 0.5),
    ("live1", N, "All the computer gets is sound. Speech recognition turns it into text.", 0.4),
    ("live2", N, "Our model turns the text into a function call.", 0.5),
    ("live3", N, "Plain code checks the form. Two details are missing, so it asks for them, and a speech model says the question out loud.", 0.5),
    ("live_b1", BOT, "Could you provide credit or debit, and the last four digits?", 0.5),
    ("live_c2", CUST, "Debit. Seven four one zero.", 0.5),
    ("live4", N, "Around again. Sound, text, function call.", 0.4),
    ("live5", N, "This time the form is full, so the code calls the bank.", 0.9),
    ("live_b2", BOT, "Done. Your debit card ending in seven four one zero has been cancelled.", 0.9),

    ("end1", N, "Sound in. Text. Action. Sound out.", 0.5),
    ("end2", N, "And the piece in the middle does exactly what it practised.", 2.6),
]


def main() -> None:
    OUT.mkdir(exist_ok=True)
    pipes = {"a": KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M", device="cpu")}
    audio, segs, t = [np.zeros(int(0.8 * SR), np.float32)], {}, 0.8
    for sid, voice, text, gap in LINES:
        chunks, words, off = [], [], 0.0
        for r in pipes["a"](text, voice=voice, speed=1.0):
            a = r.audio.detach().cpu().numpy().astype(np.float32)
            words += [[k.text, round(t + off + k.start_ts, 3), round(t + off + k.end_ts, 3)]
                      for k in r.tokens if k.start_ts is not None and any(c.isalnum() for c in k.text)]
            chunks.append(a)
            off += len(a) / SR
        a = np.concatenate(chunks)
        a *= 10 ** (-19 / 20) / np.sqrt(np.mean(a[np.abs(a) > 0.01] ** 2))  # even loudness between voices
        a = np.tanh(a * 1.05) / 1.05
        seg = {"s": round(t, 3), "e": round(t + len(a) / SR, 3), "v": voice, "text": text, "w": words}
        if voice != N:  # real loudness curve, 50 values a second, for the drawn waveforms
            h = SR // 50
            env = np.sqrt(np.mean(a[: len(a) // h * h].reshape(-1, h) ** 2, axis=1))
            seg["env"] = [round(float(x), 3) for x in env / env.max()]
        segs[sid] = seg
        g = np.zeros(int(gap * SR), np.float32)
        audio += [a, g]
        t += (len(a) + len(g)) / SR
        sf.write(OUT / f"{sid}.wav", a, SR)
    sf.write(OUT / "voice.wav", np.concatenate(audio), SR)
    (OUT / "timeline.json").write_text(json.dumps({"dur": round(t, 3), "segs": segs}))
    print(f"{t:.1f}s")
    for k, s in segs.items():
        print(f"{s['s']:7.2f}-{s['e']:7.2f} {k:8} " + " ".join(f"{w}@{a - s['s']:.2f}" for w, a, _ in s["w"]))


if __name__ == "__main__":
    main()
