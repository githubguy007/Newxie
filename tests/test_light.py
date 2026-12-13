"""Exercise the three J9 lens states without Wi-Fi credentials."""
from pathlib import Path
from types import SimpleNamespace as NS
import sys
import time as host_time

class Palette(list):
    def __init__(self, count):
        super().__init__([0]*count)
    def make_transparent(self, i):
        assert i == 0

displayio = NS(Bitmap=lambda *args: {}, Palette=Palette, TileGrid=lambda b, **kw: b)
os = NS(getenv=lambda key: "test")
time = NS(monotonic=lambda: tick)
rtc = NS(RTC=lambda: NS())
radio = NS(connected=True)
def fail(*args, **kw):
    raise OSError
radio.connect = fail
client = NS(datetime=host_time.gmtime(1800000000))
sys.modules.update(wifi=NS(radio=radio), socketpool=NS(SocketPool=lambda r: 1),
                   adafruit_ntp=NS(NTP=lambda *args, **kw: client))
source = (Path(__file__).resolve().parents[1]/"firmware/code.py").read_text()
exec(source[source.index("class StatusLight"):source.index("def run()")])
display = NS(root_group=[])
events = []
def refresh(d):
    events.append(light.palette[5])
light = StatusLight(display)
assert len(display.root_group) == 1 and set(display.root_group[0].values()) == set(range(1,8))
network = NetworkClock(light)
for tick, connected, expected in [(0, True, "green"), (1, False, "red"),
                                  (11, False, "red"), (12, True, "amber"),
                                  (71, True, "green"), (72, True, "green")]:
    radio.connected = connected
    network.poll()
    assert light.state == expected and light.palette[5] == light.colors[expected][1]
assert len(events) == 7
print("PASS: sync, disconnection, retry, reconnection, resync and idle")
