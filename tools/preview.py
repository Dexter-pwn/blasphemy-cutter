"""Offscreen preview/test for the Blasphemy Stack Memory simulator + canvas.

Usage: python tools/preview.py [output_dir]
"""
import sys
import time
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT / "plugins"))

from PySide6.QtWidgets import QApplication  # noqa: E402

from blasphemy_stack.simulator import simulate_function  # noqa: E402
from blasphemy_stack.canvas import StackCanvas  # noqa: E402

SAMPLE_OPS = [
    {"offset": 0x401136, "opcode": "push rbp", "disasm": "push rbp"},
    {"offset": 0x401137, "opcode": "mov rbp, rsp", "disasm": "mov rbp, rsp"},
    {"offset": 0x40113a, "opcode": "sub rsp, 0x20", "disasm": "sub rsp, 0x20"},
    {"offset": 0x40113e, "opcode": "mov rax, qword fs:[0x28]", "disasm": "mov rax, qword fs:[0x28]"},
    {"offset": 0x401147, "opcode": "mov qword [rbp - 8], rax", "disasm": "mov qword [rbp - 8], rax"},
    {"offset": 0x40114b, "opcode": "mov qword [rbp - 0x18], rdi", "disasm": "mov qword [rbp - 0x18], rdi"},
    {"offset": 0x40114f, "opcode": "mov dword [rbp - 4], 0", "disasm": "mov dword [rbp - 4], 0"},
    {"offset": 0x401156, "opcode": "mov rax, qword [rbp - 0x18]", "disasm": "mov rax, qword [rbp - 0x18]"},
    {"offset": 0x40115a, "opcode": "add dword [rbp - 4], 1", "disasm": "add dword [rbp - 4], 1"},
    {"offset": 0x40115e, "opcode": "mov rax, qword [rbp - 8]", "disasm": "mov rax, qword [rbp - 8]"},
    {"offset": 0x401162, "opcode": "sub rax, qword fs:[0x28]", "disasm": "sub rax, qword fs:[0x28]"},
    {"offset": 0x401166, "opcode": "je 0x40116d", "disasm": "je 0x40116d"},
    {"offset": 0x401168, "opcode": "call 0x401030", "disasm": "call 0x401030"},
    {"offset": 0x40116d, "opcode": "leave", "disasm": "leave"},
    {"offset": 0x40116e, "opcode": "ret", "disasm": "ret"},
]


def main():
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else PROJECT / "preview"
    out_dir.mkdir(parents=True, exist_ok=True)
    trace = simulate_function(SAMPLE_OPS, "main", 0x401136)
    print(f"steps={len(trace.steps)} max={trace.max_index}")
    for i, st in enumerate(trace.steps):
        offs = ",".join(f"{r.kind}:{r.offset:+d}" for r in st.refs)
        print(f"{i:02d} rsp={st.rsp:+d} rbp={st.rbp} slots={len(st.slots)} refs=[{offs}] {st.text}")

    app = QApplication(sys.argv[:1])
    canvas = StackCanvas()
    canvas.resize(1080, 600)
    for idx in (0, 5, 6, 13, 14, 15):
        if idx > trace.max_index:
            continue
        canvas.set_trace(trace, idx)
        image = canvas.grab()
        path = out_dir / f"step-{idx:02d}.png"
        print("saved", path, image.save(str(path)))
    # mid-animation frame showing the variable token sliding into its cell
    canvas.set_trace(trace, 5)
    canvas._anim_t0 = time.monotonic() - 0.20
    canvas._anim_duration = 0.55
    image = canvas.grab()
    path = out_dir / "step-05-anim.png"
    print("saved", path, image.save(str(path)))


if __name__ == "__main__":
    main()
