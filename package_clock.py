"""Assemble v22 from an explicit list. No board access or local settings."""
from pathlib import Path
from shutil import copyfile

ROOT = Path(__file__).resolve().parent
BOARD = {
    "lib/LICENSE-Newxie": "LICENSE",
    "lib/CREDITS.md": "CREDITS.md",
    "boot.py": "v20/boot.py",
    "code.py": "v22/code.py",
    "in14.pak": "v22/in14.pak",
    "arcade.pak": "v16/arcade.pak",
    "nixie.pak": "v15/nixie.pak",
    "cards.bin": "v11/cards.bin",
    "symbols.bin": "v11/symbols.bin",
    "rebel.pak": "v13/rebel.pak",
    "freighter.pak": "v13/freighter.pak",
    "lib/adafruit_ntp.py": "v09/lib/adafruit_ntp.py",
    "lib/LICENSE-NTP": "v09/LICENSE-NTP",
    "lib/adafruit_mpr121.py": "v13/lib/adafruit_mpr121.py",
    "lib/LICENSE-MPR121": "v13/lib/LICENSE-MPR121",
}


def package():
    files = {"CIRCUITPY/" + name: source for name, source in BOARD.items()}
    for theme in ("imperial", "rebel", "freighter"):
        name = "NEWXIE14/" + theme + ".bin"
        files[name] = "v14/" + name
    for name, source in files.items():
        target = ROOT / "dist" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        copyfile(ROOT / source, target)
    print("Built dist/CIRCUITPY and dist/NEWXIE14")


if __name__ == "__main__":
    package()
