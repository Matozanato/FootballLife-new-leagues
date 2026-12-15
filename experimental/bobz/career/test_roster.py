"""Emulate the assembled guard with fictional keys. No game inputs."""
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory

from unicorn import Uc, UC_ARCH_X86, UC_MODE_64
from unicorn.x86_const import (UC_X86_REG_RAX, UC_X86_REG_RCX, UC_X86_REG_RSI,
                               UC_X86_REG_RSP, UC_X86_REG_RIP)
from roster import assemble


def run(code):
    cpu = Uc(UC_ARCH_X86, UC_MODE_64)
    base, team, stack, caller = 0x10000, 0x20000, 0x30000, 0x40000
    resume, skip = base + 2048, base + 3072
    for address in (base, team, stack):
        cpu.mem_map(address, 4096)
    cpu.mem_write(base, struct.pack("<QQQ", resume, skip, caller) + code[24:])
    for count, pid, origin, blocked in [(2, 80001, caller, True), (2, 80002, caller, True),
                                         (2, 80003, caller, False), (2, 80001, caller+1, False),
                                         (0, 80001, caller, False), (2, 0, caller, False),
                                         (2, 0xffffffff, caller, False), (39, 80002, caller, True)]:
        original = bytearray(0x690)
        struct.pack_into("<QQ", original, 0x14c, (80001 << 32) | 9, (80002 << 32) | 65535)
        struct.pack_into("<H", original, 0x426, 0x8000 | count)
        cpu.mem_write(team, bytes(original))
        cpu.mem_write(stack + 0xa28, struct.pack("<Q", origin))
        incoming = (pid << 32) | 9
        for reg, value in [(UC_X86_REG_RSI, team), (UC_X86_REG_RCX, count),
                           (UC_X86_REG_RSP, stack), (UC_X86_REG_RAX, incoming)]:
            cpu.reg_write(reg, value)
        target = skip if blocked else resume
        cpu.emu_start(base + 32, target, count=400)
        if not blocked:
            struct.pack_into("<Q", original, 0x14c + 8*count, incoming)
            assert cpu.reg_read(UC_X86_REG_RAX) == (0x8000 | count)
        assert cpu.reg_read(UC_X86_REG_RIP) == target
        assert cpu.mem_read(team, len(original)) == original
    assert int.from_bytes(cpu.mem_read(base+24, 4), "little") == 3
    print("Eight synthetic roster paths passed")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        sys.exit("Run test_roster.py with Zig path and assertions enabled")
    with TemporaryDirectory() as work:
        run(assemble(Path(sys.argv[1]).resolve(), Path(work)))
