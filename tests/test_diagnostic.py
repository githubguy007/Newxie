"""Run one diagnostic cycle on a Mac without accessing USB."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import runpy
import sys


class Bitmap:
    def __init__(self, w, h, colors):
        assert (w, h, colors) == (135, 240, 8)
        self.fill(0)

    def fill(self, color):
        self.data = bytearray([color]) * (135*240)


def fill_region(bitmap, x, y, right, bottom, color):
    assert 0 <= x < right <= 135 and 0 <= y < bottom <= 240
    for row in range(y, bottom):
        bitmap.data[row*135+x:row*135+right] = bytes([color]) * (right-x)


class Display:
    width, height, rotation = 135, 240, 180

    def __init__(self):
        self.frames = []
        self.brightness = 0.0

    def refresh(self, minimum_frames_per_second):
        assert not self.auto_refresh and minimum_frames_per_second == 0
        assert self.brightness == 1.0
        self.frames.append(bytes(self.root_group[0].data))
        return True


class Done(Exception):
    pass


def pause(seconds):
    if seconds == 8 and len(screens[0].frames) > 1:
        raise Done


screens = [Display() for _ in range(9)]
modules = dict(board=SimpleNamespace(DISPLAYS=tuple(screens)),
               displayio=SimpleNamespace(Bitmap=Bitmap, Palette=lambda n: [0]*n,
               Group=list, TileGrid=lambda b, pixel_shader: b),
               bitmaptools=SimpleNamespace(fill_region=fill_region))
with patch.dict(sys.modules, modules), patch("time.sleep", pause), patch("builtins.print"):
    try:
        runpy.run_path(str((Path(__file__).resolve().parents[1]/"tools/diagnostic.py")))
    except Done:
        pass
assert len({d.frames[0] for d in screens}) == 9
for i, screen in enumerate(screens):
    frames = screen.frames
    assert len(frames) == (56 if i == 0 else 26)
    assert frames[0] == frames[4] == frames[-1]
    assert frames[1:4] == [bytes([c])*32400 for c in (2, 3, 4)]
    assert frames[0][9*135+67] == 5
    assert [frames[0][215*135+x] for x in (20, 60, 100)] == [2, 3, 4]
print("PASS: nine distinct cards, bounds, color sequence, frame counts and restoration")
