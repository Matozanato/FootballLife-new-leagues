"""Exercise Studio competition ID storage without opening any game files."""
import argparse
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


def exercise(m, limit):
    layouts = (
        (m.COMP, m.set_comp_cid, m.comp_cid),
        (m.REG, m.set_reg_cid, m.reg_cid),
        (m.ENT, m.set_ent_cid, m.ent_cid),
    )
    previous = m.CID_WIDE
    try:
        for wide, bound in ((False, 256), (True, limit)):
            m.CID_WIDE = wide
            for size, put, read in layouts:
                rows = bytearray(size * 3)
                for cid in range(bound):
                    put(rows, cid, size)
                    if read(rows, size) != cid:
                        raise ValueError(f"{read.__name__} lost ID {cid}")
                if any(rows[:size]) or any(rows[2*size:]):
                    raise ValueError(f"{put.__name__} changed a neighboring record")
                for invalid in (-1, bound):
                    before = bytes(rows)
                    try:
                        put(rows, invalid, size)
                    except ValueError:
                        if rows != before:
                            raise ValueError("Rejected ID changed the record")
                    else:
                        raise ValueError(f"{put.__name__} accepted {invalid}")
            print(f"All three layouts passed for 0..{bound - 1}")
    finally:
        m.CID_WIDE = previous


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("studio", type=Path, help="Root of an offline Studio source tree")
    parser.add_argument("--limit", type=int, choices=(1024, 4096), required=True)
    args = parser.parse_args()
    tools = args.studio.resolve() / "tools"
    if not (tools / "mkleague.py").is_file():
        parser.error("Expected tools/mkleague.py")
    with TemporaryDirectory() as tmp:
        os.environ.update(FL26_DIR=tmp, FL26_EXE=str(Path(tmp) / "missing.exe"),
                          FL26_SIDER=tmp, FL26_PESDB="", FL26_OUT=tmp)
        sys.path.insert(0, str(tools))
        import mkleague
        exercise(mkleague, args.limit)


if __name__ == "__main__":
    main()
