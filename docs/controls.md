# Clock controls and themes

[Newxie](../README.md) · [Installation](install.md) · [Controls](controls.md) · [Development](development.md)

## Time and timezone

### Choose a timezone

Hold two widely separated pads together for two seconds, then release both. Each hold advances one step through **Eastern → Central → Mountain → Pacific → Alaska → Hawaii → Arizona → UTC → Eastern**. Use the two end pads to avoid adjacent touches. The clock saves the selection independently of the theme in NVM bytes 8–15. The first five presets use US daylight saving rules. Hawaii, Arizona (Phoenix) and UTC keep fixed offsets.

Over USB serial at 115200 baud, send `TZ` to check the selection or `TZ PACIFIC` to select a preset by name. End each command with a newline. A zone change updates the displayed time without adjusting UTC or reconnecting to Wi-Fi.

### Offline sync

For offline use, send a newline-terminated UTC command such as `UTC 2026 12 13 01 08 30` over USB serial at 115200 baud. Replace the sample with the current UTC year, month, day, hour, minute and second. The clock reports `UTC accepted`. This updates the RTC and leaves the network indicator independent.

## Change themes

Hold a capacitive pad in front of a display for about one second, then release. Allow a few seconds for loading. Each hold cycles **Imperial → Rebel → Freighter → Nixie → ИН-14 → Neon Run → Imperial**. After the selected theme finishes loading, the clock remembers it across restarts. Imperial is the default when no valid selection is available. USB serial also accepts `NEXT_THEME` followed by a newline.

The preference uses the first eight bytes of CircuitPython nonvolatile memory. It is separate from the SD card and Wi-Fi settings. The clock skips unchanged writes and leaves unrelated records alone.

### Imperial

![Imperial split-flap display](../themes/imperial/preview.png)

### Rebel

![Rebel stencil numerals and round amber lamps](../themes/rebel/preview.png)

### Freighter

![Freighter with amber numerals and cyan separators](../themes/freighter/preview.png)

### Nixie

![Nixie theme with orange wire numerals in glass](../themes/nixie/preview.png)

The fourth theme has a wire glow transition and no flap seams. The clock loads it directly from `nixie.pak` on internal flash. No additional SD files are required.

### ИН-14

![Soviet-style tubes with brass sockets and Cyrillic stamps](../themes/in14/preview.png)

Hold one pad for a second from Nixie to switch to ИН-14. The artwork in `in14.pak` adds a pinched glass tip, a fine anode mesh and a tighter upper bend on the 5 and a softer lower bend on the 2. The ten wires sit at different depths. Unlit wires in front catch the glow and cast narrow shadows across the lit digit. The ninth tube has four Cyrillic wires. The letter follows the selected local timezone.

![Night, morning, day and evening](../themes/in14/periods.png)

| Local time | Letter | Meaning |
| --- | --- | --- |
| 22:00–03:59 | Н | Ночь · Night |
| 04:00–11:59 | У | Утро · Morning |
| 12:00–17:59 | Д | День · Day |
| 18:00–21:59 | В | Вечер · Evening |

The revised digits follow [Omnixie’s ИН-14 photographs](https://omnixie.cn/museum/in-14/). [Compare the 2 and 5](../themes/in14/bends.png) with v21 on the left and v22 on the right.

For an upgrade from v20 or v21, back up the board, copy `dist/CIRCUITPY/in14.pak` to its root and then replace `code.py` with `dist/CIRCUITPY/code.py`. Keep the v20 boot script.

### Both Nixie themes

At the top of each hour, the six numeric tubes dim in sequence, cycle through 0–9 and settle on the current time. The colon dots alternate, go dark briefly and relight together. The ninth tube cycles through A and P on Nixie or Н, У, Д and В on ИН-14, briefly goes dark and returns to the current letter. The Wi-Fi lamp continues to show network status. The cycle takes about 3.45 seconds. Between exercises both colons brighten slightly for 180 ms each second. Ordinary digit changes leave a faint 80 ms afterglow. This is a visual simulation with no measured burn-in protection.

**Double-tap the same pad** to run the exercise on demand, leaving less than 0.4 seconds between taps. Holding a pad for one second still changes themes. The USB command `EXERCISE` followed by a newline also triggers the sequence in either tube theme.

### Neon Run

![Arcade clock with gold digits, cyan hovercraft and pink lights](../themes/arcade/preview.png)

The sixth theme uses pixel numerals and a comet that travels across all nine displays. It loads from `arcade.pak` in internal flash. The serial console calls it `arcade`.
