"""End-to-end walkthrough of the NeuroLens app (web build) with realistic hand-drawn input.

Drives the installed Microsoft Edge through Playwright at phone size: consent, profile, card calibration, all six
drawing tasks (drawn with timed mouse strokes along the real templates), and the results screen. Saves
phone-sized screenshots of every step to shots/ and a screen recording to rec/, used for the slides and the video.
Doubles as an integration test: it fails if any upload is rejected or the report misses a section.

With --replay=phw_017 the spiral and wave are replayed from that ParkinsonHW participant's real finger drawing
(original timing, centred and scaled like the app's template) so the results show a realistic case. That person
is in the training data: use replays to demonstrate the app, never as evidence of accuracy.

Usage: python capture_app.py [--fast] [--replay=SUBJECT] [--url=http://localhost:8000]   (API on :8000 and Expo web on :8081 must be running)
"""
import math
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parent
SHOTS, REC = OUT / "shots", OUT / "rec"
SHOTS.mkdir(exist_ok=True)
REC.mkdir(exist_ok=True)
FAST = "--fast" in sys.argv
REPLAY = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--replay=")), None)
BASE = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--url=")), "http://localhost:8081")           # skips the 60 s memory viewing wait (for testing the script only)
W, H, DPR = 390, 844, 2
MARKS, T0 = [], [0.0]


def mark(name):
    """Time (s since the page opened, i.e. since the screen recording started) of each step, for video editing."""
    MARKS.append((name, round(time.perf_counter() - T0[0], 2)))
MM_PER_PX = 25.4 / 160                # app default scale, kept by skipping the card calibration

# ---- tiny stroke font for the clock numbers (unit box, y down) ---------------------------------------------------
DIGITS = {
    "0": [[(0.5, 0), (0.15, 0.2), (0.1, 0.6), (0.35, 1), (0.7, 0.95), (0.9, 0.5), (0.8, 0.12), (0.5, 0)]],
    "1": [[(0.3, 0.2), (0.55, 0), (0.55, 1)]],
    "2": [[(0.12, 0.25), (0.35, 0.03), (0.7, 0.05), (0.85, 0.3), (0.6, 0.6), (0.1, 1), (0.92, 1)]],
    "3": [[(0.12, 0.08), (0.82, 0.08), (0.42, 0.45), (0.8, 0.55), (0.88, 0.8), (0.6, 1), (0.12, 0.92)]],
    "4": [[(0.7, 1), (0.7, 0), (0.06, 0.66), (0.95, 0.66)]],
    "5": [[(0.85, 0), (0.18, 0), (0.12, 0.45), (0.6, 0.4), (0.9, 0.65), (0.72, 0.97), (0.12, 0.9)]],
    "6": [[(0.78, 0.04), (0.32, 0.2), (0.1, 0.62), (0.32, 0.97), (0.72, 0.95), (0.88, 0.7), (0.6, 0.5), (0.18, 0.62)]],
    "7": [[(0.1, 0.02), (0.9, 0.02), (0.38, 1)]],
    "8": [[(0.5, 0.48), (0.16, 0.25), (0.5, 0.02), (0.84, 0.25), (0.5, 0.48), (0.1, 0.75), (0.5, 1), (0.9, 0.75), (0.5, 0.48)]],
    "9": [[(0.85, 0.35), (0.5, 0.52), (0.15, 0.3), (0.45, 0.02), (0.85, 0.2), (0.85, 0.62), (0.6, 1)]],
}


def smooth(pts, n=40):
    """Catmull-Rom through the control points: a hand-like curve instead of a polyline."""
    pts = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in range(2)))
    out.append(pts[-2])
    return out


class Pen:
    """Draws on the canvas in millimetres from its centre, at a hand-like ~60 Hz pace with a slight wobble."""

    def __init__(self, page, box, scale=1.0):
        self.page, self.box, self.scale = page, box, scale
        self.cx, self.cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        self.t = 0.0

    def px(self, x_mm, y_mm):
        s = self.scale / MM_PER_PX
        return self.cx + x_mm * s, self.cy + y_mm * s

    def stroke(self, pts_mm, speed_mm_s=35.0, wobble_mm=0.12):
        m = self.page.mouse
        x0, y0 = self.px(*pts_mm[0])
        m.move(x0, y0)
        m.down()
        prev = pts_mm[0]
        for k, (x, y) in enumerate(pts_mm[1:]):
            d = math.dist(prev, (x, y))
            prev = (x, y)
            w = wobble_mm * math.sin(k * 0.9)
            m.move(*self.px(x + w, y - w))
            time.sleep(max(0.004, d / speed_mm_s))
        m.up()
        time.sleep(0.25)


def replay(page, box, rec, scale=1.0):
    """Replays a real recording (mm, ms) through Chrome DevTools mouse events that carry the ORIGINAL timestamps,
    so the app records the participant's real timing, not the automation's delivery jitter. Paced in real time
    so the screen recording looks natural."""
    pen = Pen(page, box, scale)
    x, y, t, down = rec.x, rec.y, rec.t, rec.pen
    x, y = x - (x[down == 1].max() + x[down == 1].min()) / 2, y - (y[down == 1].max() + y[down == 1].min()) / 2
    cdp = page.context.new_cdp_session(page)
    epoch0, start, is_down = time.time() + 0.05, time.perf_counter(), False
    for xi, yi, ti, di in zip(x, y, t, down):
        wait = (ti - t[0]) / 1000 - (time.perf_counter() - start)
        if wait > 0:
            time.sleep(wait)
        X, Y = pen.px(xi, yi)
        ts = epoch0 + (ti - t[0]) / 1000
        if di and not is_down:
            kind, is_down = "mousePressed", True
        elif not di and is_down:
            kind, is_down = "mouseReleased", False
        else:
            kind = "mouseMoved"
        cdp.send("Input.dispatchMouseEvent", {"type": kind, "x": X, "y": Y, "button": "left",
                                              "buttons": 1 if is_down else 0, "clickCount": 1, "timestamp": ts})
    if is_down:
        cdp.send("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": X, "y": Y, "button": "left", "buttons": 0,
                                              "clickCount": 1, "timestamp": ts + 0.01})
    cdp.detach()
    time.sleep(0.3)


def canvas_box(page):
    """The drawing canvas: the largest SVG on the task screen."""
    boxes = [b for b in (s.bounding_box() for s in page.locator("svg").all()) if b]
    return max(boxes, key=lambda b: b["width"] * b["height"])


def shot(page, name):
    page.screenshot(path=str(SHOTS / f"{name}.png"))
    print("  shot", name, flush=True)


def click(page, name):
    page.get_by_role("button", name=name).first.click()
    time.sleep(0.6)


def draw_task(page, task):
    box = canvas_box(page)
    if REPLAY and task in ("spiral", "wave"):
        sys.path.insert(0, str(OUT.parents[1] / "ml"))
        from neurolens_ml.io.datasets import load_parkinsonhw
        rec = next(r for r in load_parkinsonhw(task) if r.meta["subject"] == REPLAY)
        scale = 1.0
        if task == "wave":
            scale = min(1.0, (box["height"] * MM_PER_PX - 8) / 114, (box["width"] * MM_PER_PX - 8) / 54)
        replay(page, box, rec, scale)
        return
    if task == "spiral":
        pen = Pen(page, box)
        th = [i * 0.05 for i in range(int(2 * math.pi * 3 / 0.05))]
        pen.stroke([(25 * t / (6 * math.pi) * math.cos(t), 25 * t / (6 * math.pi) * math.sin(t)) for t in th], 30)
    elif task == "wave":
        # The template shrinks to fit the canvas; follow it with the same scale.
        h_mm = box["height"] * MM_PER_PX
        scale = min(1.0, (h_mm - 8) / 114, (box["width"] * MM_PER_PX - 8) / 54)
        pen = Pen(page, box, scale)
        pen.stroke([(27 * math.sin(2 * math.pi * 2 * s / 300), s / 300 * 114 - 57) for s in range(301)], 40)
    elif task == "lines":
        pen = Pen(page, box)
        for y in (-20, 0, 20):
            pen.stroke([(-24 + 48 * k / 60, y + 0.4 * math.sin(k / 6)) for k in range(61)], 45)
    elif task == "lines_repeat":
        pen = Pen(page, box)
        pts = []
        for rep in range(4):
            xs = [(-24 + 48 * k / 60) for k in range(61)]
            pts += [(x if rep % 2 == 0 else -x, 0.5 * math.sin(k / 5)) for k, x in enumerate(xs)]
        pen.stroke(pts, 45)
    elif task == "clock":
        pen = Pen(page, box)
        R = 24
        pen.stroke([(R * math.cos(a / 100 * 2 * math.pi), R * math.sin(a / 100 * 2 * math.pi)) for a in range(101)], 60)
        for n in range(1, 13):
            a = math.radians(n * 30)
            cx, cy = 0.78 * R * math.sin(a), -0.78 * R * math.cos(a)
            txt, h, w = str(n), 4.2, 2.6
            x0 = cx - (len(txt) * w + (len(txt) - 1) * 0.8) / 2
            for i, ch in enumerate(txt):
                for poly in DIGITS[ch]:
                    pts = smooth([(x0 + i * (w + 0.8) + px * w, cy - h / 2 + py * h) for px, py in poly], 8)
                    pen.stroke(pts, 25, 0.05)
        for ang, L in ((330, 0.45), (60, 0.68)):
            a = math.radians(ang)
            pen.stroke([(k / 30 * L * R * math.sin(a), -k / 30 * L * R * math.cos(a)) for k in range(31)], 35, 0.05)
    elif task == "memory":
        pen = Pen(page, box)
        circ = lambda x, y, r: [(x + r * math.cos(t / 40 * 2 * math.pi), y + r * math.sin(t / 40 * 2 * math.pi)) for t in range(41)]
        poly = lambda pts: [p for i in range(len(pts) - 1) for p in [(pts[i][0] + (pts[i + 1][0] - pts[i][0]) * k / 12,
                                                                     pts[i][1] + (pts[i + 1][1] - pts[i][1]) * k / 12) for k in range(12)]] + [pts[-1]]
        pen.stroke(circ(-18, -18, 6), 30)
        pen.stroke(poly([(12, -24), (24, -24), (24, -12), (12, -12), (12, -24)]), 30)
        pen.stroke(poly([(0, -4.5), (6.5, 8.5), (-6.5, 8.5), (0, -4.5)]), 30)
        pen.stroke(poly([(-24, 22), (-12, 22)]), 30)
        pen.stroke(poly([(-18, 16), (-18, 28)]), 30)
        pen.stroke(poly([(18, 15.5), (24.5, 22), (18, 28.5), (11.5, 22), (18, 15.5)]), 30)


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        ctx = browser.new_context(viewport={"width": W, "height": H}, device_scale_factor=DPR, is_mobile=False,
                                  color_scheme="light", record_video_dir=str(REC),
                                  record_video_size={"width": W * DPR, "height": H * DPR})
        page = ctx.new_page()
        T0[0] = time.perf_counter()
        page.goto(BASE, wait_until="domcontentloaded")
        mark("intro")
        time.sleep(1.1)
        shot(page, "00_intro")                       # logo drawing itself
        page.get_by_role("checkbox").wait_for(timeout=20000)
        time.sleep(1.0)
        mark("home")
        shot(page, "01_home")
        page.get_by_role("checkbox").click()
        time.sleep(0.4)
        click(page, "Start")
        page.get_by_role("radio", name="60-69").click()
        page.get_by_role("radio", name="Right").click()
        time.sleep(0.4)
        shot(page, "02_profile")
        mark("profile")
        click(page, "Continue")
        time.sleep(0.8)
        mark("calibrate")
        shot(page, "03_calibrate")
        # Skip: the browser has no physical card to match, and the replayed drawings assume the default scale.
        click(page, "I don't have a card — skip")
        page.wait_for_url("**/task/**", timeout=30000)
        for task in ("spiral", "wave", "lines", "lines_repeat", "clock", "memory"):
            page.wait_for_url(f"**/task/{task}", timeout=30000)
            time.sleep(0.8)
            mark(f"{task}_intro")
            shot(page, f"10_{task}_intro")
            if task == "memory":
                click(page, "Show me the shapes")
                mark("memory_view")
                time.sleep(2)
                shot(page, "10_memory_view")
                if FAST:
                    print("  (fast mode: waiting for the shapes to hide anyway)")
                page.get_by_role("button", name="Done").wait_for(timeout=75000)
                time.sleep(0.8)
            else:
                click(page, "I'm ready")
            mark(f"{task}_draw")
            draw_task(page, task)
            mark(f"{task}_drawn")
            shot(page, f"11_{task}_drawn")
            click(page, "Done")
            # Either the next task loads, or the quality check asks for a redo (that would be a failure here).
            time.sleep(1.5)
            if page.get_by_role("button", name="Try again").count():
                shot(page, f"99_{task}_rejected")
                raise SystemExit(f"upload rejected for {task}")
        page.wait_for_url("**/results", timeout=30000)
        page.get_by_text("Parkinson's signs").first.wait_for(timeout=90000)
        time.sleep(1.5)
        mark("results")
        shot(page, "20_results_top")
        scroller = page.locator("div[style*='overflow']").last
        for k in range(1, 8):
            page.mouse.wheel(0, 600)
            time.sleep(0.8)
            mark(f"results_scroll{k}")
            shot(page, f"21_results_{k}")
        text = page.inner_text("body")
        for must in ("Parkinson's signs", "Alzheimer's signs", "How each activity contributed", "Clock drawing",
                     "Shape memory", "Where in your drawings"):
            assert must in text, f"results screen is missing: {must}"
        print("results screen OK", flush=True)
        ctx.close()
        browser.close()
    import json
    (REC / "marks.json").write_text(json.dumps(dict(MARKS), indent=1))
    vids = sorted((v for v in REC.glob("page@*.webm")), key=lambda f: f.stat().st_mtime)
    if vids:
        vids[-1].replace(REC / "walkthrough.webm")     # replace(): overwrites the previous recording on Windows too
        for old in vids[:-1]:
            old.unlink()
        print("recording:", REC / "walkthrough.webm")


if __name__ == "__main__":
    main()
