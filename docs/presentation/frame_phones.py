"""Puts app screenshots (shots/*.png from capture_app.py) into a phone frame for the slides: img/phone_<name>.png.

Usage: python frame_phones.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
NAMES = ["00_intro", "01_home", "03_calibrate", "10_spiral_intro", "11_spiral_drawn", "11_wave_drawn", "11_clock_drawn",
         "10_memory_view", "11_memory_drawn", "11_lines_drawn", "20_results_top", "21_results_1", "21_results_2",
         "21_results_3", "21_results_4", "21_results_5"]


def phone(src: Path, out: Path):
    s = Image.open(src).convert("RGB")            # 780 x 1688
    W, H = s.width + 60, s.height + 60
    img = Image.new("RGBA", (W + 40, H + 40), (0, 0, 0, 0))
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((24, 30, W + 16, H + 26), 96, fill=(21, 34, 43, 70))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((20, 20, W + 20, H + 20), 92, fill=(21, 34, 43, 255))
    mask = Image.new("L", s.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, s.width, s.height), 66, fill=255)
    img.paste(s, (50, 50), mask)
    d.rounded_rectangle((W // 2 - 70, 34, W // 2 + 90, 46), 6, fill=(21, 34, 43, 255))
    img.save(out)


if __name__ == "__main__":
    (HERE / "img").mkdir(exist_ok=True)
    for name in NAMES:
        src = HERE / "shots" / f"{name}.png"
        if src.exists():
            phone(src, HERE / "img" / f"phone_{name}.png")
    print("framed", len(NAMES), "screens")
