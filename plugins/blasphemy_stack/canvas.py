"""Custom painted widget: progressive disassembly and stack memory cells with arrows.

Painted with Qt so it stays self-contained inside the Cutter dock widget.
"""
from __future__ import annotations

import time
from typing import Dict, List, Optional, Tuple

from PySide6.QtCore import Qt, QPointF, QRectF, QTimer
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetrics,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
)
from PySide6.QtWidgets import QWidget

from .simulator import StackRef, Step, Trace

BG = QColor("#f3f0e8")
PANEL = QColor("#f3f0e8")
PANEL2 = QColor("#ebe6dc")
CELL_FILLED = QColor("#fffdf8")
BORDER = QColor("#c9c3b6")
FAINT = QColor("#8a8478")
MUTED = QColor("#5b564d")
TEXT = QColor("#171512")
RED = QColor("#e10600")
RED_DIM = QColor("#a80400")
RED_GLOW = QColor("#fbe1de")
AMBER = QColor("#a15c00")
AMBER_GLOW = QColor("#f7ecd4")
GREEN = QColor("#2f6f2f")
BLACK = QColor("#0a0a0a")
WHITE = QColor("#ffffff")


class StackCanvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(720, 460)
        self.setFocusPolicy(Qt.NoFocus)
        self.trace: Optional[Trace] = None
        self.index: int = 0
        self._persistent_offsets: List[int] = []
        self._anim_t0: Optional[float] = None
        self._anim_duration = 0.55
        self._anim_timer = QTimer(self)
        self._anim_timer.setInterval(16)
        self._anim_timer.timeout.connect(self._tick_anim)
        self._instr_anchor = QPointF(100, 100)

    # ------------------------------------------------------------ public API
    def set_trace(self, trace: Optional[Trace], index: int = 0, animate: bool = False):
        self.trace = trace
        self.index = max(0, min(index, trace.max_index)) if trace else 0
        self._persistent_offsets = self._collect_offsets(trace)
        self._stop_anim()
        if animate and self.index > 0:
            self._start_anim()
        self.update()

    def set_index(self, index: int, animate: bool = True):
        if not self.trace:
            return
        new_index = max(0, min(index, self.trace.max_index))
        if new_index == self.index:
            return
        self.index = new_index
        if animate and new_index > 0:
            self._start_anim()
        else:
            self._stop_anim()
        self.update()

    @property
    def step(self) -> Optional[Step]:
        if not self.trace or not self.trace.steps:
            return None
        return self.trace.steps[self.index]

    # ------------------------------------------------------------- animation
    def _collect_offsets(self, trace: Optional[Trace]) -> List[int]:
        if not trace:
            return []
        offs = set()
        for st in trace.steps:
            transient = {r.offset for r in st.refs if r.transient}
            for off in st.slots:
                if off not in transient:
                    offs.add(off)
        if 0 not in offs:
            offs.add(0)
        # also keep slots that only exist transiently at some point? no, only persistent cells
        return sorted(offs, reverse=True)

    def _start_anim(self):
        self._anim_t0 = time.monotonic()
        self._anim_timer.start()

    def _stop_anim(self):
        self._anim_t0 = None
        self._anim_timer.stop()

    def _tick_anim(self):
        if self._anim_progress() >= 1.0:
            self._anim_timer.stop()
        self.update()

    def _anim_progress(self) -> float:
        if self._anim_t0 is None:
            return 1.0
        raw = (time.monotonic() - self._anim_t0) / self._anim_duration
        if raw >= 1.0:
            return 1.0
        # ease-out cubic
        return 1.0 - (1.0 - raw) ** 3

    # ------------------------------------------------------------------ paint
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.TextAntialiasing, True)
        w, h = self.width(), self.height()
        p.fillRect(0, 0, w, h, BG)

        if not self.trace or not self.trace.steps:
            p.setPen(MUTED)
            p.setFont(QFont("Segoe UI", 11))
            p.drawText(
                self.rect(),
                Qt.AlignCenter,
                "No function loaded.\nOpen and analyse a binary, then select a function in Cutter.",
            )
            return

        step = self.step
        margin = 14
        gap = 96
        left_x = margin
        left_w = int((w - margin * 2 - gap) * 0.59)
        right_x = left_x + left_w + gap
        right_w = w - right_x - margin

        progress = self._anim_progress()
        self._draw_instructions(p, step, left_x, 12, left_w, h - 48)
        self._draw_stack(p, step, right_x, 12, right_w, h - 48, progress)
        self._draw_footer(p, step, margin, h - 26, w - margin * 2)

    def _draw_instructions(self, p: QPainter, step: Step, x: int, y: int, w: int, h: int):
        p.setPen(FAINT)
        f_small = QFont("Segoe UI", 8)
        f_small.setLetterSpacing(QFont.AbsoluteSpacing, 0.8)
        p.setFont(f_small)
        p.drawText(x, y + 10, f"INSTRUCTIONS · {self.trace.function_name or 'function'}".upper())
        p.setPen(BORDER)
        p.drawLine(x, y + 18, x + w, y + 18)

        top = y + 28
        bottom = y + h
        row_h = 27
        center_y = top + (bottom - top) / 2
        radius = max(3, int((bottom - top) / (2 * row_h)) - 1)

        f_addr = QFont("Cascadia Mono", 8)
        f_code = QFont("Cascadia Mono", 9)
        f_code_bold = QFont("Cascadia Mono", 9)
        f_code_bold.setBold(True)
        f_pill = QFont("Segoe UI", 7)
        f_pill.setBold(True)

        steps = self.trace.steps
        idx = self.index
        start = max(0, idx - radius)
        end = min(len(steps) - 1, idx + radius)
        pill_space = 104 if step.refs else 0

        for i in range(start, end + 1):
            st = steps[i]
            cy = center_y + (i - idx) * row_h
            rect = QRectF(x, cy - row_h / 2 + 2, w, row_h - 4)
            if i == idx:
                p.setPen(Qt.NoPen)
                p.setBrush(RED)
                p.drawRect(rect)
            elif st.touches_stack:
                p.setPen(Qt.NoPen)
                p.setBrush(PANEL2)
                p.drawRect(rect)

            if st.touches_stack:
                p.setPen(Qt.NoPen)
                p.setBrush(WHITE if i == idx else RED)
                p.drawRect(QRectF(x - 7, cy - 5, 3, 10))

            p.setFont(f_addr)
            p.setPen(WHITE if i == idx else FAINT)
            addr_text = f"0x{st.address:x}" if st.address else ""
            p.drawText(QRectF(x + 4, cy - row_h / 2 + 2, 82, row_h - 4), Qt.AlignVCenter | Qt.AlignLeft, addr_text)

            p.setFont(f_code_bold if i == idx else f_code)
            p.setPen(WHITE if i == idx else (TEXT if st.touches_stack else FAINT))
            code = st.text or ""
            fm = QFontMetrics(p.font())
            code = fm.elidedText(code, Qt.ElideRight, int(w - 90 - (pill_space if i == idx else 0)))
            p.drawText(QRectF(x + 88, cy - row_h / 2 + 2, w - 92 - (pill_space if i == idx else 0), row_h - 4),
                       Qt.AlignVCenter | Qt.AlignLeft, code)

        # current instruction anchor at the right edge of the left pane
        self._instr_anchor = QPointF(x + w - 2, center_y)

        # action pill(s) on the current instruction row (one summary pill, arrows carry details)
        if step.refs:
            kinds = [r.kind for r in step.refs]
            if any(k in ("write", "push", "call") for k in kinds):
                label, color = "WRITES STACK", RED
            elif any(k in ("read", "pop", "ret") for k in kinds):
                label, color = "READS STACK", AMBER
            else:
                label, color = "STACK ADDR", AMBER
            pill = QRectF(x + w - 96, center_y - 10, 92, 20)
            p.setPen(Qt.NoPen)
            p.setBrush(color)
            p.drawRoundedRect(pill, 3, 3)
            p.setFont(f_pill)
            p.setPen(WHITE if color == RED else BLACK)
            p.drawText(pill, Qt.AlignCenter, label)

    def _offset_lines(self, offset: int, rbp: Optional[int]) -> Tuple[str, str]:
        if offset == 0:
            main = "entry rsp + 0x0"
        elif offset > 0:
            main = f"entry rsp + 0x{offset:x}"
        else:
            main = f"entry rsp - 0x{abs(offset):x}"
        sub = ""
        if rbp is not None:
            rel = offset - rbp
            if rel == 0:
                sub = "rbp + 0x0"
            elif rel > 0:
                sub = f"rbp + 0x{rel:x}"
            else:
                sub = f"rbp - 0x{abs(rel):x}"
        return main, sub

    def _draw_stack(self, p: QPainter, step: Step, x: int, y: int, w: int, h: int, progress: float):
        # header
        p.setPen(FAINT)
        f_small = QFont("Segoe UI", 8)
        f_small.setLetterSpacing(QFont.AbsoluteSpacing, 0.8)
        p.setFont(f_small)
        p.drawText(x, y + 10, "STACK MEMORY CELLS")
        p.setPen(BORDER)
        p.drawLine(x, y + 18, x + w, y + 18)

        f_reg = QFont("Cascadia Mono", 8)
        p.setFont(f_reg)
        p.setPen(MUTED)
        rsp_txt = self._fmt_off(step.rsp)
        rbp_txt = "None" if step.rbp is None else self._fmt_off(step.rbp)
        p.drawText(x, y + 34, f"rsp = {rsp_txt}    rbp = {rbp_txt}")

        # legend
        lx = x
        ly = y + 48
        p.setFont(QFont("Segoe UI", 7))
        for label, color, dashed in (("write / push", RED, False), ("read / pop", AMBER, False), ("empty cell", FAINT, True)):
            pen = QPen(color, 2 if not dashed else 1, Qt.DashLine if dashed else Qt.SolidLine)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawRect(QRectF(lx, ly - 5, 10, 9))
            p.setPen(MUTED)
            p.drawText(QPointF(lx + 14, ly + 2), label)
            lx += 14 + QFontMetrics(p.font()).horizontalAdvance(label) + 12

        top = y + 62
        bottom = y + h - 6
        slots = dict(step.slots)
        transient = {r.offset for r in step.refs if r.transient}
        offsets = list(self._persistent_offsets)
        for off in transient:
            if off not in offsets:
                offsets.append(off)
        # also include any slot present in the current step (e.g. from unknown writes)
        for off in slots:
            if off not in offsets:
                offsets.append(off)
        offsets.sort(reverse=True)

        if not offsets:
            p.setPen(MUTED)
            p.drawText(QRectF(x, top, w, 30), Qt.AlignCenter, "empty stack")
            return

        avail = max(60, bottom - top)
        cell_gap = 6.0
        cell_h = max(22.0, min(48.0, (avail - cell_gap * (len(offsets) - 1)) / len(offsets)))
        step_y = cell_h + cell_gap
        if len(offsets) * step_y > avail:
            cell_h = max(18.0, (avail - cell_gap * (len(offsets) - 1)) / len(offsets))
            step_y = cell_h + cell_gap

        wanted = {r.offset for r in step.refs}
        read_offsets = {r.offset for r in step.refs if r.kind in ("read", "pop", "ret")}
        write_offsets = {r.offset for r in step.refs if r.kind in ("write", "push", "call")}
        cell_ys: Dict[int, float] = {}
        cell_rects: Dict[int, QRectF] = {}

        f_off = QFont("Cascadia Mono", 8)
        f_off.setBold(True)
        f_sub = QFont("Cascadia Mono", 7)
        f_lbl = QFont("Segoe UI", 7)
        f_lbl.setBold(True)
        f_val = QFont("Cascadia Mono", 8)
        f_val_bold = QFont("Cascadia Mono", 8)
        f_val_bold.setBold(True)

        for i, off in enumerate(offsets):
            cell_top = top + i * step_y
            rect = QRectF(x, cell_top, w, cell_h)
            cy = cell_top + cell_h / 2
            cell_ys[off] = cy
            cell_rects[off] = rect
            slot = slots.get(off)
            filled = slot is not None
            hit = off in wanted
            is_write = off in write_offsets
            is_read = off in read_offsets
            color = RED if is_write else (AMBER if is_read else None)

            if filled:
                p.setPen(QPen(color if hit else BLACK, 2.2 if hit else 1))
                p.setBrush(RED_GLOW if is_write else (AMBER_GLOW if is_read else CELL_FILLED))
            else:
                p.setPen(QPen(color if hit else QColor("#b8b1a3"), 2.0 if hit else 1, Qt.DashLine if not hit else Qt.SolidLine))
                p.setBrush(PANEL if not hit else (RED_GLOW if is_write else AMBER_GLOW))
            p.drawRoundedRect(rect, 2, 2)

            # progressive fill animation for writes/pushes/calls
            if filled and is_write and progress < 1.0:
                fill_w = rect.width() * max(0.0, min(1.0, progress))
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(225, 6, 0, 55))
                p.drawRect(QRectF(rect.left() + 1, rect.top() + 1, max(0.0, fill_w - 2), rect.height() - 2))

            # memory cell content
            main_off, sub_off = self._offset_lines(off, step.rbp)
            p.setFont(f_off)
            p.setPen(TEXT if filled else FAINT)
            p.drawText(QRectF(rect.left() + 8, rect.top() + 3, rect.width() - 16, 13),
                       Qt.AlignLeft | Qt.AlignVCenter, main_off)
            # size badge on the right of the offset line
            p.setFont(f_sub)
            p.setPen(MUTED)
            if filled:
                p.drawText(QRectF(rect.left(), rect.top() + 3, rect.width() - 8, 13),
                           Qt.AlignRight | Qt.AlignVCenter, f"{slot.size} B")
            if sub_off:
                p.setPen(FAINT)
                p.drawText(QRectF(rect.left() + rect.width() - 138, rect.top() + 3, 88, 13),
                           Qt.AlignRight | Qt.AlignVCenter, sub_off)

            if filled:
                label = (slot.label or "stack").upper()
                value = slot.value or "?"
                if len(value) > 28:
                    value = value[:27] + "…"
                label_color = AMBER if "canary" in label.lower() else (RED if is_write else (AMBER if is_read else MUTED))
                p.setFont(f_lbl)
                p.setPen(label_color)
                lbl_w = min(rect.width() * 0.45, QFontMetrics(f_lbl).horizontalAdvance(label) + 4)
                p.drawText(QRectF(rect.left() + 8, rect.top() + cell_h / 2, lbl_w, cell_h / 2 - 3),
                           Qt.AlignLeft | Qt.AlignVCenter, label)
                p.setFont(f_val_bold if hit else f_val)
                p.setPen(TEXT)
                if value.lower() != label.lower():
                    p.drawText(QRectF(rect.left() + lbl_w + 8, rect.top() + cell_h / 2, rect.width() - lbl_w - 16, cell_h / 2 - 3),
                               Qt.AlignLeft | Qt.AlignVCenter, f"= {value}" if value not in ("?", "") else "= ?")
            else:
                p.setFont(f_lbl)
                p.setPen(FAINT)
                p.drawText(QRectF(rect.left() + 8, rect.top() + cell_h / 2, rect.width() - 16, cell_h / 2 - 3),
                           Qt.AlignLeft | Qt.AlignVCenter, "EMPTY CELL · not filled yet")

        # arrows and animated variable tokens
        if step.refs:
            anchor = self._instr_anchor
            for n, ref in enumerate(step.refs):
                target_y = cell_ys.get(ref.offset)
                if target_y is None:
                    continue
                target = QPointF(x - 4, target_y)
                start = QPointF(anchor.x(), anchor.y() + (n - (len(step.refs) - 1) / 2) * 7)
                color = RED if ref.kind in ("write", "push", "call") else AMBER
                pen = QPen(color, 1.8)
                pen.setCapStyle(Qt.RoundCap)
                p.setPen(pen)
                p.setBrush(Qt.NoBrush)
                dx = max(36.0, (target.x() - start.x()) * 0.45)
                path = QPainterPath(start)
                path.cubicTo(QPointF(start.x() + dx, start.y()), QPointF(target.x() - dx, target.y()), target)
                p.drawPath(path)
                self._arrow_head(p, QPointF(target.x() - 9, target.y()), color)

                # small moving token during animation
                slot = slots.get(ref.offset)
                if progress < 1.0:
                    if ref.kind in ("write", "push", "call"):
                        token_start, token_end = start, target
                        token_text = (slot.value if slot else "") or ref.action_label
                        token_color = RED
                    else:
                        token_start, token_end = target, start
                        token_text = (slot.value if slot else "") or ref.action_label
                        token_color = AMBER
                    pos = self._bezier_point(token_start, token_end, progress)
                    self._draw_token(p, pos, token_text, token_color, ref.operand)

    def _fmt_off(self, value: int) -> str:
        if value == 0:
            return "0x0"
        return f"-0x{abs(value):x}" if value < 0 else f"+0x{value:x}"

    @staticmethod
    def _bezier_point(p0: QPointF, p3: QPointF, t: float) -> QPointF:
        dx = max(36.0, (p3.x() - p0.x()) * 0.45)
        p1 = QPointF(p0.x() + dx, p0.y())
        p2 = QPointF(p3.x() - dx, p3.y())
        mt = 1.0 - t
        x = mt ** 3 * p0.x() + 3 * mt * mt * t * p1.x() + 3 * mt * t * t * p2.x() + t ** 3 * p3.x()
        y = mt ** 3 * p0.y() + 3 * mt * mt * t * p1.y() + 3 * mt * t * t * p2.y() + t ** 3 * p3.y()
        return QPointF(x, y)

    def _draw_token(self, p: QPainter, pos: QPointF, text: str, color: QColor, operand: str):
        label = str(text or "").strip() or "value"
        if len(label) > 18:
            label = label[:17] + "…"
        font = QFont("Cascadia Mono", 7)
        font.setBold(True)
        fm = QFontMetrics(font)
        tw = fm.horizontalAdvance(label) + 14
        th = 20
        rect = QRectF(pos.x() - tw / 2, pos.y() - th / 2, tw, th)
        p.setPen(QPen(WHITE if color == RED else BLACK, 1.2))
        p.setBrush(QColor(color.red(), color.green(), color.blue(), 245))
        p.drawRoundedRect(rect, 4, 4)
        p.setFont(font)
        p.setPen(WHITE if color == RED else BLACK)
        p.drawText(rect, Qt.AlignCenter, label)

    @staticmethod
    def _arrow_head(p: QPainter, tip: QPointF, color: QColor):
        p.setPen(Qt.NoPen)
        p.setBrush(color)
        poly = QPolygonF(
            [
                QPointF(tip.x() + 9, tip.y()),
                QPointF(tip.x() - 1, tip.y() - 4.5),
                QPointF(tip.x() - 1, tip.y() + 4.5),
            ]
        )
        p.drawPolygon(poly)

    def _draw_footer(self, p: QPainter, step: Step, x: int, y: int, w: int):
        p.setPen(BORDER)
        p.drawLine(x, y - 10, x + w, y - 10)
        p.setFont(QFont("Segoe UI", 8))
        p.setPen(RED if step.touches_stack else FAINT)
        tag = f"step {self.index}/{self.trace.max_index}"
        if step.touches_stack:
            tag += " · stack touched"
        p.drawText(x, y + 6, tag)
        if step.note:
            p.setPen(MUTED)
            fm = QFontMetrics(p.font())
            note = fm.elidedText("→ " + step.note, Qt.ElideRight, int(w - 260))
            p.drawText(x + 210, y + 6, note)
