# CrosshairVibe

A standalone Windows crosshair customizer and transparent overlay.

Maintained by **VibexC**.

## Download

Download the latest `CrosshairVibe-Release.zip` from this repository, extract it, then run `Start_CrosshairVibe.bat`.

## Features

- Pixel-art crosshair editor with 4×4, 8×8, 16×16 and 32×32 grids.
- Live overlay preview while drawing or erasing.
- Grid brightness adjusts both grid lines and the background checkerboard.
- Pixel recoloring, outline color and adjustable outline thickness.
- Crosshair size, scale and transparency controls.
- Preview galleries grouped by grid size, with per-crosshair delete and keybind controls.
- Local JSON library for bundled and user-created crosshairs.
- Import checks for new PNGs and legacy JSON files without restarting.
- Clipboard crosshair-code export and import.

## Requirements

- Windows 10/11
- Python 3.11 or newer

## Run

1. Download and extract `CrosshairVibe-Release.zip`.
2. Run `Start_CrosshairVibe.bat`.

The launcher installs missing requirements and starts the GUI without leaving a CMD window open. Startup output is logged under `%LOCALAPPDATA%\\CrosshairVibe\\launcher.log`.

## Build an EXE

Run `Build_EXE.bat`. The script converts `crosshairvibe.svg` into a multi-resolution Windows icon and embeds it in the executable, which is created in `dist\\CrosshairVibe.exe`. Build output is saved to `build.log`.

The application window uses the scalable `crosshairvibe.svg` icon. `make_icon.py` generates the temporary `.ico` file needed by PyInstaller, so the binary icon does not need to be stored in the repository.\n\n## Local data

`%LOCALAPPDATA%\\CrosshairVibe\\` stores the crosshair library, PNG previews and settings.

## License

MIT. The original copyright notice for uzpj is retained; modifications in this release are attributed to VibexC. See `LICENSE` in the release ZIP.