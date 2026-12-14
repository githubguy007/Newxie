# How Newxie works

[Newxie](../README.md) · [Installation](install.md) · [Controls](controls.md) · [Development](development.md)

## Motion and storage

Each flap has a moving shadow, a bright edge and a small rebound. On a carry the seconds lead and two flaps can move at once. Larger carries skip the rebound to finish before the next second.

The clock mounts the optional card read-only and checks each frame bank against the SHA-256 digest in [firmware/code.py](../firmware/code.py). Missing or corrupt banks trigger on-board generation. Each split-flap theme has 90 strips totaling 994,160 bytes. Playback uses RAM in both modes.

| Measured on one Newxie Nine | Time |
| --- | --- |
| Prepare frames on the board | 3.1–3.5 s |
| Prepare from microSD, 1-bit at 10 MHz | 1.5–1.6 s |
| Single digit, steady state | About 232 ms |
| Two-digit carry | About 338 ms |

Four-bit SD reads intermittently failed at 10 and 20 MHz on this unit. The shipped configuration uses one bit at 10 MHz. Look for `frames SD` or `frames CPU` in the serial console. The command `CPU_THEME` advances one theme using on-board generation for comparison.

## Development

To build an installable ZIP from the checked-in assets, run `python3 package_clock.py` from the repository root with Python 3.9 or later. The script writes to `dist/` on your computer. Follow the [installation guide](install.md) to deploy it.

The [changelog](../CHANGELOG.md) records the development milestones. The [v22 tag](https://github.com/githubguy007/Newxie/tree/v22) preserves the original numbered folders. Version 1.0.0 uses the same firmware, so the USB console still reports `v22`.

| Directory | Contents |
| --- | --- |
| [firmware](../firmware) | CircuitPython startup, clock, bundled drivers and display assets |
| [themes](../themes) | Six theme designs, previews and artwork generators |
| [sd/NEWXIE14](../sd/NEWXIE14) | Optional microSD frame banks in the layout expected by the clock |
| [tools](../tools) | Rebuild scripts and the standalone nine-display diagnostic |
| [tests](../tests) | Hardware simulations and asset checks |

Run the tests from the repository root on a computer with Python 3.9 or later, a timezone database and `time.tzset` support. Each test runs in its own process. The suite checks the diagnostic, touch controls, timezone transitions, network lamp, saved preferences, artwork and animation timing.

```sh
python3 tests/run.py
```

To regenerate all artwork and frame banks from the included sources, run the following in a clean checkout. Review changes before committing. The [packaging script](../package_clock.py) explicitly lists the files to install and also creates `dist/Newxie.zip`.

```sh
python3 tools/rebuild.py
python3 tests/run.py
python3 package_clock.py
```

Freighter uses the raster inputs in [themes/freighter/base](../themes/freighter/base). Its optional Swift generators use macOS CoreText and DIN Condensed Bold. Run them from that directory only when replacing those inputs. Font rendering can vary by system. After intentional frame changes, review the previews, update the SHA-256 digests in the firmware and retest.

## Privacy

Wi-Fi values belong only on the device. Never commit a board dump, credentials, a serial capture or a backup. Review staged changes before pushing. The package contains no settings file.
