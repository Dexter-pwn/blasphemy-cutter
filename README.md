# Blasphemy Cutter

A customized Cutter build for Dexter.pwn: **progressive static stack memory visualizer** and a full **paper / ink / red editorial theme** matching the Blasphemy style.

![Blasphemy Cutter themed window](docs/screenshot.png)

![Blasphemy Stack Memory canvas](docs/screenshot-stack.png)

## Blasphemy Stack Memory plugin

The `blasphemy_stack` plugin adds a dock panel that turns the current function into a step-by-step stack animation:

- disassembles the current function with Rizin (`pdfj` / `pdj`);
- statically simulates `push` / `pop`, `sub/add rsp`, `mov [rbp±x]` / `[rsp±x]`, `leave`, `ret`, `call`, and `fs:[0x28]` (stack canary);
- displays explicit **stack memory cells**: filled cells (return address, saved rbp, stack canary, local variables, arguments, call frame) and dashed **empty cells** revealed in advance;
- animates variables **sliding into their cell** and filling it progressively when stepping through instructions;
- draws arrows from the current stack-touching instruction to the target cell (red = write/push/call, amber = read/pop/ret);
- follows the function selected in Cutter and supports `First`, `Previous`, `Play`, `Next`, `Last`, slider and `Current function`.

### Controls

- `⏮` / `◀` / `▶` / `⏭` : step through the current function.
- `▶ Play` : automatic playback (one instruction every 0.7 s).
- `Current function` : reload the function under the Cutter cursor.
- Clicking an instruction in Cutter seeks the panel to the matching step.

## Blasphemy theme

Blasphemy Cutter is reskinned with the Blasphemy editorial palette:

- paper `#f3f0e8` (panels, docks, disassembly, tables, stack canvas);
- ink `#0a0a0a` / `#171512` (menu bar, toolbar, text, borders);
- red `#e10600` (selection, active instruction/cell, accents) and dark red `#a80400`.

What is themed:

- **Rizin/Cutter syntax palette** — `plugins/blasphemy_stack/assets/blasphemy` (loaded as the `blasphemy` colour theme: darks on paper, red for labels/returns/traps, teal for calls/registers, amber for numbers).
- **Qt stylesheet** — `plugins/blasphemy_stack/assets/blasphemy.qss` (derived from Cutter 2.4.1 `light.qss` plus editorial overrides: black menu bar and toolbar, red selected tabs, paper dock titles, paper tables, square corners).
- **Window/dialog icon** — `assets/blasphemy-16/32/64/128/256.png`, the three-cell stack mark (paper cell, active red cell, dashed empty cell, red spine).

At startup the plugin installs the colour theme into `~/.local/share/cons/blasphemy`, switches Cutter to it (`theme=blasphemy`, `ColorPalette=3` in `%APPDATA%\rizin\cutter.ini`) and applies `blasphemy.qss`. `install.ps1` and `bootstrap.ps1` pre-install the theme file too.

![Themed disassembly view](docs/screenshot-disassembly.png)

Regenerate the theme assets (QSS and Rizin/Cutter colour theme) and the icon:

```powershell
python tools\generate_theme.py path\to\light.qss
python tools\generate_icon.py
```

`light.qss` is Cutter v2.4.1's `src/themes/lightstyle/light.qss` (extracted next to the bundle during development).

To return to stock Cutter colours: disable/remove the plugin, delete `~/.local/share/cons/blasphemy`, and pick another colour theme in Preferences → Interface (or set `theme=` in `%APPDATA%\rizin\cutter.ini`).

## Base Cutter version

- Base: **Cutter v2.4.1 Windows x86_64**, bundled in `BlasphemyCutter/`.
- Cutter v2.5.0 currently rejects Python plugins on Qt6 builds (upstream issue rizinorg/cutter#3659, PR #3674), so 2.4.1 is used until a native/C++ build is available.
- The plugin is pre-installed in `BlasphemyCutter/plugins/python/blasphemy_stack`, so the bundled app works without a separate plugin install.

## Run

```powershell
.\Blasphemy Cutter.cmd
```

or directly:

```powershell
.\BlasphemyCutter\cutter.exe
```

The window title and icon are branded **Blasphemy Cutter**, with the paper/ink/red theme applied automatically.

## Install into an existing Cutter

```powershell
.\install.ps1
```

Copies `plugins/blasphemy_stack` into `%APPDATA%\rizin\cutter\plugins\python\blasphemy_stack` and the colour theme into `%USERPROFILE%\.local\share\cons\blasphemy`.

## Rebuild the bundle from scratch

```powershell
.\bootstrap.ps1
```

Downloads Cutter v2.4.1 Windows x86_64 into `BlasphemyCutter/`, installs the plugin inside the bundle and copies the colour theme into `%USERPROFILE%\.local\share\cons\blasphemy`.

## Development / standalone preview

```powershell
python tools\preview.py
```

Runs the pure-Python simulator on sample x86-64 instructions and renders PNG previews (`preview/step-*.png`) using PySide6 without launching Cutter.

## Roadmap

- Branch-aware control-flow paths (currently linear block order).
- Import decompiler variable names (Ghidra / rz-ghidra) into the cells.
- Native C++/Qt fork of Cutter for direct arrows over the disassembly view and deeper native styling.
- Support for more stack patterns (register spills, dynamic `[rsp + reg*8]`, varargs).

## License

GPL-3.0-or-later, compatible with Cutter. See `LICENSE`.

<!-- kuro-docs:start -->
## Project snapshot â€” auto-synced

- **Stack** : Projet
- **Docs** : [docs/README.md](docs/README.md) Â· [CHANGELOG.md](CHANGELOG.md)
- **DerniÃ¨re release** : aucun tag pour l'instant
- **Dernier changement** : Apply Blasphemy paper/ink/red theme and stack-cells icon (2026-12-29)

<!-- kuro-docs:end -->
