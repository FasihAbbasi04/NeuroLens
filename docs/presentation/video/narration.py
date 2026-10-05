"""Narration for the 90-second NeuroLens video: one audio clip per scene (Microsoft neural voice via edge-tts).

Writes audio/scene_N.mp3 and audio/timing.json (duration of each clip), which the video renderer uses to time
every scene to its voice-over. Usage: python narration.py [--voice=en-US-AndrewNeural]
"""
import asyncio
import json
import re
import subprocess
import sys
from pathlib import Path

import edge_tts
import imageio_ffmpeg

HERE = Path(__file__).resolve().parent
AUDIO = HERE / "audio"
AUDIO.mkdir(exist_ok=True)
VOICE = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--voice=")), "en-US-AndrewNeural")
RATE = "-4%"

SCENES = [
    "Parkinson's and Alzheimer's often show up in the way we move, long before anyone makes a diagnosis.",
    "Spotting those signs usually needs a clinic visit, or a special pressure-sensitive tablet. "
    "NeuroLens needs only a smartphone, and a finger.",
    "In about ten minutes, you complete six short drawing tasks. A spiral, a wave, and three straight lines, "
    "for Parkinson's.",
    "Then a back-and-forth line, a clock set to ten past eleven, and a shape memory test, for Alzheimer's.",
    "From every stroke, NeuroLens measures thirty features that need no pressure: speed, smoothness, pauses, "
    "and how the clock and the shapes are drawn. An ensemble of Random Forest, SVM and XGBoost scores each disease.",
    "And every result is explained. SHAP shows how much each drawing contributed, and a heatmap marks the exact "
    "parts of the line behind the signs. Here, a Parkinson's spiral next to a healthy one.",
    "On public datasets, it reaches ninety percent accuracy for Parkinson's, and eighty for Alzheimer's. "
    "NeuroLens. A research screening tool, built to make early signs visible.",
]


def duration(path: Path) -> float:
    out = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-i", str(path)], capture_output=True, text=True).stderr
    h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", out).groups()
    return int(h) * 3600 + int(m) * 60 + float(s)


async def main():
    timing = []
    for i, text in enumerate(SCENES):
        f = AUDIO / f"scene_{i}.mp3"
        await edge_tts.Communicate(text, VOICE, rate=RATE).save(str(f))
        timing.append(round(duration(f), 2))
        print(f"scene {i}: {timing[-1]:.2f} s", flush=True)
    (AUDIO / "timing.json").write_text(json.dumps({"voice": VOICE, "rate": RATE, "durations": timing, "text": SCENES}, indent=1))
    print("total speech:", round(sum(timing), 1), "s")


asyncio.run(main())
