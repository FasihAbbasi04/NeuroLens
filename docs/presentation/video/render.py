"""Renders the NeuroLens video: stage.html driven frame by frame with Playwright (Edge), then encoded with the
narration into NeuroLens_app_video.mp4.

Usage:
  python render.py --preview 3 12 24 33 45 60 72 80   # stills at those seconds -> preview/
  python render.py                                    # full render + encode
  python render.py --encode-only                      # re-encode existing frames
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
PRES = HERE.parent
FF = imageio_ffmpeg.get_ffmpeg_exe()
sched = json.loads((HERE / "schedule.json").read_text())
icons = json.loads((HERE / "icons.json").read_text())
timing = json.loads((HERE / "audio" / "timing.json").read_text())


def build_stage():
    tpl = (HERE / "stage_template.html").read_text(encoding="utf-8")
    svg = (PRES.parent / "brand" / "neurolens_mark.svg").read_text(encoding="utf-8")
    mark = re.search(r"<g id=\"mark\">.*</g>", svg, re.S).group(0).replace('id="mark"', "")
    out = tpl.replace("__MARK__", mark).replace("__SCHEDULE__", json.dumps(sched)).replace("__ICONS__", json.dumps(icons))
    for name, markup in icons.items():
        out = out.replace(f"__ICON_{name}__", markup)
    (HERE / "stage.html").write_text(out, encoding="utf-8")


def frames(times, out_dir, fmt="jpeg"):
    out_dir.mkdir(exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge", headless=True)
        page = b.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        page.goto((HERE / "stage.html").as_uri())
        page.wait_for_timeout(800)
        for k, t in enumerate(times):
            page.evaluate(f"render({t:.4f})")
            name = out_dir / (f"t{t:05.1f}.png" if fmt == "png" else f"f_{k:05d}.jpg")
            page.screenshot(path=str(name), type=fmt, **({"quality": 93} if fmt == "jpeg" else {}))
            if fmt == "jpeg" and k % 300 == 0:
                print(f"  frame {k}/{len(times)}", flush=True)
        b.close()


def encode():
    starts = [s["start"] for s in sched["scenes"]]
    starts[0] = 2.2                                          # voice 0 starts after the logo begins drawing
    audio_in, filters = [], []
    for i in range(len(starts)):
        audio_in += ["-i", str(HERE / "audio" / f"scene_{i}.mp3")]
        filters.append(f"[{i + 1}:a]adelay={int(starts[i] * 1000)}|{int(starts[i] * 1000)}[a{i}]")
    mix = "".join(f"[a{i}]" for i in range(len(starts))) + f"amix=inputs={len(starts)}:normalize=0,apad[aout]"
    out = PRES / "NeuroLens_app_video.mp4"
    cmd = [FF, "-y", "-v", "error", "-framerate", str(sched["fps"]), "-i", str(HERE / "frames" / "f_%05d.jpg"), *audio_in,
           "-filter_complex", ";".join(filters + [mix]), "-map", "0:v", "-map", "[aout]",
           "-vf", "scale=in_range=full:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", "18",
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
           "-shortest", "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)
    print("wrote", out, round(out.stat().st_size / 1e6, 1), "MB")


if __name__ == "__main__":
    build_stage()
    if "--encode-only" in sys.argv:
        encode()
    elif "--preview" in sys.argv:
        ts = [float(a) for a in sys.argv[sys.argv.index("--preview") + 1:]]
        frames(ts, HERE / "preview", fmt="png")
    else:
        n = int(sched["total"] * sched["fps"])
        if (HERE / "frames").exists():
            shutil.rmtree(HERE / "frames")
        frames([k / sched["fps"] for k in range(n)], HERE / "frames")
        encode()
