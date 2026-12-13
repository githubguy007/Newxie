# Newxie split-flap clock credits

[Jeremy Behrle](https://github.com/githubguy007) created the clock and directed its design and hardware testing. OpenAI Codex assisted with development, artwork generation, tests and documentation.

## Project history

- **December 12, 2026** — The [first repository snapshot](https://github.com/githubguy007/Newxie/commit/25b781a) preserved versions 1–14. Development reached v19 that day.
- **December 13, 2026** — Versions 20–22 added startup blanking, timezone selection and the ИН-14 theme. [Version 22](https://github.com/githubguy007/Newxie/commit/b9423ce) introduced 24-hour time and Cyrillic day periods.

## Software and hardware

Copyright © 2026 Jeremy Behrle. The project’s MIT license covers its original software, including the firmware, build scripts and tests. The repository contains the full license in `LICENSE`. Packaged installations include it as `lib/LICENSE-Newxie`.

The clock runs [CircuitPython](https://circuitpython.org/) on the [Adafruit Newxie Nine](https://www.adafruit.com/product/6581). The two bundled drivers retain their own MIT licenses and source headers.

| Driver | Source credit | Bundled notice |
| --- | --- | --- |
| [Adafruit CircuitPython NTP](https://github.com/adafruit/Adafruit_CircuitPython_NTP) | Scott Shawcroft for Adafruit Industries, 2022 | `LICENSE-NTP` credits Brent Rubell for Adafruit Industries, 2019 |
| [Adafruit CircuitPython MPR121](https://github.com/adafruit/Adafruit_CircuitPython_MPR121) | Tony DiCola for Adafruit Industries, 2017 | `LICENSE-MPR121` credits Adafruit Industries, 2017 |

## Artwork and references

- [Omnixie’s ИН-14 museum photographs](https://omnixie.cn/museum/in-14/) guided the hand-plotted numeral shapes. The clock renders the wires from paths. The photographs are not bundled.
- [Unicode CLDR’s Russian date and time charts](https://unicode.org/cldr/charts/50/verify/dates/ru.html) informed the local time ranges for night, morning, day and evening. The clock represents them with Н, У, Д and В.
- The Freighter artwork uses rasterized DIN Condensed Bold glyphs. The optional v02 and v06 Swift generators use Apple CoreText on macOS. No font files are distributed.

The project’s MIT grant excludes artwork, including previews and rendered assets in `.bin` and `.pak` files. It grants no rights to third-party fonts, photographs or other reference materials.
