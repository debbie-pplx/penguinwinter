# Penguin Winter

A winter-themed Chubby Penguin arcade game for the Arduino UNO R3 and 16×2 LCD Keypad Shield.

## Features

- Double-wide (`10×8` pixel) Chubby Penguin sprite with hopping animation
- Icebergs (bottom row), snowflakes (top row), and bonus fish (`+5` points)
- Live score and session high-score tracking

## Controls

- **UP / SELECT** on the title screen: Start game
- **UP**: Hop to the top row over icebergs
- **DOWN**: Waddle on the bottom row under snowflakes
- **SELECT**: Toggle rows / retry after game over

## Build & Flash (`arduino-cli`)

```bash
arduino-cli lib install "LiquidCrystal"
arduino-cli compile --fqbn arduino:avr:uno .
arduino-cli upload -p /dev/cu.usbmodem11301 --fqbn arduino:avr:uno .
```
