"""The task battery the app shows (PRD section 7, option A: wave task added).

Each task mirrors a task in a training dataset so its features mean the same thing:
spiral and wave -> ParkinsonHW (finger on phone); lines, circle, clock -> DARWIN tasks 2, 4, 24.
Template sizes are in millimetres; the app converts them with the screen DPI.
"""

TASKS = [
    {
        "id": "spiral", "order": 1, "model": "PD", "minutes": 2,
        "title": "Spiral",
        "instruction": "Trace the spiral from the centre outwards. Keep your finger on the screen until you reach the end.",
        "template": {"type": "archimedes_spiral", "turns": 3, "r_max_mm": 25},
        "source": "ParkinsonHW spiral (phone)",
    },
    {
        "id": "wave", "order": 2, "model": "PD", "minutes": 1,
        "title": "Wave",
        "instruction": "Trace the wavy line from left to right without lifting your finger.",
        "template": {"type": "sine_wave", "length_mm": 50, "amplitude_mm": 8, "periods": 3},
        "source": "ParkinsonHW wave (phone)",
    },
    {
        "id": "lines", "order": 3, "model": "AD", "minutes": 1,
        "title": "Straight lines",
        "instruction": "Join the two dots with a straight line, going back and forth four times without lifting your finger.",
        "template": {"type": "two_dots", "distance_mm": 48},
        "source": "DARWIN task 2",
    },
    {
        "id": "circle", "order": 4, "model": "AD", "minutes": 1,
        "title": "Circle",
        "instruction": "Trace the circle four times without lifting your finger.",
        "template": {"type": "circle", "diameter_mm": 42},
        "source": "DARWIN task 4",
    },
    {
        "id": "clock", "order": 5, "model": "AD", "minutes": 3,
        "title": "Clock",
        "instruction": "Draw a clock face with all the numbers, and set the hands to ten past eleven (11:10).",
        "template": {"type": "blank", "canvas_mm": [60, 60]},
        "source": "DARWIN task 24 (timing) + CDT.v3 clock score (NHATS 0-5, hands at 11:10)",
    },
    {
        "id": "memory", "order": 6, "model": "exploratory", "minutes": 3,
        "title": "Shape memory",
        "instruction": "Look at the shapes for 60 seconds. When they disappear, draw them from memory.",
        "template": {"type": "shapes", "count": 5, "view_seconds": 60},
        "source": "None (reported, not used by a model)",
    },
]
TASK_IDS = {t["id"] for t in TASKS}
PD_TASKS = ("spiral", "wave")
AD_TASKS = ("lines", "circle", "clock")
