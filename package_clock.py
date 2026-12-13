"""Assemble the clock from an explicit list. No board access or local settings."""
from pathlib import Path
from shutil import copyfile
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
BOARD = {
    "lib/LICENSE-Newxie": "LICENSE",
    "lib/CREDITS.md": "CREDITS.md",
    "boot.py": "firmware/boot.py",
    "code.py": "firmware/code.py",
    "in14.pak": "firmware/assets/in14.pak",
    "arcade.pak": "firmware/assets/arcade.pak",
    "nixie.pak": "firmware/assets/nixie.pak",
    "cards.bin": "firmware/assets/cards.bin",
    "symbols.bin": "firmware/assets/symbols.bin",
    "rebel.pak": "firmware/assets/rebel.pak",
    "freighter.pak": "firmware/assets/freighter.pak",
    "lib/adafruit_ntp.py": "firmware/lib/adafruit_ntp.py",
    "lib/LICENSE-NTP": "firmware/lib/LICENSE-NTP",
    "lib/adafruit_mpr121.py": "firmware/lib/adafruit_mpr121.py",
    "lib/LICENSE-MPR121": "firmware/lib/LICENSE-MPR121",
}


def package():
    files = {"CIRCUITPY/" + name: source for name, source in BOARD.items()}
    for theme in ("imperial", "rebel", "freighter"):
        name = "NEWXIE14/" + theme + ".bin"
        files[name] = "sd/" + name
    for name, source in files.items():
        target = ROOT / "dist" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        copyfile(ROOT / source, target)
    # Never include unrelated files left in dist by a previous installation.
    with ZipFile(ROOT / "dist/Newxie.zip", "w", compression=ZIP_DEFLATED) as archive:
        for name in sorted(files):
            archive.write(ROOT / "dist" / name, name)
    print("Built dist/CIRCUITPY, dist/NEWXIE14 and dist/Newxie.zip")


if __name__ == "__main__":
    package()
