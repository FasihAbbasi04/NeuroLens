"""Short "How to use NeuroLens" video from the automated walkthrough recording (rec/walkthrough.webm + marks.json).

Each step is cut from the recording, sped up to a few seconds and captioned. Output: NeuroLens_how_to_use.mp4
(vertical, phone-sized). Run capture_app.py first.  Usage: python video/howto.py
"""
import asyncio
import json
import re
import subprocess
from pathlib import Path

import imageio_ffmpeg

PRES = Path(__file__).resolve().parents[1]
FF = imageio_ffmpeg.get_ffmpeg_exe()
m = json.loads((PRES / "rec" / "marks.json").read_text())
FONT = "C\\:/Windows/Fonts/segoeuib.ttf"

VOICE, RATE = "en-US-AndrewNeural", "-4%"        # same voice as the NeuroLens app video
SAY = [
    "Open the NeuroLens link on any phone. There is nothing to install.",
    "Read the short information, tick the consent box, and tap Start.",
    "Add your age band, sex and writing hand. This step is optional.",
    "Hold a bank card against the screen and match the box, or skip this step.",
    "Trace the spiral from the centre outwards, in one smooth movement.",
    "Now trace the wave, from left to right.",
    "Draw three straight lines.",
    "Draw the line back and forth between the two dots.",
    "Draw a clock with all the numbers, showing ten past eleven.",
    "Look at the five shapes for one minute, and remember them.",
    "Then draw them from memory, in the same places.",
    "Finally, read your result. NeuroLens shows the risk for each disease, and explains which drawing and which movement caused it.",
]


def duration(path):
    err = subprocess.run([FF, "-i", str(path)], capture_output=True, text=True).stderr
    h, mi, se = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err).groups()
    return int(h) * 3600 + int(mi) * 60 + float(se)


async def voices(tmp):
    import edge_tts

    for k, text in enumerate(SAY):
        await edge_tts.Communicate(text, VOICE, rate=RATE).save(str(tmp / f"v{k:02d}.mp3"))


# (caption, start mark, end mark or seconds after start, minimum seconds on screen)
STEPS = [
    ("1. Open the link - NeuroLens starts", "intro", "home", 3.5),
    ("2. Read, tick consent, tap Start", "home", "profile", 3.5),
    ("3. Optional - age, sex, hand", "profile", "calibrate", 3.0),
    ("4. Match the box to a bank card (or skip)", "calibrate", "spiral_intro", 3.5),
    ("5. Trace the spiral with one finger", "spiral_draw", "spiral_drawn", 5.0),
    ("6. Trace the wave", "wave_draw", "wave_drawn", 4.0),
    ("7. Draw three straight lines", "lines_draw", "lines_drawn", 4.0),
    ("8. Draw the back-and-forth line", "lines_repeat_draw", "lines_repeat_drawn", 4.0),
    ("9. Draw a clock showing ten past eleven", "clock_draw", "clock_drawn", 5.0),
    ("10. Remember the 5 shapes", "memory_view", 3.0, 3.0),
    ("11. Draw them from memory", "memory_draw", "memory_drawn", 4.0),
    ("12. Read your explained result", "results", "results_scroll7", 7.0),
]


def main():
    tmp = PRES / "video" / "howto_parts"
    tmp.mkdir(exist_ok=True)
    asyncio.run(voices(tmp))
    parts = []
    for k, (cap, a, b, secs) in enumerate(STEPS):
        voice = tmp / f"v{k:02d}.mp3"
        secs = max(secs, duration(voice) + 0.5)
        t0 = m[a]
        t1 = t0 + b if isinstance(b, (int, float)) else m[b] - 0.3
        speed = max((t1 - t0) / secs, 1.0)
        text = cap.replace(":", "\\:")
        vf = (f"crop=390:844:0:0,scale=720:1558,setpts=PTS/{speed},fps=30,"
              f"drawbox=x=0:y=ih-170:w=iw:h=170:color=0x0E6B66@0.92:t=fill,"
              f"drawtext=fontfile='{FONT}':text='{text}':fontcolor=white:fontsize=38:x=(w-text_w)/2:y=h-115")
        out = tmp / f"p{k:02d}.mp4"
        subprocess.run([FF, "-v", "error", "-y", "-ss", f"{t0}", "-t", f"{t1 - t0}", "-i", str(PRES / "rec" / "walkthrough.webm"),
                        "-i", str(voice), "-vf", vf + ",tpad=stop_mode=clone:stop_duration=30",
                        "-af", "apad", "-t", f"{secs}", "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        "-crf", "22", "-c:a", "aac", "-ar", "48000", "-ac", "2", str(out)], check=True)
        parts.append(out)
    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts))
    final = PRES / "NeuroLens_how_to_use.mp4"
    subprocess.run([FF, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(final)], check=True)
    print("wrote", final)


if __name__ == "__main__":
    main()
