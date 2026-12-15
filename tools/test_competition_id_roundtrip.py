"""Round-trip competition IDs in three synthetic records. No game inputs."""
import mkleague as m


def test_competition_id_roundtrip():
    layouts = (
        (m.COMP, m.set_comp_cid, m.comp_cid),
        (m.REG, m.set_reg_cid, m.reg_cid),
        (m.ENT, m.set_ent_cid, m.ent_cid),
    )
    previous = m.CID_WIDE
    try:
        for wide, bound in ((False, 256), (True, m.CID_LIMIT)):
            m.CID_WIDE = wide
            for size, put, read in layouts:
                rows = bytearray(size * 3)
                for cid in range(bound):
                    put(rows, cid, size)
                    assert read(rows, size) == cid, (read.__name__, cid)
                # Reusing a previously wide row must also clear its high byte.
                put(rows, 1, size)
                assert read(rows, size) == 1, read.__name__
                assert not any(rows[:size]) and not any(rows[2 * size:]), put.__name__
                for invalid in (-1, bound):
                    before = bytes(rows)
                    try:
                        put(rows, invalid, size)
                    except ValueError:
                        assert rows == before, (put.__name__, invalid)
                    else:
                        raise AssertionError((put.__name__, invalid))
    finally:
        m.CID_WIDE = previous


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    test_competition_id_roundtrip()
    print("Competition ID round trips passed for narrow and wide tables")
