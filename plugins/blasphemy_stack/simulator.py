"""Static stack simulator for Blasphemy Cutter.

Pure Python (no Qt, no Cutter dependency) so it can be unit-tested standalone.
It consumes Rizin instruction dicts (from `pdfj`/`pdj`) and produces a
progressive list of stack states: rsp/rbp offsets, stack slots and the
instructions that touched them.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

_REG_FAMILIES = {
    "al": "rax", "ah": "rax", "ax": "rax", "eax": "rax", "rax": "rax",
    "bl": "rbx", "bh": "rbx", "bx": "rbx", "ebx": "rbx", "rbx": "rbx",
    "cl": "rcx", "ch": "rcx", "cx": "rcx", "ecx": "rcx", "rcx": "rcx",
    "dl": "rdx", "dh": "rdx", "dx": "rdx", "edx": "rdx", "rdx": "rdx",
    "sil": "rsi", "si": "rsi", "esi": "rsi", "rsi": "rsi",
    "dil": "rdi", "di": "rdi", "edi": "rdi", "rdi": "rdi",
    "bpl": "rbp", "bp": "rbp", "ebp": "rbp", "rbp": "rbp",
    "spl": "rsp", "sp": "rsp", "esp": "rsp", "rsp": "rsp",
}
for _n in range(8, 16):
    _REG_FAMILIES[f"r{_n}"] = f"r{_n}"
    _REG_FAMILIES[f"r{_n}d"] = f"r{_n}"
    _REG_FAMILIES[f"r{_n}w"] = f"r{_n}"
    _REG_FAMILIES[f"r{_n}b"] = f"r{_n}"

_SIZE_BY_PREFIX = {
    "byte": 1,
    "word": 2,
    "dword": 4,
    "qword": 8,
    "xmmword": 16,
    "oword": 16,
    "tbyte": 10,
}

_ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def clean_text(value) -> str:
    text = _ANSI_RE.sub("", str(value or ""))
    return " ".join(text.replace("\t", " ").split())


def reg_family(name: str) -> str:
    return _REG_FAMILIES.get(name.strip().lower(), name.strip().lower())


def is_reg(token: str) -> bool:
    return token.strip().lower() in _REG_FAMILIES


def parse_int(token: str) -> Optional[int]:
    t = token.strip().lower().replace("_", "")
    if not t:
        return None
    try:
        if t.startswith("-0x"):
            return -int(t[3:], 16)
        if t.startswith("+0x"):
            return int(t[3:], 16)
        if t.startswith("0x"):
            val = int(t, 16)
            # Rizin may print negative displacements as large unsigned hex.
            if val >= 0x8000000000000000:
                val -= 0x10000000000000000
            return val
        return int(t, 10)
    except ValueError:
        return None


def split_operands(text: str) -> List[str]:
    parts: List[str] = []
    cur: List[str] = []
    depth = 0
    for ch in text:
        if ch in "[(":
            depth += 1
        elif ch in "])":
            depth = max(0, depth - 1)
        if ch == "," and depth == 0:
            parts.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    tail = "".join(cur).strip()
    if tail:
        parts.append(tail)
    return parts


def mem_size(operand: str) -> int:
    low = operand.strip().lower()
    for prefix, size in _SIZE_BY_PREFIX.items():
        if low.startswith(prefix + " "):
            return size
    return 8


@dataclass
class StackRef:
    offset: int
    kind: str  # write, read, push, pop, call, ret, address
    size: int = 8
    operand: str = ""
    transient: bool = False

    @property
    def action_label(self) -> str:
        return {
            "write": "writes",
            "read": "reads",
            "push": "pushes",
            "pop": "pops",
            "call": "pushes return addr",
            "ret": "pops return addr",
            "address": "address of",
        }.get(self.kind, self.kind)


@dataclass
class Slot:
    offset: int
    size: int = 8
    value: str = "?"
    label: str = ""

    def clone(self) -> "Slot":
        return Slot(self.offset, self.size, self.value, self.label)


@dataclass
class Step:
    index: int
    address: int
    text: str
    mnemonic: str
    rsp: int
    rbp: Optional[int]
    slots: Dict[int, Slot]
    refs: List[StackRef] = field(default_factory=list)
    note: str = ""
    touches_stack: bool = False

    def slot_list(self) -> List[Slot]:
        return sorted(self.slots.values(), key=lambda s: s.offset, reverse=True)


@dataclass
class Trace:
    function_name: str
    function_addr: int
    steps: List[Step]

    @property
    def max_index(self) -> int:
        return len(self.steps) - 1


def parse_mem(operand: str, rsp: int, rbp: Optional[int]) -> Optional[Tuple[int, int, str]]:
    """Return (slot_offset, size, base) for a simple [rsp/rbp +/- disp] operand."""
    if operand is None:
        return None
    m = re.search(r"\[([^\]]+)\]", operand)
    if not m:
        return None
    inner = m.group(1).strip()
    if inner.lower().startswith("fs:") or "rip" in inner.lower():
        return None
    m2 = re.match(r"^(rsp|rbp)\s*(?:([+-])\s*(.+?))?\s*$", inner, re.IGNORECASE)
    if not m2:
        return None
    base = m2.group(1).lower()
    disp = 0
    if m2.group(3):
        val = parse_int(m2.group(3))
        if val is None:
            return None
        disp = -val if m2.group(2) == "-" else val
    if base == "rsp":
        return rsp + disp, mem_size(operand), base
    if rbp is None:
        return None
    return rbp + disp, mem_size(operand), base


def slot_label(offset: int, rbp: Optional[int], value: str, current: Optional[Slot]) -> str:
    low = value.lower()
    if "canary" in low or "fs:[0x28]" in low:
        return "stack canary"
    if rbp is not None:
        rel = offset - rbp
        if rel == 0:
            return "saved rbp"
        if rel == 8:
            return "return address"
        if rel > 8:
            return "argument / caller"
        return "local variable"
    if offset == 0:
        return "return address"
    if offset > 0:
        return "caller stack"
    if current and current.label:
        return current.label
    return "stack"


def symbolic_source(src: str, regs: Dict[str, str]) -> str:
    s = src.strip()
    if "fs:[0x28]" in s.lower() or "fs: [0x28]" in s.lower():
        return "stack canary"
    if is_reg(s):
        fam = reg_family(s)
        val = regs.get(fam)
        if val:
            if "canary" in val.lower():
                return "stack canary"
            return val
        return fam
    return s


def format_offset(offset: int) -> str:
    if offset == 0:
        return "rsp+0"
    sign = "+" if offset > 0 else "-"
    return f"rsp{sign}0x{abs(offset):x}"


def simulate_function(ops: List[dict], function_name: str = "", function_addr: int = 0) -> Trace:
    rsp = 0
    rbp: Optional[int] = None
    slots: Dict[int, Slot] = {
        0: Slot(offset=0, size=8, value="return address", label="return address")
    }
    regs: Dict[str, str] = {}

    steps: List[Step] = [
        Step(
            index=0,
            address=function_addr,
            text="— function entry —",
            mnemonic="",
            rsp=rsp,
            rbp=rbp,
            slots={k: v.clone() for k, v in slots.items()},
            note="stack contains the caller's return address",
        )
    ]

    for op in ops or []:
        addr = int(op.get("offset") or 0)
        text = clean_text(op.get("opcode") or op.get("disasm") or "")
        if not text:
            continue
        mnemonic, _, rest = text.partition(" ")
        mnemonic = mnemonic.lower()
        operands_text = rest.strip()
        operands = split_operands(operands_text) if operands_text else []

        refs: List[StackRef] = []
        notes: List[str] = []
        transient_slots: Dict[int, Slot] = {}
        before_state = (rsp, rbp, {k: (v.value, v.label) for k, v in slots.items()})

        def add_ref(offset: int, kind: str, size: int = 8, operand: str = "", transient: bool = False):
            refs.append(StackRef(offset=offset, kind=kind, size=size, operand=operand, transient=transient))

        # --- control/flow instructions -------------------------------------
        if mnemonic in ("push", "pushq") and operands:
            src = operands[0]
            rsp -= 8
            value = symbolic_source(src, regs)
            label = "saved rbp" if reg_family(src) == "rbp" else "pushed value"
            slots[rsp] = Slot(offset=rsp, size=8, value=value, label=label)
            add_ref(rsp, "push", 8, src)
            notes.append(f"rsp -= 8 ; [{format_offset(rsp)}] = {value}")
        elif mnemonic in ("pop", "popq") and operands:
            dest = operands[0]
            size = 8
            slot = slots.get(rsp)
            value = slot.value if slot else "?"
            add_ref(rsp, "pop", size, dest)
            if is_reg(dest):
                regs[reg_family(dest)] = value
            if reg_family(dest) == "rbp":
                rbp = None
            notes.append(f"{dest} <- [{format_offset(rsp)}] ({value})")
            rsp += 8
        elif mnemonic == "leave":
            if rbp is not None:
                rsp = rbp
                slot = slots.get(rsp)
                value = slot.value if slot else "saved rbp"
                add_ref(rsp, "pop", 8, "rbp")
                rsp += 8
                rbp = None
                notes.append(f"rsp = rbp ; pop rbp ({value})")
            else:
                notes.append("leave (unknown rbp)")
        elif mnemonic in ("ret", "retq", "retn"):
            imm = parse_int(operands[0]) if operands else 0
            add_ref(rsp, "ret", 8, operands[0] if operands else "")
            notes.append("ret: pops the return address")
            rsp += 8 + (imm or 0)
        elif mnemonic == "call":
            # A call pushes the return address for the duration of the call;
            # once it returns, rsp is restored. We show the transient slot.
            target = operands_text
            off = rsp - 8
            transient_slots[off] = Slot(offset=off, size=8, value="return address (call)", label="call frame")
            add_ref(off, "call", 8, target, transient=True)
            notes.append("call: pushes return address, then returns")
            for volatile in ("rax", "rcx", "rdx", "rsi", "rdi", "r8", "r9", "r10", "r11"):
                regs.pop(volatile, None)

        # --- stack pointer arithmetic --------------------------------------
        elif mnemonic in ("sub", "add") and len(operands) >= 2 and reg_family(operands[0]) == "rsp":
            imm = parse_int(operands[1])
            if imm is not None:
                if mnemonic == "sub":
                    rsp -= imm
                    notes.append(f"rsp -= 0x{imm:x} → {format_offset(rsp)}")
                else:
                    rsp += imm
                    notes.append(f"rsp += 0x{imm:x} → {format_offset(rsp)}")
            else:
                notes.append(f"{mnemonic} rsp, {operands[1]} (unknown delta)")
        elif mnemonic == "and" and len(operands) >= 2 and reg_family(operands[0]) == "rsp":
            imm = parse_int(operands[1])
            notes.append(f"and rsp, {operands[1]} (stack alignment)")
            if imm is not None and imm != 0:
                # align relative to an arbitrary entry alignment (approximation)
                aligned = rsp & ~(abs(imm) - 1) if imm > 0 else rsp
                # avoid an unrealistic positive jump; just keep a note for alignment
                if aligned <= rsp:
                    rsp = aligned
        elif mnemonic == "mov" and len(operands) >= 2:
            dest, src = operands[0], operands[1]
            dlow = dest.strip().lower()
            slow = src.strip().lower()
            if reg_family(dest) == "rsp" and reg_family(src) == "rbp":
                if rbp is not None:
                    rsp = rbp
                    notes.append(f"rsp = rbp → {format_offset(rsp)}")
            elif reg_family(dest) == "rbp" and reg_family(src) == "rsp":
                rbp = rsp
                notes.append(f"rbp = rsp → {format_offset(rbp)}")
            elif "fs:[0x28]" in slow or "fs: [0x28]" in slow:
                if is_reg(dest):
                    regs[reg_family(dest)] = "stack canary"
                    notes.append(f"{dest} <- stack canary (fs:[0x28])")
            elif is_reg(dest) and "[rsp" not in slow and "[rbp" not in slow:
                if is_reg(src):
                    regs[reg_family(dest)] = regs.get(reg_family(src), reg_family(src))
                elif parse_int(src) is not None:
                    regs[reg_family(dest)] = src.strip()
                elif "fs:" in slow:
                    pass
                else:
                    regs.pop(reg_family(dest), None)
            else:
                # memory involved
                dmem = parse_mem(dest, rsp, rbp)
                smem = parse_mem(src, rsp, rbp)
                if dmem and not smem:
                    off, size, base = dmem
                    value = symbolic_source(src, regs)
                    cur = slots.get(off)
                    label = slot_label(off, rbp, value, cur)
                    slots[off] = Slot(offset=off, size=size, value=value, label=label)
                    add_ref(off, "write", size, src)
                    notes.append(f"[{format_offset(off)}] ← {value} ({label})")
                elif smem and not dmem:
                    off, size, base = smem
                    slot = slots.get(off) or Slot(offset=off, size=size, value="?", label=slot_label(off, rbp, "?", None))
                    add_ref(off, "read", size, dest)
                    if is_reg(dest):
                        regs[reg_family(dest)] = slot.value if slot.value not in ("?", "") else (slot.label or "?")
                    notes.append(f"{dest} ← [{format_offset(off)}] ({slot.value})")
                elif "fs:[0x28]" in slow:
                    # e.g. mov rax, qword fs:[0x28] handled above; store to fs ignored
                    pass
        elif mnemonic == "lea" and len(operands) >= 2:
            dest, src = operands[0], operands[1]
            smem = parse_mem(src, rsp, rbp)
            if smem:
                off, size, base = smem
                cur = slots.get(off)
                if cur is None:
                    transient_slots[off] = Slot(offset=off, size=size, value="(address)", label="pointed cell")
                add_ref(off, "address", size, dest)
                notes.append(f"{dest} = address of {format_offset(off)}")
                if is_reg(dest):
                    regs[reg_family(dest)] = f"&{format_offset(off)}"
        else:
            # generic memory operands (cmp, test, inc, add [mem], ...)
            for idx, operand in enumerate(operands):
                mm = parse_mem(operand, rsp, rbp)
                if not mm:
                    continue
                off, size, base = mm
                if idx == 0 and mnemonic not in ("cmp", "test", "bt", "call", "jmp", "push"):
                    if mnemonic in ("inc", "dec", "add", "sub", "xor", "and", "or", "neg", "not", "shl", "shr", "sar"):
                        old = slots.get(off)
                        old_val = old.value if old and old.value not in ("?", "") else "?"
                        imm = parse_int(operands[1]) if len(operands) > 1 else None
                        new_val = "?"
                        if mnemonic == "inc" and old_val != "?":
                            new_val = f"{old_val} + 1"
                        elif mnemonic == "dec" and old_val != "?":
                            new_val = f"{old_val} - 1"
                        elif mnemonic == "add" and imm is not None and old_val != "?":
                            new_val = f"{old_val} + 0x{imm:x}" if imm else old_val
                        elif mnemonic == "sub" and imm is not None and old_val != "?":
                            new_val = f"{old_val} - 0x{imm:x}" if imm else old_val
                        slots[off] = Slot(offset=off, size=size, value=new_val, label=slot_label(off, rbp, new_val, old))
                    add_ref(off, "write", size, operand)
                    notes.append(f"{mnemonic} on [{format_offset(off)}]")
                else:
                    add_ref(off, "read", size, operand)
                    notes.append(f"{mnemonic} reads [{format_offset(off)}]")
            if "fs:[0x28]" in operands_text.lower() or "fs: [0x28]" in operands_text.lower():
                notes.append("comparison with stack canary")

        # snapshot for this instruction
        snapshot = {k: v.clone() for k, v in slots.items()}
        for k, v in transient_slots.items():
            snapshot.setdefault(k, v.clone())
        state_changed = before_state != (rsp, rbp, {k: (v.value, v.label) for k, v in slots.items()})
        steps.append(
            Step(
                index=len(steps),
                address=addr,
                text=text,
                mnemonic=mnemonic,
                rsp=rsp,
                rbp=rbp,
                slots=snapshot,
                refs=refs,
                note=" ; ".join(notes),
                touches_stack=bool(refs) or state_changed,
            )
        )

    return Trace(function_name=function_name, function_addr=function_addr, steps=steps)
