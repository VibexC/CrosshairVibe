# CrosshairVibe

A standalone Windows crosshair customizer and transparent overlay.

Maintained by **VibexC**.

## Features

- Pixel-art crosshair editor with 4×4, 8×8, 16×16 and 32×32 grids.
- Live overlay preview: drawing or erasing updates the displayed crosshair immediately.
- Grid brightness changes both the grid lines and the dark checkerboard background to improve contrast with white pixels.
- Separate **Pixel color** brush setting and **Change color** action to recolor every existing pixel in the current design at once.
- Outline color and adjustable outline thickness from 0 to 12 pixels in 0.25-pixel increments.
- Crosshair size, scale and transparency controls.
- Preview galleries separated by grid size.
- Every preview tile has a red delete button (including built-in presets) and a **Set** button for its keybind.
- User-created crosshairs appear before pre-generated presets.
- The pre-generated designs are stored in the bundled `preset_library.json` and copied/merged into `%LOCALAPPDATA%\\CrosshairVibe\\crosshairs.json` on startup.
- New or imported crosshairs are added to that one local JSON library. PNG previews are stored in `%LOCALAPPDATA%\\CrosshairVibe\\crosshairs\\`.
- Deleted built-in presets are recorded locally and are not restored on the next launch.
- **Check for new crosshairs** is beside the grid-size tabs and imports new PNGs or legacy JSON files without restarting.
- Duplicate names automatically receive a numeric suffix (`Name`, `Name1`, `Name2`, ...).
- Crosshair codes can be copied to the clipboard and imported again; no individual JSON/code sidecar files are created.
- The global visibility key remains configurable in the Keybinds tab.

## Screenshots

### Crosshair customizer

![Crosshair customizer](screenshots/crosshair-customizer.png)

### Crosshair previews

![Crosshair previews](screenshots/crosshair-previews.png)

## Install / run

1. Extract the ZIP to a normal folder.
2. Install Python 3.11 or newer and ensure `python` and `pythonw` are on PATH.
3. Run `Start_CrosshairVibe.bat`.

The launcher installs missing requirements, starts the GUI without leaving a CMD window open, and writes startup output to `%LOCALAPPDATA%\\CrosshairVibe\\launcher.log`. If a dependency or startup prerequisite fails, it opens the log in Notepad.

## Build an EXE

Run `Build_EXE.bat`. The resulting executable is placed in the `dist` folder. Build output is written to `build.log`; the CMD window closes automatically and opens the log in Notepad if the build fails.

## Local data

`%LOCALAPPDATA%\\CrosshairVibe\\`

- `crosshairs.json` — all presets and user crosshairs.
- `crosshairs\\` — PNG previews used by the overlay.
- `config.json` — active crosshair, keybinds and settings.
- `json\\` is no longer used for new saves; old JSON files there are imported when you use **Check for new crosshairs**.

## Credits and license

CrosshairVibe includes and modifies an existing MIT-licensed codebase. The original copyright notice for **uzpj** is retained in `LICENSE`; copyright for modifications in this release is attributed to **VibexC**. See `LICENSE` for the full terms.

### Centered presets and application icon

All bundled presets (4×4, 8×8, 16×16 and 32×32) use centered, four-way-symmetric pixel coordinates. Existing local built-in presets are refreshed from the updated bundled library at startup; deleted presets remain deleted. The CrosshairVibe icon is used by the app window and embedded into the Windows EXE by `Build_EXE.bat`.

