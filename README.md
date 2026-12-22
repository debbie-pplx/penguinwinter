# Penguin Winter

A Winter Penguin arcade game for the Arduino UNO R3 and 16×2 LCD Keypad Shield.

## Features

- Double-wide (`10×8` pixel) Winter Penguin sprite that keeps its shape in both rows
- Reach `100` points to win; speed, spacing and win score are set at the top of `penguinwinter.ino`
- Icebergs (bottom row), snowflakes (top row), and bonus fish (`+5` points)
- Live score and session high-score tracking

## How to play

- Iceberg (bottom row): hop up to avoid it, or it's game over
- Snowflake (top row): drop down to avoid it, or it's game over
- Fish (either row): eat it for `+5` points
- Reach `100` points to win

The title screen rotates through these instructions, and each countdown shows an icon reminder.

## Controls

- **UP / SELECT** on the title screen: Start game
- **UP**: Hop to the top row over icebergs
- **DOWN**: Waddle on the bottom row under snowflakes
- **SELECT**: Toggle rows / play again after a win or game over

## Build & Flash (`arduino-cli`)

```bash
arduino-cli lib install "LiquidCrystal"
arduino-cli compile --fqbn arduino:avr:uno .
arduino-cli upload -p /dev/cu.usbmodem11301 --fqbn arduino:avr:uno .
```

## 3D-Printed Enclosure

The printable Winter Penguin v14 enclosure lives in `enclosure/`:

- `enclosure/stl/` — Ready-to-print STL files for the Bambu Lab P2S, including the tilted 3-toe feet (`6-Feet-3toe.stl`) and deeper wire-fit port lid (`9-Port-lid-wire.stl`)
- `enclosure/cad/` — Parametric Python CAD scripts (`penguin14.py`, `feet3_build.py`, `lid_wire_build.py`, and helpers)
- `enclosure/images/` — Render previews and 4-step visual assembly guide
- `enclosure/START-HERE.md` — Print settings, M3 × 30 mm screw guide, and assembly notes

