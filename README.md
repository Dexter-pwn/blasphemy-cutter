# Blasphemy Cutter

A customized Cutter build for Dexter.pwn with a **progressive static stack memory visualizer**.

![Blasphemy Stack Memory preview](docs/screenshot.png)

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

The window title is branded **Blasphemy Cutter**.

## Install into an existing Cutter

```powershell
.\install.ps1
```

Copies `plugins/blasphemy_stack` into `%APPDATA%\rizin\cutter\plugins\python\blasphemy_stack`.

## Rebuild the bundle from scratch

```powershell
.\bootstrap.ps1
```

Downloads Cutter v2.4.1 Windows x86_64 into `BlasphemyCutter/` and installs the plugin inside the bundle.

## Development / standalone preview

```powershell
python tools\preview.py
```

Runs the pure-Python simulator on sample x86-64 instructions and renders PNG previews (`preview/step-*.png`) using PySide6 without launching Cutter.

## Roadmap

- Branch-aware control-flow paths (currently linear block order).
- Import decompiler variable names (Ghidra / rz-ghidra) into the cells.
- Native C++/Qt fork of Cutter for direct arrows over the disassembly view, custom icon and full branding.
- Support for more stack patterns (register spills, dynamic `[rsp + reg*8]`, varargs).

## License

GPL-3.0-or-later, compatible with Cutter. See `LICENSE`.
