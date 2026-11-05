#!/usr/bin/env python3
"""Build the under-3-minute demo video: PIL frames + TTS narration + ffmpeg."""
import glob
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(ROOT, "video-build")
os.makedirs(WORK, exist_ok=True)

SEGMENTS = [
    ("Every AI agent purchase gets a verifiable receipt. This is Zambo Receipts for Agentic Commerce, built for the PayPal AI Hackathon."),
    ("Here is the problem. Agents are starting to spend real money on our behalf. When yours buys something, the payment record proves money moved. It does not prove what the agent did, what it meant to buy, or whether the thing delivered matches the thing ordered. If the agent gets it wrong, you get a charge, and its word."),
    ("So the purchase runs inside a Zambo job. The agent creates a PayPal order, captures it, and every step is journaled into the same job. When the job wraps, Zambo issues an A E R 1 receipt that binds the PayPal capture I D, the amount, and the item to the whole record."),
    ("Here is a recorded run. One honest note first: this run is a rehearsal, so the PayPal leg is simulated, and the receipt says so on its face. The job and the receipt are fully real. With free sandbox credentials, the same command binds a live capture instead. Watch the order get journaled, then the capture, then the wrap."),
    ("And here is the point of all of it. One link. Anyone can open the receipt, read exactly what the agent bought and for how much, and confirm the saved record has not changed since. The claim can be checked against the original PayPal record."),
    ("The code is public, M I T licensed, one readable Python file. Run it yourself. Agent commerce does not need a new payment rail. PayPal already moves the money. It needs a work record a stranger can verify. That is the receipt. Get me a Zambo receipt."),
]

W, H = 1920, 1080
BG = (10, 14, 20)
TEXT = (232, 238, 247)
MUTED = (147, 161, 184)
ACCENT = (74, 222, 128)
CARD = (17, 24, 38)


def font(name_part, size):
    from PIL import ImageFont
    for pat in (f"/usr/share/fonts/**/*{name_part}*.ttf", f"/usr/share/fonts/**/*{name_part}*.otf"):
        hits = sorted(glob.glob(pat, recursive=True))
        if hits:
            return ImageFont.truetype(hits[0], size)
    return ImageFont.load_default()


def draw_center(d, cx, y, text, fnt, fill):
    box = d.textbbox((0, 0), text, font=fnt)
    d.text((cx - (box[2] - box[0]) / 2, y), text, font=fnt, fill=fill)


def wrap_text(d, text, fnt, maxw):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if d.textbbox((0, 0), t, font=fnt)[2] <= maxw:
            cur = t
        else:
            lines.append(cur); cur = w_
    if cur:
        lines.append(cur)
    return lines


def frame_title():
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    f1 = font("DejaVuSans-Bold", 84); f2 = font("DejaVuSans", 40)
    lines = wrap_text(d, "Every AI agent purchase gets a verifiable receipt.", f1, 1400)
    y = 340
    for ln in lines:
        draw_center(d, W // 2, y, ln, f1, TEXT); y += 105
    draw_center(d, W // 2, y + 60, "Zambo Receipts for Agentic Commerce", f2, ACCENT)
    draw_center(d, W // 2, y + 125, "PayPal AI Hackathon", f2, MUTED)
    return im


def frame_problem():
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    f1 = font("DejaVuSans-Bold", 64); f2 = font("DejaVuSans", 44)
    draw_center(d, W // 2, 200, "A charge proves money moved.", f1, TEXT)
    draw_center(d, W // 2, 330, "It does not prove:", f2, MUTED)
    items = ["what the agent did", "what it meant to buy", "whether the delivery matched the order"]
    y = 470
    for it in items:
        draw_center(d, W // 2, y, "·  " + it, f2, TEXT); y += 90
    draw_center(d, W // 2, 830, "If the agent gets it wrong, you get a charge and its word.", f2, ACCENT)
    return im


def frame_fix():
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    f1 = font("DejaVuSans-Bold", 60); f2 = font("DejaVuSans", 42)
    draw_center(d, W // 2, 150, "The purchase runs inside a Zambo job", f1, TEXT)
    steps = [
        "1  PayPal order created, journaled into the job",
        "2  PayPal capture, journaled into the same job",
        "3  Job wraps: an AER-1 receipt is issued",
        "4  Capture id + amount + item bound into the record",
    ]
    y = 330
    for s in steps:
        d.rounded_rectangle([260, y, W - 260, y + 105], radius=16, fill=CARD)
        d.text((310, y + 28), s, font=f2, fill=TEXT)
        y += 140
    return im


def frame_run():
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    f1 = font("DejaVuSans-Bold", 52); fm = font("DejaVuSansMono", 30)
    draw_center(d, W // 2, 90, "A recorded run (rehearsal: PayPal leg simulated, receipt real)", f1, TEXT)
    d.rounded_rectangle([120, 200, W - 120, H - 120], radius=18, fill=(5, 8, 13))
    lines = open(os.path.join(ROOT, "run-output.txt")).read().splitlines()
    y = 240
    for ln in lines:
        if ln.startswith("{") or ln.startswith("}") or ln.startswith('  "'):
            continue
        color = ACCENT if "receipt" in ln.lower() and "http" in ln else TEXT
        d.text((170, y), ln[:110], font=fm, fill=color)
        y += 52
    return im


def frame_verify():
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    f1 = font("DejaVuSans-Bold", 68); f2 = font("DejaVuSans", 44); fm = font("DejaVuSansMono", 36)
    draw_center(d, W // 2, 220, "One link. Anyone can check it.", f1, TEXT)
    draw_center(d, W // 2, 420, "The wrapped job:", f2, MUTED)
    draw_center(d, W // 2, 490, "zambo.dev/run/e340c33c-ccec-458f-aa9d-fe98f4243969", fm, ACCENT)
    draw_center(d, W // 2, 640, "What the agent bought. For how much.", f2, TEXT)
    draw_center(d, W // 2, 720, "And that the record has not changed since.", f2, TEXT)
    return im


def frame_close():
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    f1 = font("DejaVuSans-Bold", 62); fm = font("DejaVuSansMono", 40); f2 = font("DejaVuSans", 44)
    draw_center(d, W // 2, 300, "The code is public. Run it yourself.", f1, TEXT)
    draw_center(d, W // 2, 470, "github.com/zambodotdev/zambo-receipts-paypal", fm, ACCENT)
    draw_center(d, W // 2, 640, "PayPal moves the money. Zambo proves the work.", f2, MUTED)
    draw_center(d, W // 2, 730, "get me a zambo receipt", f1, ACCENT)
    return im


FRAMES = [frame_title, frame_problem, frame_fix, frame_run, frame_verify, frame_close]


def run(cmd, **kw):
    print("+", " ".join(cmd[:3]), "...")
    subprocess.run(cmd, check=True, **kw)


def main():
    audio_parts, durations = [], []
    for i, text in enumerate(SEGMENTS):
        mp3 = os.path.join(WORK, f"seg{i}.mp3")
        if not os.path.exists(mp3):
            with open(os.devnull, "wb") as dn:
                subprocess.run(["/opt/hatch/bin/tts", "speak", "--output", mp3, "--text-stdin"],
                               input=text.encode(), check=True, stdout=dn)
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                    "-of", "json", mp3], capture_output=True, text=True, check=True
                                   ).stdout and json.loads(subprocess.run(
                                       ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                        "-of", "json", mp3], capture_output=True, text=True, check=True).stdout)["format"]["duration"])
        audio_parts.append(mp3); durations.append(dur + 0.7)
        print(f"segment {i}: {dur:.1f}s")
    total = sum(durations)
    print(f"total narration: {total:.1f}s")
    assert total < 175, "too long"

    concat_a = os.path.join(WORK, "audio.txt")
    with open(concat_a, "w") as f:
        for i, mp3 in enumerate(audio_parts):
            f.write(f"file '{mp3}'\n")
            pad = os.path.join(WORK, f"pad{i}.mp3")
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                            "anullsrc=r=44100:cl=mono", "-t", "0.7", pad], check=True)
            f.write(f"file '{pad}'\n")
    narration = os.path.join(WORK, "narration.mp3")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", concat_a,
         "-c:a", "libmp3lame", narration])

    img_list = os.path.join(WORK, "frames.txt")
    with open(img_list, "w") as f:
        for i, (fn, dur) in enumerate(zip(FRAMES, durations)):
            p = os.path.join(WORK, f"frame{i}.png")
            fn().save(p)
            f.write(f"file '{p}'\nduration {dur:.2f}\n")
        f.write(f"file '{os.path.join(WORK, 'frame5.png')}'\n")

    out = os.path.join(ROOT, "zambo-paypal-demo.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", img_list,
         "-i", narration, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30",
         "-c:a", "aac", "-shortest", out])
    size = os.path.getsize(out)
    print(f"DONE {out} {size/1e6:.1f} MB, narration {total:.0f}s")


if __name__ == "__main__":
    main()
