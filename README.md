# Newxie split-flap clock

Created by [Jeremy Behrle](https://github.com/githubguy007) in December 2026 with development assistance from OpenAI Codex. [Project history and credits](CREDITS.md)

A nine-display desk clock for the [Adafruit Newxie Nine](https://www.adafruit.com/product/6581). Six digits and two separators show local time. A ninth panel shows the time of day above a small status lamp. ИН-14 uses 24-hour time. All other themes use 12-hour time with A/P.

![Imperial theme at 12 hours, 48 minutes and 36 seconds PM](themes/imperial/preview.png)

**Start with v22.** It runs from internal flash and can preload animation frames from a microSD card. The clock was tested with CircuitPython 11.0.0 on an ESP32-S3 and nine 135 × 240 displays. These images are software previews.

## Install

1. Use a Newxie Nine running CircuitPython. Check that `boot_out.txt` identifies `adafruit_newxie_nine`. Back up the entire CIRCUITPY volume, including hidden files, to a private location and verify the copy. Keep that backup outside Git.
2. From the repository root on your computer, run `python3 package_clock.py`. It assembles the tested files under `dist/` without accessing a board. Python 3.9 or later suffices.
3. Copy the contents of `dist/CIRCUITPY/lib/` into the board's `lib/` folder. Copy the two `.bin` and five `.pak` files to the root of CIRCUITPY. Preserve existing settings and unrelated files.
4. Configure Wi-Fi as described below. Install `dist/CIRCUITPY/boot.py` (merge with any existing startup script), then copy `dist/CIRCUITPY/code.py` last. Safely eject and power cycle to activate the boot script. It blanks all nine panels before loading assets. A flash before CircuitPython starts is outside the script’s control.
5. Optionally copy the whole `dist/NEWXIE14/` folder to the root of a FAT32 microSD card. Eject it safely, turn the clock off, insert the card and reconnect power. A 32 GB card was tested. Leave the board's existing `sd/` mount directory in place.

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

### Choose a timezone

Hold two widely separated pads together for two seconds, then release both. Each hold advances one step through **Eastern → Central → Mountain → Pacific → Alaska → Hawaii → Arizona → UTC → Eastern**. Use the two end pads to avoid adjacent touches. The clock saves the selection independently of the theme in NVM bytes 8–15. The first five presets use US daylight saving rules. Hawaii, Arizona (Phoenix) and UTC keep fixed offsets.

Over USB serial at 115200 baud, send `TZ` to check the selection or `TZ PACIFIC` to select a preset by name. End each command with a newline. A zone change updates the displayed time without adjusting UTC or reconnecting to Wi-Fi.

### Offline sync

For offline use, send a newline-terminated UTC command such as `UTC 2026 12 13 01 08 30` over USB serial at 115200 baud. Replace the sample with the current UTC year, month, day, hour, minute and second. The clock reports `UTC accepted`. This updates the RTC and leaves the network indicator independent.

## Change themes

Hold a capacitive pad in front of a display for about one second, then release. Allow a few seconds for loading. Each hold cycles **Imperial → Rebel → Freighter → Nixie → ИН-14 → Neon Run → Imperial**. After the selected theme finishes loading, the clock remembers it across restarts. Imperial is the default when no valid selection is available. USB serial also accepts `NEXT_THEME` followed by a newline.

The preference uses the first eight bytes of CircuitPython nonvolatile memory. It is separate from the SD card and Wi-Fi settings. The clock skips unchanged writes and leaves unrelated records alone.

### Rebel

![Rebel stencil numerals and round amber lamps](themes/rebel/preview.png)

### Freighter

![Freighter with amber numerals and cyan separators](themes/freighter/preview.png)

### Nixie

![Nixie theme with orange wire numerals in glass](themes/nixie/preview.png)

The fourth theme has a wire glow transition and no flap seams. The clock loads it directly from `nixie.pak` on internal flash. No additional SD files are required.

### ИН-14

![Soviet-style tubes with brass sockets and Cyrillic stamps](v22/preview.png)

Hold one pad for a second from Nixie to switch to ИН-14. The artwork in `in14.pak` adds a pinched glass tip, a fine anode mesh and a tighter upper bend on the 5 and a softer lower bend on the 2. The ten wires sit at different depths. Unlit wires in front catch the glow and cast narrow shadows across the lit digit. The ninth tube has four Cyrillic wires. The letter follows the selected local timezone.

![Night, morning, day and evening](v22/periods.png)

| Local time | Letter | Meaning |
| --- | --- | --- |
| 22:00–03:59 | Н | Ночь · Night |
| 04:00–11:59 | У | Утро · Morning |
| 12:00–17:59 | Д | День · Day |
| 18:00–21:59 | В | Вечер · Evening |

The revised digits follow [Omnixie’s ИН-14 photographs](https://omnixie.cn/museum/in-14/). [Compare the 2 and 5](v22/bends.png) with v21 on the left and v22 on the right.

For an upgrade from v20 or v21, back up the board, copy `v22/in14.pak` to its root and then replace `code.py` with `v22/code.py`. Keep the v20 boot script.

### Both Nixie themes

At the top of each hour, the six numeric tubes dim in sequence, cycle through 0–9 and settle on the current time. The colon dots alternate, go dark briefly and relight together. The ninth tube cycles through A and P on Nixie or Н, У, Д and В on ИН-14, briefly goes dark and returns to the current letter. The Wi-Fi lamp continues to show network status. The cycle takes about 3.45 seconds. Between exercises both colons brighten slightly for 180 ms each second. Ordinary digit changes leave a faint 80 ms afterglow. This is a visual simulation with no measured burn-in protection.

**Double-tap the same pad** to run the exercise on demand, leaving less than 0.4 seconds between taps. Holding a pad for one second still changes themes. The USB command `EXERCISE` followed by a newline also triggers the sequence in either tube theme.

### Neon Run

![Arcade clock with gold digits, cyan hovercraft and pink lights](themes/arcade/preview.png)

The sixth theme uses pixel numerals and a comet that travels across all nine displays. It loads from `arcade.pak` in internal flash. The serial console calls it `arcade`.

## Motion and storage

Each flap has a moving shadow, a bright edge and a small rebound. On a carry the seconds lead and two flaps can move at once. Larger carries skip the rebound to finish before the next second.

The clock mounts the optional card read-only and checks each frame bank against the SHA-256 digest in [v22/code.py](v22/code.py). Missing or corrupt banks trigger on-board generation. Each split-flap theme has 90 strips totaling 994,160 bytes. Playback uses RAM in both modes.

| Measured on one Newxie Nine | Time |
| --- | --- |
| Prepare frames on the board | 3.1–3.5 s |
| Prepare from microSD, 1-bit at 10 MHz | 1.5–1.6 s |
| Single digit, steady state | About 232 ms |
| Two-digit carry | About 338 ms |

Four-bit SD reads intermittently failed at 10 and 20 MHz on this unit. The shipped configuration uses one bit at 10 MHz. Look for `frames SD` or `frames CPU` in the serial console. The command `CPU_THEME` advances one theme using on-board generation for comparison.

## Development

The numbered folders preserve development snapshots. Only v22 is the current application. The [packaging script](package_clock.py) lists the exact files for a working installation.

| Versions | Changes |
| --- | --- |
| v01–v05 | Display diagnostic, single flap, nine-panel timing and motion tuning |
| v06–v10 | Clock logic, overlapping carries, Wi-Fi time and status lamp |
| v11–v12 | Instrument artwork, shadows, rebound and startup sequence |
| v13–v14 | Touch themes and optional SD frame cache |
| v15 | Nixie tubes with independently illuminated wire numerals |
| v16 | Neon Run arcade clock with a continuous animated lane |
| v17 | Restore the last successfully loaded theme on startup |
| v18 | Nixie afterglow and hourly or double-tap digit exercise |
| v19 | Pulsing Nixie separators and a nine-tube exercise |
| v20 | Early display blanking and persistent timezone selection |
| v21 | ИН-14 tube theme |
| v22 | ИН-14 with 24-hour time and Cyrillic day periods |

Run these checks from the repository root with standard Python. The first three cover a simulated display cycle, lamp state transitions and the hold gesture. The remaining checks verify SD strips, the Nixie glow palette, arcade animation, theme memory and Nixie exercise timing.

```sh
python3 v01/test_local.py
python3 v12/test_light.py
(cd v13 && python3 test_hold.py)
(cd v14 && python3 test_bank.py)
python3 v15/test_nixie.py
python3 v16/test_arcade.py
python3 v17/test_memory.py
python3 v18/test_exercise.py
python3 v19/test_exercise.py
python3 v20/test_exercise.py
python3 v20/test_clock.py
python3 v21/test_in14.py
python3 v22/test_in14.py
python3 v22/test_exercise.py
```

To regenerate artwork and packed frames from the included base assets, use a clean checkout and run the following in order.

```sh
python3 v11/build.py
python3 themes/build.py
(cd v13 && python3 pack.py)
python3 v14/build.py
python3 themes/nixie/build.py
python3 themes/in14/build.py
python3 v22/build.py
python3 themes/arcade/build.py
(cd v14 && python3 test_bank.py)
python3 v15/test_nixie.py
python3 v16/test_arcade.py
python3 v17/test_memory.py
python3 v18/test_exercise.py
python3 v19/test_exercise.py
python3 v20/test_exercise.py
python3 v20/test_clock.py
python3 v21/test_in14.py
python3 v22/test_in14.py
python3 v22/test_exercise.py
```

The Freighter design uses the included v02 and v06 raster assets. Their optional Swift generators use macOS CoreText and DIN Condensed Bold. Run each from its own version directory. Font rendering can vary by system. After intentional artwork changes, review the previews, update the expected digests in the firmware using the build output and retest before packaging.

## Privacy

Wi-Fi values belong only on the device. Never commit a board dump, credentials, a serial capture or a backup. Review staged changes before pushing. The package contains no settings file.

## License and credits

Copyright © 2026 Jeremy Behrle. The [MIT license](LICENSE) covers the original software. See [CREDITS.md](CREDITS.md) for project dates, contributors, visual references and the separate treatment of artwork and third-party materials.

The bundled Adafruit [NTP](v09/LICENSE-NTP) and [MPR121](v13/lib/LICENSE-MPR121) drivers retain their MIT notices. Their upstream projects are [Adafruit CircuitPython NTP](https://github.com/adafruit/Adafruit_CircuitPython_NTP) and [Adafruit CircuitPython MPR121](https://github.com/adafruit/Adafruit_CircuitPython_MPR121).
