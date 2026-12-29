"""Generate Blasphemy Cutter assets (QSS + Rizin/Cutter color theme).

Run once from the project root with a light.qss source (extracted from Cutter):
    python tools/generate_theme.py C:/path/to/light.qss
Outputs into plugins/blasphemy_stack/assets/.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "plugins" / "blasphemy_stack" / "assets"

# Mapping from Cutter's light.qss colours to the Blasphemy editorial palette.
COLOR_MAP = {
    "#00162e": "#171512",
    "#00304d": "#171512",
    "#0046af": "#a80400",
    "#027f7f": "#005f73",
    "#007ac1": "#a80400",
    "#009be2": "#e10600",
    "#039be5": "#e10600",
    "#03a9f4": "#e10600",
    "#1386c9": "#a80400",
    "#163f6b": "#171512",
    "#18465d": "#171512",
    "#212121": "#0a0a0a",
    "#2196f3": "#e10600",
    "#26adfc": "#e10600",
    "#3daee9": "#e10600",
    "#4a4a4a": "#3a3732",
    "#5c5c5c": "#5b564d",
    "#76797c": "#5b564d",
    "#808086": "#6c675f",
    "#919191": "#8a8478",
    "#9e9e9e": "#b8b1a3",
    "#a6a6a6": "#a8a297",
    "#b7dcf0": "#f3e2de",
    "#bbe0ff": "#f3e2de",
    "#bbdefb": "#f3e2de",
    "#bdbdbd": "#c9c3b6",
    "#c7dce9": "#e2dcd0",
    "#cdcdce": "#d4cec2",
    "#dee8f3": "#d8d2c6",
    "#e0e0e0": "#d8d2c6",
    "#e2e3e4": "#ddd7cb",
    "#ebeef1": "#ebe6dc",
    "#efefef": "#ebe6dc",
    "#f0f0f0": "#ebe6dc",
    "#f1f1f1": "#ebe6dc",
    "#fafafa": "#f8f5ee",
    "#fafcfe": "#f3f0e8",
    "white": "#fffdf8",
}

EXTRA_QSS = r"""

/* ============================================================
   Blasphemy Cutter — editorial red / paper / ink overrides
   ============================================================ */
QMainWindow, QDialog { background-color: #f3f0e8; color: #171512; }
QMenuBar { background: #0a0a0a; color: #f3f0e8; border-bottom: 2px solid #e10600; padding: 0 4px; height: 32px; }
QMenuBar::item { background: transparent; color: #f3f0e8; height: 30px; max-height: 30px; max-width: none; padding: 0 10px; margin: 0; border: 0; text-align: left; }
QMenuBar::item:selected { background: #e10600; color: #ffffff; border: 0; }
QMenuBar::item:pressed { background: #a80400; color: #ffffff; border: 0; }
QMenuBar::item:disabled { color: #8a8478; }
QMenu { background: #fffdf8; color: #171512; border: 1px solid #0a0a0a; padding: 4px; }
QMenu::item { padding: 5px 24px 5px 10px; }
QMenu::item:selected { background: #e10600; color: #ffffff; }
QMenu::separator { height: 1px; background: #c9c3b6; margin: 4px 6px; }
QMenu::indicator:checked { background: #e10600; border: 1px solid #a80400; }
QToolBar { background: #0a0a0a; border: 0; border-bottom: 1px solid #3a3732; spacing: 3px; padding: 3px 4px; }
QToolBar::separator { background: #3a3732; width: 1px; margin: 4px 5px; }
QToolButton { color: #f3f0e8; background: transparent; border: 1px solid transparent; padding: 3px; }
QToolButton:hover { background: #211f1c; border: 1px solid #e10600; }
QToolButton:checked, QToolButton:pressed { background: #e10600; color: #ffffff; border: 1px solid #e10600; }
QDockWidget { border: 1px solid #0a0a0a; titlebar-close-icon: none; titlebar-normal-icon: none; }
QDockWidget::title { background: #f3f0e8; color: #171512; padding: 5px 8px; border-top: 2px solid #e10600; border-bottom: 1px solid #0a0a0a; margin: 0px; text-align: left; }
QDockWidget::close-button, QDockWidget::float-button { background: #f3f0e8; border: 0; }
QDockWidget::close-button:hover, QDockWidget::float-button:hover { background: #e10600; }
QTabWidget::pane { border: 1px solid #0a0a0a; top: -1px; background: #fffdf8; }
QTabBar::tab { background: #e8e3d9; color: #171512; border: 1px solid #c9c3b6; border-bottom: 0; padding: 5px 12px; margin-right: 1px; }
QTabBar::tab:selected { background: #e10600; color: #ffffff; border: 1px solid #e10600; border-bottom: 0; }
QTabBar::tab:hover:!selected { background: #fffdf8; border: 1px solid #0a0a0a; border-bottom: 0; }
QMainWindow > QTabBar::tab { background: #e8e3d9; color: #171512; border: 1px solid #c9c3b6; border-bottom: 0; border-top-left-radius: 0; border-top-right-radius: 0; padding: 5px 9px; margin: 0 1px 0 0; }
QMainWindow > QTabBar::tab:selected { background: #e10600; color: #ffffff; border: 1px solid #e10600; border-bottom: 0; }
QMainWindow > QTabBar::tab:hover:!selected { background: #fffdf8; color: #171512; border: 1px solid #0a0a0a; border-bottom: 0; }
QHeaderView::section { background: #0a0a0a; color: #f3f0e8; border: 0; border-right: 1px solid #3a3732; padding: 4px 6px; }
QTableView, QTreeView, QListView { background: #fffdf8; alternate-background-color: #f3f0e8; color: #171512; gridline-color: #d8d2c6; selection-background-color: #e10600; selection-color: #ffffff; border: 1px solid #0a0a0a; }
QTableView::item:selected, QTreeView::item:selected, QListView::item:selected { background: #e10600; color: #ffffff; }
QPushButton { background: #fffdf8; color: #171512; border: 1px solid #0a0a0a; padding: 4px 10px; }
QPushButton:hover { background: #e10600; color: #ffffff; border-color: #e10600; }
QPushButton:pressed { background: #a80400; }
QPushButton:disabled { color: #9a958c; border-color: #c9c3b6; }
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox { background: #fffdf8; color: #171512; border: 1px solid #0a0a0a; padding: 2px 4px; selection-background-color: #e10600; selection-color: #ffffff; }
QLineEdit:focus, QComboBox:focus, QSpinBox:focus { border: 2px solid #e10600; }
QComboBox QAbstractItemView { background: #fffdf8; color: #171512; border: 1px solid #0a0a0a; selection-background-color: #e10600; selection-color: #ffffff; }
QScrollBar:vertical { background: #e8e3d9; width: 12px; margin: 0; }
QScrollBar::handle:vertical { background: #0a0a0a; min-height: 24px; }
QScrollBar::handle:vertical:hover { background: #e10600; }
QScrollBar:horizontal { background: #e8e3d9; height: 12px; margin: 0; }
QScrollBar::handle:horizontal { background: #0a0a0a; min-width: 24px; }
QScrollBar::handle:horizontal:hover { background: #e10600; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
QStatusBar { background: #0a0a0a; color: #f3f0e8; }
QStatusBar::item { border: 0; }
QToolTip { background: #0a0a0a; color: #f3f0e8; border: 1px solid #e10600; padding: 4px; }
QCheckBox, QRadioButton { color: #171512; }
QGroupBox { border: 1px solid #0a0a0a; margin-top: 10px; padding-top: 6px; }
QGroupBox::title { subcontrol-origin: margin; left: 8px; padding: 0 4px; color: #a80400; }
QSplitter::handle { background: #c9c3b6; }
QSplitter::handle:hover { background: #e10600; }
"""


def build_qss(light_qss_path: Path) -> str:
    raw = light_qss_path.read_bytes()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = raw.decode("utf-16")
    else:
        text = raw.decode("utf-8-sig")
    import re
    # longest keys first to avoid partial replacements
    for key in sorted(COLOR_MAP, key=len, reverse=True):
        if key.startswith("#"):
            text = re.sub(re.escape(key) + r"\b", COLOR_MAP[key], text, flags=re.IGNORECASE)
        else:
            text = re.sub(r"(?<![-\w])" + re.escape(key) + r"(?![-\w])", COLOR_MAP[key], text)
    return text + EXTRA_QSS


def build_theme() -> str:
    lines = [
        "# Blasphemy Cutter color theme (editorial red / paper / ink)",
        "# Rizin + Cutter custom theme",
        "",
    ]
    rizin = {
        "comment": "6f685d", "usrcmt": "6f685d", "args": "005f73", "fname": "a80400",
        "floc": "0a6b6b", "fline": "4a6b00", "flag": "000000", "label": "0a0a0a",
        "help": "5b564d", "flow": "2f6f2f", "flow2": "2f6f2f", "prompt": "0a0a0a",
        "offset": "7a746b", "input": "0a0a0a", "invalid": "e10600", "other": "5b564d",
        "b0x00": "9a958c", "b0x7f": "6c675f", "b0xff": "e10600", "math": "8a5a00",
        "bin": "5b564d", "btext": "171512", "push": "a80400", "pop": "a80400",
        "crypto": "7b3f00", "jmp": "2f6f2f", "cjmp": "2f6f2f", "ujmp": "2f6f2f",
        "call": "005f8a", "ucall": "005f8a", "nop": "7a746b", "ret": "005f8a",
        "trap": "e10600", "swi": "8a5a00", "cmp": "8e1b1b", "reg": "005f73",
        "creg": "005f73", "num": "b45309", "mov": "8e1b1b", "func_var": "7a1f1f",
        "func_var_type": "6b4e16", "func_var_addr": "6c675f", "graph.true": "2f6f2f",
        "graph.false": "e10600", "graph.ujump": "005f8a",
    }
    for k, v in rizin.items():
        lines.append(f"ec {k} rgb:{v}")
    lines.append("")
    cutter = {
        "wordHighlight": "40e10600",
        "lineHighlight": "55e10600",
        "gui.main": "ffe10600",
        "gui.imports": "ff005f8a",
        "highlightPC": "ffffd6d2",
        "gui.navbar.err": "ffe10600",
        "gui.navbar.seek": "ffe10600",
        "gui.navbar.pc": "ff005f73",
        "gui.navbar.sym": "ff5b564d",
        "gui.dataoffset": "ff5b564d",
        "gui.navbar.code": "ffa80400",
        "gui.navbar.empty": "ffb8b1a3",
        "angui.navbar.str": "ff005f8a",
        "gui.navbar.str": "ff005f8a",
        "gui.disass_selected": "fffffdf8",
        "gui.breakpoint_background": "ffffd6d2",
        "gui.overview.node": "fffffdf8",
        "gui.overview.fill": "33e10600",
        "gui.overview.border": "ffe10600",
        "gui.border": "ffb8b1a3",
        "gui.background": "fff3f0e8",
        "gui.alt_background": "ffeae6dc",
        "gui.tooltip.background": "ff0a0a0a",
        "gui.tooltip.foreground": "fff3f0e8",
        "gui.cflow": "ff0a0a0a",
        "gui.item_invalid": "ff9a958c",
        "gui.item_unsafe": "ffe10600",
        "gui.flirt": "ff8a5a00",
        "gui.navbar.data": "ff8a5a00",
        "gui.navbar.import": "ff8a5a00",
        "gui.navbar.unexplored": "ffb8b1a3",
        "gui.navbar.signature": "ff6c675f",
    }
    for k, v in cutter.items():
        lines.append(f"#~{k} rgb:{v}")
    lines.append("")
    return "\n".join(lines)


def main():
    if len(sys.argv) < 2:
        print("usage: generate_theme.py <light.qss>")
        raise SystemExit(2)
    light = Path(sys.argv[1])
    ASSETS.mkdir(parents=True, exist_ok=True)
    qss = build_qss(light)
    # Cutter parses custom theme files line by line without stripping '\r',
    # so both assets must be written with LF line endings even on Windows.
    with open(ASSETS / "blasphemy.qss", "w", encoding="utf-8", newline="\n") as f:
        f.write(qss)
    with open(ASSETS / "blasphemy", "w", encoding="utf-8", newline="\n") as f:
        f.write(build_theme())
    print("written", ASSETS / "blasphemy.qss", len(qss), "bytes")
    print("written", ASSETS / "blasphemy", (ASSETS / "blasphemy").stat().st_size, "bytes")


if __name__ == "__main__":
    main()
