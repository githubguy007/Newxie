"""Hide uninitialized TFT memory as early as CircuitPython allows."""
import board

for screen in board.DISPLAYS:
    screen.brightness = 0.0
    screen.auto_refresh = False

# A full black frame also covers the handoff to code.py on VM reset.
import displayio

black = displayio.Bitmap(1, 1, 2)
palette = displayio.Palette(2)
palette[0] = 0
for screen in board.DISPLAYS:
    group = displayio.Group(scale=240)
    group.append(displayio.TileGrid(black, pixel_shader=palette))
    screen.root_group = group
    if not screen.refresh(minimum_frames_per_second=0):
        print("Boot clear skipped")
print("Cleared displays", len(board.DISPLAYS))
