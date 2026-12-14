# Set up your Newxie Nine

[Newxie](../README.md) · [Installation](install.md) · [Controls](controls.md) · [Development](development.md)

Tested with CircuitPython 11.0.0 on the ESP32-S3 Newxie Nine. The board has nine 135 × 240 TFT displays. A microSD card is optional.

## Install

1. Use a Newxie Nine running CircuitPython. Check that `boot_out.txt` identifies `adafruit_newxie_nine`. Back up the entire CIRCUITPY volume, including hidden files, to a private location and verify the copy. Keep that backup outside Git.
2. Download [Newxie-v1.0.0.zip](https://github.com/githubguy007/Newxie/releases/download/v1.0.0/Newxie-v1.0.0.zip) and unzip it on your computer. Open the extracted folder. You should see `CIRCUITPY/` and `NEWXIE14/`. For a [source build](development.md#development), open `dist/` instead.
3. Merge the contents of `CIRCUITPY/lib/` into the board’s `lib/` folder. Copy the two `.bin` and five `.pak` files from the extracted `CIRCUITPY/` folder to the root of the board. Preserve unrelated files.
4. Configure Wi-Fi as described below or use [USB time sync](controls.md#offline-sync). Install `CIRCUITPY/boot.py` (merge with any existing startup script), then copy `CIRCUITPY/code.py` last. Safely eject and power cycle to activate the boot script. It blanks all nine panels before loading assets. A flash before CircuitPython starts is outside the script’s control.
5. Optionally copy the whole `NEWXIE14/` folder to the root of a FAT32 microSD card. Eject it safely, turn the clock off, insert the card and reconnect power. A 32 GB card was tested. Leave the board's existing `sd/` mount directory in place.

Split-flap themes sweep the registration lamps and show all eights before flipping to local time. Both Nixie themes and Neon Run start directly in their own display modes. If touch support fails on another firmware build, check that `adafruit_bus_device` is available. It was built into the tested firmware.

## Set the time

Create or edit `settings.toml` **on CIRCUITPY only**. Add these two keys with your own 2.4 GHz network details. Preserve any other settings. The empty values below are placeholders.

```toml
CIRCUITPY_WIFI_SSID = ""
CIRCUITPY_WIFI_PASSWORD = ""
```

Restart the board. The clock stores UTC and defaults to New York time, including US daylight saving transitions. It requests time at startup and every six hours. Failed requests retry after one minute, backing off to 15 minutes. The RTC keeps ticking while offline. A cold start without valid time displays dashes.

| J9 lamp | Meaning |
| --- | --- |
| Green | Wi-Fi connected and the last network time sync succeeded |
| Amber | Connecting or waiting for a successful sync |
| Red | Wi-Fi disconnected or unconfigured |


[Choose your timezone and theme](controls.md)
