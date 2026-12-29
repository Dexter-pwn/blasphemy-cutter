"""Cutter plugin entry: Blasphemy Stack Memory — progressive static stack viewer."""
from __future__ import annotations

import os
import traceback
from pathlib import Path

import cutter
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from .canvas import StackCanvas
from .simulator import simulate_function


def _debug(message: str):
    if os.environ.get("BLASPHEMY_CUTTER_DEBUG") != "1":
        return
    try:
        base = Path(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"))
        with (base / "blasphemy_stack.log").open("a", encoding="utf-8") as fh:
            fh.write(message + "\n")
    except Exception:
        pass


def _assets_dir() -> Path:
    return Path(__file__).resolve().parent / "assets"


def _install_custom_theme_file():
    """Install the Blasphemy Rizin/Cutter color theme in the user theme dir."""
    src = _assets_dir() / "blasphemy"
    if not src.exists():
        return False
    content = src.read_text(encoding="utf-8")
    payload = content.encode("utf-8")
    candidates = [
        Path.home() / ".local" / "share" / "cons",
        Path.home() / ".local" / "share" / "rizin" / "themes",
    ]
    installed = False
    for folder in candidates:
        try:
            folder.mkdir(parents=True, exist_ok=True)
            dst = folder / "blasphemy"
            if not dst.exists() or dst.read_bytes() != payload:
                # LF line endings: Cutter's custom theme parser keeps '\r'
                # attached to colour values and rejects them otherwise.
                with dst.open("w", encoding="utf-8", newline="\n") as fh:
                    fh.write(content)
            installed = True
        except Exception:
            pass
    return installed


def _apply_brand_icon(main):
    """Give the main window and dialogs the Blasphemy stack-cells mark."""
    icon = QIcon()
    assets = _assets_dir()
    for size in (16, 32, 64, 128, 256):
        path = assets / f"blasphemy-{size}.png"
        if path.exists():
            icon.addFile(str(path))
    if icon.isNull():
        return
    try:
        main.setWindowIcon(icon)
    except Exception:
        pass
    app = QApplication.instance()
    if app:
        try:
            app.setWindowIcon(icon)
        except Exception:
            pass


def _apply_blasphemy_theme():
    """Switch Cutter to the editorial Blasphemy theme (paper / ink / red)."""
    try:
        cfg = cutter.Configuration.instance()
        try:
            cfg.setInterfaceTheme(3)  # Light interface palette
        except Exception as exc:
            _debug(f"setInterfaceTheme error: {exc}")
        try:
            cfg.setColorTheme("blasphemy")
        except Exception as exc:
            _debug(f"setColorTheme error: {exc}")
        qss_path = _assets_dir() / "blasphemy.qss"
        app = QApplication.instance()
        if app and qss_path.exists():
            app.setStyleSheet(qss_path.read_text(encoding="utf-8"))
            _debug("blasphemy.qss applied")
    except Exception:
        _debug("theme apply error:\n" + traceback.format_exc())


def _current_addr() -> int:
    try:
        ops = cutter.cmdj("pdj 1") or []
        if ops:
            return int(ops[0].get("offset") or 0)
    except Exception:
        pass
    try:
        return int(cutter.core().getOffset())
    except Exception:
        return 0


def _find_function(addr: int):
    try:
        funcs = cutter.cmdj("aflj") or []
    except Exception:
        funcs = []
    for fn in funcs:
        try:
            off = int(fn.get("offset") or 0)
            size = int(fn.get("size") or 0)
            if off <= addr < off + max(size, 1):
                return fn
        except Exception:
            continue
    try:
        info = cutter.cmdj(f"afij @ {addr}")
        if isinstance(info, list) and info:
            return info[0]
        if isinstance(info, dict) and info:
            return info
    except Exception:
        pass
    return None


class BlasphemyStackWidget(cutter.CutterDockWidget):
    def __init__(self, parent):
        super().__init__(parent)
        _debug("BlasphemyStackWidget.__init__")
        self.setObjectName("BlasphemyStackMemoryWidget")
        self.setWindowTitle("Blasphemy — Stack Memory")

        self._trace = None
        self._index = 0
        self._func_bounds = None
        self._loading = False

        root = QWidget()
        self.setWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        bar = QWidget()
        bar.setStyleSheet(
            "QWidget{background:#f3f0e8;color:#171512;}"
            "QPushButton{background:#fffdf8;color:#171512;border:1px solid #0a0a0a;padding:5px 9px;font-family:'Cascadia Mono';font-size:9pt;}"
            "QPushButton:hover{background:#e10600;color:#ffffff;border-color:#e10600;}"
            "QPushButton:checked{background:#e10600;border-color:#e10600;color:#ffffff;}"
            "QPushButton:disabled{color:#9a958c;border-color:#c9c3b6;}"
            "QLabel{font-family:'Cascadia Mono';font-size:9pt;color:#171512;}"
            "QSlider::groove:horizontal{height:4px;background:#c9c3b6;}"
            "QSlider::handle:horizontal{background:#e10600;width:10px;margin:-4px 0;}"
        )
        hb = QHBoxLayout(bar)
        hb.setContentsMargins(10, 7, 10, 7)
        hb.setSpacing(6)

        self.btn_first = QPushButton("⏮")
        self.btn_prev = QPushButton("◀")
        self.btn_play = QPushButton("▶ Play")
        self.btn_next = QPushButton("▶")
        self.btn_last = QPushButton("⏭")
        self.btn_reload = QPushButton("Current function")
        for b in (self.btn_first, self.btn_prev, self.btn_play, self.btn_next, self.btn_last, self.btn_reload):
            hb.addWidget(b)
            b.setCursor(Qt.PointingHandCursor)
        self.btn_play.setCheckable(True)

        self.lbl = QLabel("—")
        self.lbl.setMinimumWidth(110)
        hb.addWidget(self.lbl)

        self.slider = QSlider(Qt.Horizontal)
        self.slider.setMinimum(0)
        self.slider.setMaximum(0)
        hb.addWidget(self.slider, 1)
        layout.addWidget(bar)

        self.canvas = StackCanvas(root)
        layout.addWidget(self.canvas, 1)

        self.timer = QTimer(self)
        self.timer.setInterval(700)
        self.timer.timeout.connect(self._tick)

        self.btn_first.clicked.connect(lambda: self.set_index(0))
        self.btn_prev.clicked.connect(lambda: self.set_index(self._index - 1))
        self.btn_next.clicked.connect(lambda: self.set_index(self._index + 1))
        self.btn_last.clicked.connect(lambda: self.set_index(self._trace.max_index if self._trace else 0))
        self.btn_reload.clicked.connect(self.reload_current_function)
        self.btn_play.toggled.connect(self._toggle_play)
        self.slider.valueChanged.connect(self.set_index)

        try:
            cutter.core().seekChanged.connect(self._on_seek_changed)
        except Exception:
            pass

        QTimer.singleShot(400, self.reload_current_function)

    # ------------------------------------------------------------- loading
    def reload_current_function(self):
        if self._loading:
            return
        self._loading = True
        try:
            addr = _current_addr()
            fn = _find_function(addr)
            if not fn:
                self._trace = None
                self._func_bounds = None
                self.canvas.set_trace(None)
                self.lbl.setText("no function")
                self.slider.setMaximum(0)
                return
            fn_addr = int(fn.get("offset") or 0)
            fn_size = int(fn.get("size") or 0)
            name = fn.get("name") or f"fcn.0x{fn_addr:x}"
            try:
                pdf = cutter.cmdj(f"pdfj @ 0x{fn_addr:x}") or {}
            except Exception:
                pdf = {}
            ops = pdf.get("ops") if isinstance(pdf, dict) else None
            if not ops:
                try:
                    ops = cutter.cmdj(f"pdj @ 0x{fn_addr:x}") or []
                except Exception:
                    ops = []
            if isinstance(pdf, dict) and pdf.get("name"):
                name = pdf.get("name") or name
            trace = simulate_function(ops or [], name, fn_addr)
            _debug(f"loaded {name} @0x{fn_addr:x} ops={len(ops or [])} steps={len(trace.steps)}")
            self._trace = trace
            self._func_bounds = (fn_addr, fn_addr + max(fn_size, 1))
            self.canvas.set_trace(trace, 0)
            self.slider.blockSignals(True)
            self.slider.setMaximum(trace.max_index)
            self.slider.setValue(0)
            self.slider.blockSignals(False)
            self._index = 0
            self._update_label()
        except Exception as exc:
            try:
                cutter.message(f"Blasphemy Stack: {exc}")
            except Exception:
                pass
        finally:
            self._loading = False

    def _on_seek_changed(self, addr=None):
        try:
            addr = int(addr) if addr is not None else _current_addr()
        except Exception:
            return
        if not self._trace or not self._func_bounds:
            return
        start, end = self._func_bounds
        if addr < start or addr >= end:
            # user moved to another function
            if not self.timer.isActive():
                self.reload_current_function()
            return
        # jump to the matching instruction if present
        for i, step in enumerate(self._trace.steps):
            if step.address == addr:
                if i != self._index:
                    self.set_index(i)
                return

    # ------------------------------------------------------------ controls
    def set_index(self, value: int):
        if not self._trace:
            return
        value = max(0, min(int(value), self._trace.max_index))
        if value == self._index:
            return
        self._index = value
        self.canvas.set_index(value)
        self.slider.blockSignals(True)
        self.slider.setValue(value)
        self.slider.blockSignals(False)
        self._update_label()

    def _update_label(self):
        if not self._trace:
            self.lbl.setText("—")
            return
        self.lbl.setText(f"step {self._index}/{self._trace.max_index}")
        self.btn_prev.setEnabled(self._index > 0)
        self.btn_first.setEnabled(self._index > 0)
        self.btn_next.setEnabled(self._index < self._trace.max_index)
        self.btn_last.setEnabled(self._index < self._trace.max_index)

    def _toggle_play(self, checked: bool):
        if checked:
            self.btn_play.setText("⏸ Pause")
            self.timer.start()
        else:
            self.btn_play.setText("▶ Play")
            self.timer.stop()

    def _tick(self):
        if not self._trace:
            self.timer.stop()
            self.btn_play.setChecked(False)
            return
        if self._index >= self._trace.max_index:
            self.timer.stop()
            self.btn_play.setChecked(False)
            return
        self.set_index(self._index + 1)


class BlasphemyCutterPlugin(cutter.CutterPlugin):
    name = "Blasphemy Stack Memory"
    description = "Progressive static stack memory viewer: memory cells, variables, canary and calls linked to instructions."
    version = "0.2.0"
    author = "Dexter.pwn / Blasphemy"

    def __init__(self):
        super().__init__()
        self.main = None
        self.widget = None
        self.action = None

    def _brand_title(self, *_args):
        try:
            title = self.main.windowTitle()
            if title.startswith("Blasphemy Cutter"):
                return
            if title.startswith("Cutter"):
                self.main.setWindowTitle("Blasphemy Cutter" + title[len("Cutter"):])
            elif title:
                self.main.setWindowTitle("Blasphemy Cutter — " + title)
        except Exception:
            pass

    def setupPlugin(self):
        _debug("setupPlugin called")
        try:
            _install_custom_theme_file()
        except Exception:
            _debug("install theme error:\n" + traceback.format_exc())

    def setupInterface(self, main):
        _debug("setupInterface called")
        self.main = main
        try:
            main.setWindowTitle("Blasphemy Cutter")
            main.windowTitleChanged.connect(lambda _t: QTimer.singleShot(0, self._brand_title))
        except Exception:
            pass
        _apply_blasphemy_theme()
        _apply_brand_icon(main)
        try:
            self.action = QAction("Blasphemy — Stack Memory", main)
            self.action.setCheckable(True)
            self.widget = BlasphemyStackWidget(main)
            try:
                main.addPluginDockWidget(self.widget, self.action)
            except TypeError:
                main.addPluginDockWidget(self.widget)
            try:
                self.widget.show()
            except Exception:
                pass
            _debug("Blasphemy Stack dock widget created")
        except Exception:
            _debug("setupInterface error:\n" + traceback.format_exc())
            raise

    def terminate(self):
        try:
            if self.widget and self.widget.timer:
                self.widget.timer.stop()
        except Exception:
            pass
