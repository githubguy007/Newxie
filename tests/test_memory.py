"""Exercise the firmware record functions with a simulated NVM."""
from pathlib import Path
from types import SimpleNamespace
import sys

source = (Path(__file__).resolve().parents[1]/"firmware/code.py").read_text()
exec(source[source.index("THEMES ="):source.index("def paint")])

class Memory(bytearray):
    writes = 0

    def __setitem__(self, key, value):
        self.writes += 1
        super().__setitem__(key, value)

memory = Memory(b"\xff"*8 + b"untouched")
device = SimpleNamespace(nvm=memory)
sys.modules['microcontroller'] = device
assert saved_theme() == 0
for i, theme in enumerate(THEMES):
    remember(theme)
    assert saved_theme() == i
    remember(theme)
    assert memory.writes == i+1 and memory[8:] == b"untouched"
THEMES = tuple(reversed(THEMES))
assert THEMES[saved_theme()] == 'arcade'
THEMES = tuple(reversed(THEMES))
memory[7] ^= 1
assert saved_theme() == 0
memory[:8] = MARK + bytes((9, 246))
assert saved_theme() == 0
memory[:8] = b"reserved"
remember("rebel")
assert memory[:8] == b"reserved" and saved_theme() == 0
device.nvm = None
remember("rebel")
assert saved_theme() == 0
print("PASS all themes, repeated saves, reordering, damaged, unknown, occupied and unavailable memory")
