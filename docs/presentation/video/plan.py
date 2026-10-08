"""Builds the video timeline from the narration timing and cuts the app footage for the phone mockup.

Outputs schedule.json (scene start/end times, caption chunks, phone frame ranges) and phone/ph_XXXXX.jpg: one image
per video frame while the phone is on screen, taken from the real walkthrough recording (sped up per segment) or
from screenshots for static moments.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import imageio_ffmpeg
from PIL import Image

HERE = Path(__file__).resolve().parent
PRES = HERE.parent
FPS = 30
LEAD, GAP, OUTRO = 2.2, 1.0, 8.5
FF = imageio_ffmpeg.get_ffmpeg_exe()

timing = json.loads((HERE / "audio" / "timing.json").read_text())
marks = json.loads((PRES / "rec" / "marks.json").read_text())
dur = timing["durations"]

# ---- scenes: each starts with its voice clip; scene i lasts until the next voice clip starts ----------------------
starts, t = [], LEAD
for d in dur:
    starts.append(round(t, 2))
    t += d + GAP
total = round(starts[-1] + dur[-1] + OUTRO, 2)
scenes = [{"i": i, "start": starts[i], "voice_end": round(starts[i] + dur[i], 2),
           "end": starts[i + 1] if i + 1 < len(starts) else total} for i in range(len(dur))]
scenes[0]["start"] = 0.0          # the logo intro belongs to scene 0


def chunks(text, start, length):
    """Caption chunks of at most ~7 words, timed by character share of the clip."""
    words = re.findall(r"\S+", text)
    parts, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= 7 or re.search(r"[.,:;]$", w) and len(cur) >= 3:
            parts.append(" ".join(cur))
            cur = []
    if cur:
        parts.append(" ".join(cur))
    total_chars = sum(len(p) for p in parts)
    out, t0 = [], start
    for p in parts:
        d = length * len(p) / total_chars
        out.append({"text": p, "start": round(t0, 2), "end": round(t0 + d, 2)})
        t0 += d
    return out


captions = []
for i, text in enumerate(timing["text"]):
    captions += chunks(text, starts[i], dur[i])

# ---- phone footage --------------------------------------------------------------------------------------------------
PH = HERE / "phone"
if PH.exists():
    shutil.rmtree(PH)
PH.mkdir()
WEBM = PRES / "rec" / "walkthrough.webm"
SHOTS = PRES / "shots"


def frame_no(t):
    return int(round(t * FPS))


def still(img_name, t0, t1):
    im = Image.open(SHOTS / img_name).convert("RGB")
    for f in range(frame_no(t0), frame_no(t1)):
        im.save(PH / f"ph_{f:05d}.jpg", quality=90)


def clip(src0, src1, t0, t1):
    """Plays recording [src0, src1] squeezed into timeline [t0, t1]. Playwright writes the 390x844 page into the
    top-left corner of the larger recording frame, so it is cropped out first."""
    n = frame_no(t1) - frame_no(t0)
    speed = (src1 - src0) / max(t1 - t0, 1e-3)
    subprocess.run([FF, "-v", "error", "-ss", f"{src0}", "-i", str(WEBM), "-t", f"{src1 - src0}",
                    "-vf", f"crop=390:844:0:0,scale=780:1688:flags=lanczos,setpts=PTS/{speed},fps={FPS}", "-frames:v", str(n), "-q:v", "3",
                    "-start_number", str(frame_no(t0)), str(PH / "ph_%05d.jpg")], check=True)
    # pad if the encoder delivered fewer frames than asked
    last = None
    for f in range(frame_no(t0), frame_no(t1)):
        p = PH / f"ph_{f:05d}.jpg"
        if p.exists():
            last = p
        elif last is not None:
            shutil.copy(last, p)


def split(t0, t1, weights):
    tot = sum(weights)
    edges, acc = [t0], t0
    for w in weights:
        acc += (t1 - t0) * w / tot
        edges.append(acc)
    return edges


S = {s["i"]: s for s in scenes}
phone = []
# scene 1: the phone slides in playing the app's logo intro, then the home screen and the card calibration
a, b = S[1]["start"] + 3.2, S[1]["end"]
e = split(a, b, [1.1, 1.0, 1.0])
clip(max(marks["intro"] - 0.9, 0.0), marks["home"] - 0.1, e[0], e[1])
still("01_home.png", e[1], e[2])
still("03_calibrate.png", e[2], e[3])
phone.append((a, b))
# scene 2: Parkinson's tasks, real drawing footage
e = split(S[2]["start"], S[2]["end"], [3.8, 2.9, 2.0])
clip(marks["spiral_draw"] - 0.3, marks["spiral_drawn"] - 0.35, e[0], e[1])
clip(marks["wave_draw"] - 0.2, marks["wave_drawn"] - 0.35, e[1], e[2])
clip(marks["lines_draw"] - 0.2, marks["lines_drawn"] - 0.35, e[2], e[3])
phone.append((S[2]["start"], S[2]["end"]))
# scene 3: Alzheimer's tasks
e = split(S[3]["start"], S[3]["end"], [1.7, 3.6, 1.2, 1.7])
clip(marks["lines_repeat_draw"] - 0.2, marks["lines_repeat_drawn"] - 0.35, e[0], e[1])
clip(marks["clock_draw"] - 0.2, marks["clock_drawn"] - 0.35, e[1], e[2])
clip(marks["memory_view"] + 0.6, marks["memory_view"] + 3.0, e[2], e[3])
clip(marks["memory_draw"] - 0.2, marks["memory_drawn"] - 0.35, e[3], e[4])
phone.append((S[3]["start"], S[3]["end"]))
# scene 5: explained result
a, b = S[5]["start"], S[5]["end"]
e = split(a, b, [1.0, 1.25])
still("20_results_top.png", e[0], e[1])
still("21_results_1.png", e[1], e[2])
phone.append((a, b))

schedule = {"fps": FPS, "total": total, "scenes": scenes, "captions": captions,
            "phone": [{"start": round(x, 2), "end": round(y, 2)} for x, y in phone]}
(HERE / "schedule.json").write_text(json.dumps(schedule, indent=1))
print(f"total {total:.1f} s, {len(captions)} captions, phone frames: {len(list(PH.glob('*.jpg')))}")
for s in scenes:
    print(f"  scene {s['i']}: {s['start']:5.1f} - {s['end']:5.1f}")
