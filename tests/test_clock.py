"""Run the firmware clock and touch logic without CircuitPython hardware."""
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

os.environ["TZ"] = "UTC"
time.tzset()
source = (Path(__file__).resolve().parents[1]/"firmware/code.py").read_text()
compile(source, "code.py", "exec")
exec(source[source.index("ZONES ="):source.index("class StatusLight:")])
memory = bytearray(b"NXCLK1\x04\xfb" + bytes(8) + b"other")
sys.modules["microcontroller"] = SimpleNamespace(nvm=memory)
assert saved_zone() == 0
for i, city in enumerate(("America/New_York", "America/Chicago", "America/Denver",
                          "America/Los_Angeles", "America/Anchorage", "Pacific/Honolulu",
                          "America/Phoenix", "UTC")):
    command = ("TZ " + ZONES[i][0] + "\n").encode()
    port = SimpleNamespace(in_waiting=len(command), read=lambda n: command)
    assert sync_usb(port, []) and saved_zone() == zone == i
    reference = ZoneInfo(city)
    for year in (2026, 2027, 2028, 2030):
        for month, days in ((3, range(7, 17)), (11, range(1, 9))):
            start = int(datetime(year, month, 1, tzinfo=timezone.utc).timestamp())
            for day in days:
                for hour in range(24):
                    for delta in (-1, 0):
                        stamp = start + (day-1)*86400 + hour*3600 + delta
                        expected = datetime.fromtimestamp(stamp, reference)
                        assert local_clock(stamp)[:6] == expected.timetuple()[:6], (city, expected)
                        assert layout(stamp)[8] == (11 if expected.hour < 12 else 12)
assert memory[:8] == b"NXCLK1\x04\xfb" and memory[16:] == b"other"
memory[15] ^= 1
assert saved_zone() == 0
memory[8:16] = b"occupied"
set_zone(2)
assert memory[8:16] == b"occupied"
exec(source[source.index("class Touch:"):source.index("class Panel:")])
board = SimpleNamespace(I2C=lambda: None)
mask = 0
sys.modules["adafruit_mpr121"] = SimpleNamespace(
    MPR121=lambda bus: SimpleNamespace(touched=lambda: mask))
touch = Touch()
time = SimpleNamespace(monotonic=lambda: stamp)
for stamp, mask in [(0,0), (.1,1), (.2,257), (1.3,257), (2.3,257), (5,257),
                    (6,1), (8,1), (9,0), (10,3), (13,3), (14,0)]:
    assert not touch.held() and not touch.double
    assert touch.zone_next == (stamp == 2.3)
print("PASS timezones, DST, NVM isolation and two-pad hold")
