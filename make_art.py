"""Draws the mascot animations into art/. Usage: pip install pillow; python make_art.py"""

from pathlib import Path

from PIL import Image, ImageDraw

GRID, SCALE, FRAMES, MS = 32, 16, 16, 120
OUT = Path(__file__).parent / "art"

BG, BG2 = "#262335", "#322d47"
DESK, DESK_TOP = "#4a3a3f", "#6b5257"
BODY, SHADE, EYE = "#d97757", "#b85c3e", "#1d1a26"
LAPTOP, LAPTOP_HI = "#a9adc1", "#d5d8e6"
CREAM, TEAL, YELLOW, PINK = "#f4ead8", "#6fd3c1", "#f2c865", "#e58fb0"


class Frame:
    def __init__(self):
        self.img = Image.new("RGB", (GRID, GRID), BG)
        self.d = ImageDraw.Draw(self.img)
        self.box(3, 3, 26, 20, BG2)  # wall behind the mascot

    def box(self, x, y, w, h, color):
        if w <= 0 or h <= 0:
            return
        self.d.rectangle([x, y, x + w - 1, y + h - 1], fill=color)

    def desk(self):
        self.box(0, 27, 32, 5, DESK)
        self.box(0, 27, 32, 1, DESK_TOP)

    def clawd(self, y=9, eyes="open", look=0, arms=True, right=0):
        """right: how high the right arm is raised."""
        self.box(8, y, 16, 13, BODY)
        self.box(8, y + 12, 16, 1, SHADE)
        if arms:
            self.box(5, y + 6, 3, 3, BODY)
            if right > 3:  # waving: arm up and out
                self.box(24, y + 4, 3, 3, BODY)
                self.box(26 + right % 2, y + 5 - right, 3, right, BODY)
            else:
                self.box(24, y + 6 - right, 3, 3, BODY)
        for x in (9, 12, 18, 21):  # legs
            self.box(x, y + 13, 2, 27 - y - 13, SHADE)
        for x in (11 + look, 19 + look):
            if eyes == "open":
                self.box(x, y + 3, 2, 4, EYE)
            elif eyes == "down":
                self.box(x, y + 5, 2, 3, EYE)
            else:
                self.box(x - 1, y + 6, 4, 1, EYE)

    def glyph(self, x, y, rows, color):
        for j, row in enumerate(rows):
            for i, c in enumerate(row):
                if c == "#":
                    self.box(x + i, y + j, 1, 1, color)


def typing(i):
    f = Frame()
    # code lines scrolling on the wall
    lines = [(7, TEAL), (11, CREAM), (5, PINK), (9, YELLOW), (12, TEAL), (6, CREAM), (10, PINK), (8, YELLOW)]
    for row in range(3):
        w, color = lines[(row + i // 2) % 8]
        y = 3 + row * 2
        f.box(4 + (row + i // 2) % 3, y, w * 2, 1, color)
    f.desk()
    f.clawd(y=9 + (i // 4) % 2, eyes="shut" if i == 11 else "down", arms=False)
    f.box(8, 20, 16, 8, LAPTOP)
    f.box(8, 20, 16, 1, LAPTOP_HI)
    f.box(15, 23, 2, 2, BODY)
    f.box(6, 28, 20, 1, LAPTOP_HI)
    a, b = i % 2, 1 - i % 2
    f.box(4, 25 - a, 4, 3, BODY)
    f.box(24, 25 - b, 4, 3, BODY)
    return f


def reading(i):
    f = Frame()
    f.desk()
    look = [-1, -1, -1, 0, 0, 0, 1, 1, 1, 1, -1, -1, 0, 0, 1, 1][i]
    f.clawd(y=8, eyes="shut" if i == 9 else "down", look=look, arms=False)
    f.box(6, 19, 20, 9, "#5b7fc7")
    f.box(7, 18, 9, 9, CREAM)
    f.box(16, 18, 9, 9, CREAM)
    f.box(16, 18, 1, 9, "#c9bda6")
    for r in range(3):
        f.box(9, 20 + r * 2, 5, 1, "#b3a68e")
        f.box(18, 20 + r * 2, 5, 1, "#b3a68e")
    if i in (12, 13, 14):  # turning a page
        f.box(22 - (i - 12) * 4, 16, 4, 10, "#ffffff")
    f.box(4, 22, 3, 3, BODY)
    f.box(25, 22, 3, 3, BODY)
    return f


def thinking(i):
    f = Frame()
    f.desk()
    f.clawd(y=13 + (i // 8), eyes="shut" if i == 6 else "open", look=1, right=3)
    f.box(12, 2, 17, 7, CREAM)
    f.box(11, 3, 19, 5, CREAM)
    f.box(23, 9, 3, 1, CREAM)
    f.box(24, 10, 1, 1, CREAM)
    for n in range(3):
        on = (i // 3) % 5 > n
        f.box(14 + n * 5, 4 - (1 if (i // 2) % 4 == n else 0) + 1, 3, 2, BODY if on else "#d3c6ae")
    return f


def waiting(i):
    f = Frame()
    f.desk()
    wave = [0, 0, 3, 5, 6, 5, 6, 5, 3, 0, 0, 0, 0, 0, 0, 0][i]
    look = [0] * 10 + [-1, -1, -1, 1, 1, 1]
    f.clawd(y=11 - (1 if 3 <= i <= 7 else 0), eyes="shut" if i in (1, 9) else "open", look=look[i], right=wave)
    if i % 8 < 5:  # blinking terminal cursor
        f.box(8, 5, 4, 1, TEAL)
    f.glyph(4, 3, ["#..", ".#.", "#.."], TEAL)
    return f


def sleeping(i):
    f = Frame()
    f.glyph(5, 4, ["..###.", ".##...", "##....", "##....", ".##..#", "..###."], YELLOW)
    for n, (x, y) in enumerate([(14, 5), (18, 8), (26, 5)]):
        if (i // 4 + n) % 3:
            f.box(x, y, 1, 1, CREAM)
    f.desk()
    f.clawd(y=14 + (1 if i >= 8 else 0), eyes="shut")
    z = ["####", "..#.", ".#..", "####"]
    f.glyph(22 + (i // 4) % 2, 11 - i // 4, z, CREAM)
    return f


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for scene in (typing, reading, thinking, waiting, sleeping):
        frames = [scene(i).img.resize((GRID * SCALE,) * 2, Image.NEAREST) for i in range(FRAMES)]
        path = OUT / f"{scene.__name__}.gif"
        frames[0].save(path, save_all=True, append_images=frames[1:], duration=MS, loop=0)
        print(path.name, path.stat().st_size // 1024, "KB")
