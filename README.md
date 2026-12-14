# Newxie

A CircuitPython desk clock for the [Adafruit Newxie Nine](https://www.adafruit.com/product/6581). Watch the seconds flip, switch to glowing wire numerals, or follow a comet across all nine displays.

![Imperial split-flap clock counting through ten seconds](docs/imperial.gif)

*Software preview of Imperial, the default theme. The ninth display shows AM or PM and a network status lamp.*

**[Download v1.0.0 ZIP](https://github.com/githubguy007/Newxie/releases/download/v1.0.0/Newxie-v1.0.0.zip)** · [Install the clock](docs/install.md) · [Touch and USB controls](docs/controls.md) · [Release notes](CHANGELOG.md)

## Six themes

Hold any touch pad for one second and release to switch themes. The clock remembers your choice after a restart.

| Imperial | Rebel |
| --- | --- |
| ![Ivory split flaps on graphite](themes/imperial/preview.png) | ![Stencil numerals with amber lamps](themes/rebel/preview.png) |
| **Freighter** | **Nixie** |
| ![Amber digits with cyan separators](themes/freighter/preview.png) | ![Glowing orange wire numerals](themes/nixie/preview.png) |
| **ИН-14** | **Neon Run** |
| ![24-hour tubes with Cyrillic day periods](themes/in14/preview.png) | ![Gold pixel digits above a neon track](themes/arcade/preview.png) |

Imperial, Rebel and Freighter simulate hinged flaps with a moving shadow and a slight bounce on landing. Double-tap a pad in either tube theme to cycle the wires through all ten digits. ИН-14 uses 24-hour time and marks night, morning, day and evening with [four Cyrillic letters](docs/controls.md#ин-14).

## Get started

1. Back up your entire CIRCUITPY drive, including hidden files, and verify the copy. Keep it private.
2. Unzip the release and follow the [installation guide](docs/install.md). All six themes run from internal flash. An optional microSD card speeds up loading the split-flap themes.
3. Set the time over [Wi-Fi](docs/install.md#set-the-time) or [USB](docs/controls.md#offline-sync). The clock defaults to New York time. Hold the two end pads for two seconds and release to [change timezone](docs/controls.md#choose-a-timezone).

## Build and test

The [development guide](docs/development.md) covers frame timing, storage, tests and rebuilding the artwork. Tested on the Newxie Nine with CircuitPython 11.0.0.

Created by [Jeremy Behrle](https://github.com/githubguy007) with assistance from OpenAI Codex. The [MIT license](LICENSE) covers the original software. See [credits and artwork terms](CREDITS.md) for visual references and third-party notices.
