r"""mkmpcol.py -- a "matches played" column (MP) in the game's standings tables.

The standings screen (a league's table, the League Phase of the UEFA cups) is the layout
common/menu/general/rankingTeam.bin: Teams, Points, W, D, L, F, A, GD. The game keeps each club's
matches played in its table row (byte 0x0f) but no cell shows it. This writes a copy of the layout
into the world with an MP column between Points and W (A stays); fl26swiss.dll fills it (mp_fill:
the number in num_MatchesPlayed, "MP" in the top row's title_MatchesPlayed). Without this layout
the DLL finds no such cell and the table stays the game's.

    python mkmpcol.py --root <world livecpk root> --game <game folder> [--base <layout>]
    python mkmpcol.py --base <layout> --out <file>

  --root   the world's livecpk root: the layout is written there
  --game   where the game's layout comes from: the sider.ini roots other than the world, in their
           order, then the game's CPKs (mkcatflags.Source)
  --base   this layout instead
  --out    write here instead of the root

What changes, in the AP2 (Flash-like) movie inside the layout's TXP2 container:
  - the row sprite (choice_*, sprite 16) gets num_MatchesPlayed, a copy of num_Points, and the
    seven number columns move closer together to make room (in place, no size change);
  - the header (listHeader, sprite 15) gets nothing: a new cell there is never found by the game
    (its finder knows only the cells the layout's AS3 names), so each row also gets
    title_MatchesPlayed 44 px above its number -- just over the row, in the header line for the
    top one -- and the DLL writes "MP" into the top row's only, in title_Points' colour;
  - the names go to the end of the AP2's string table, the byte-swap list is made again, and the
    AP2 grows in place: the container's tables after it move along (appending the AP2 at the end
    of the container and repointing it left the screen empty in the game);
  - (0.3.0) each row also gets flZone, the zone strip on its left edge (ZONE_CELL): the DLL
    colours it by the row's place (Europe, up, play-off, down). A new name starts on a multiple
    of 4 in the string table: the game finds a cell only by such a name;
  - (lab 15/12/2026) the points column's band, flPtsBand, under num_Points, and the legend's cells,
    flLegC0..4 / flLegT0..4, under the table (PTS_BAND, style_cells): fl26swiss.dll fills them from
    the user's modules\fl26zonas.txt.
Each new cell goes after the last of its frame's tags, the header cell before num_MatchesPlayed:
placed after it, it was never found (2026-10-21). The layout is checked against the one this was
made for (sprites, cells, x positions) first; another one is left as it is.
"""
import os, struct, sys, zlib

PACKAGE = "common/menu/general/rankingTeam.bin"
NEW_NUM, NEW_HEAD = "num_MatchesPlayed", "title_MatchesPlayed"
COLS = ["Points", "Wins", "Draw", "Losses", "Goals", "GoalsConceded", "GoalsDifference"]
# the number columns' x (px) in frame 0 (a row on screen) and frame 3 (upDownDisp_off): the game's
# own seven, then ours -- eight in the room of seven, MP second
XS_GAME_ON = [650, 791, 932, 1073, 1214, 1355, 1496]
XS_ON = [650, 772, 894, 1016, 1138, 1260, 1382, 1504]
XS_OFF = [614, 738, 862, 986, 1110, 1234, 1358, 1482]
# the new cell has no __setProp of its own (alignment), so its text sits left in the cell where the
# others are centred: 44 px to the right puts the number halfway between Points and W (Pts 805,
# MP 882, W 1047 measured at 1920 wide, 2026-10-21)
MP_DX = 44
# the header cell: 44 px over the row's numbers (the header's titles sit 45 px over the first
# row's) and 13 px left of the number (measured: "MP" centred over it, as Points and W are)
HEAD_DX, HEAD_DY = -13, -44
ROW_SPRITE, HEAD_SPRITE = 16, 15
# the zone strip (0.3.0, mato 2026-11-01, vmican's idea): a coloured strip on the left edge of a
# row whose place goes to the Champions League (or the Libertadores, the AFC Champions League), the
# Europa League, the Conference League, up a division, a play-off, or down. The cell flZone is a
# copy of num_Points' (a text cell: the row's finder knows those; copies of the plate it never
# found, and text cells only by a name that starts on 4, see add_string); fl26swiss.dll (zone_fill) writes "▌"
# (left half block) into it in the zone's colour, or nothing, at FontScale 1.85: as tall as the row,
# on its left edge (seen in FL26 2.2 on 2026-11-01 in the HNL, the Druga NL and the Bosnian league).
# Text is not scaled by the cell's matrix: ZONE_A/ZONE_D are the matrix it was placed with, kept so
# ZONE_X/ZONE_Y stay where they were measured
ZONE_CELL, ZONE_DEPTH = "flZone", 22
ZONE_X, ZONE_Y, ZONE_A, ZONE_D = -4, -18, 717, 1946
# the table in the official graphic's style (lab 15/12/2026; fl26swiss.c zt_points, zt_legend):
#   - flPtsBand, the points column's band: a copy of num_Points at depth 12 -- over the plate (1), under the number (13)
#     -- at the number's x in frame 0 and in frame 3, at flZone's y; the DLL fills it with full blocks at flZone's scale
#     (as tall as the row) and gives it the number's AlignH, so it is centred on the number whatever its width;
#   - the legend: LEG_N colour chips (flLegC0..) and texts (flLegT0..), copies of num_Points in frame 0 only, LEG_Y
#     below the row and LEG_STEP apart from LEG_X; the DLL writes the top row's (choice_0) only, so they show once,
#     under the table. Measured on the Promedios page at 1920 wide (prueba 18, 2026-12-03): a left-aligned text starts
#     106 px right of its cell's x (teamName 212 -> 318, num_MatchesPlayed 816 -> 922), a row is 45 px, the table ends at
#     y 970 and "Atrás" sits at y 1005 from x 100 to 260: the legend from x 330, its middle near y 1010.
# Only depths the row leaves free, below its last (29, the cursor's rect): cells at depths past the row's own left the
# standings blank, then crashed the game (docs/research/research-findings.md, 2026-11-01).
PTS_BAND, PTS_BAND_DEPTH = "flPtsBand", 12
LEG_N = 5
LEG_CHIP, LEG_TEXT = "flLegC%d", "flLegT%d"
LEG_CHIP_DEPTHS, LEG_TEXT_DEPTHS = [2, 4, 6, 8, 10], [18, 20, 24, 26, 28]
LEG_X, LEG_STEP, LEG_TDX, LEG_Y = 224, 290, 22, 730

# TXP2 header: feature bit -> bytes of its entry
TXP2_ORDER = [(0x1, 8), (0x2, 4), (0x8, 8), (0x10, 4), (0x40, 8), (0x80, 4), (0x100, 8),
              (0x200, 4), (0x400, 4), (0x800, 8), (0x1000, 4), (0x2000, 8), (0x4000, 4),
              (0x8000, 4), (0x10000, 4), (0x20000, 4)]
SWL = {1: 2, 2: 4, 3: 8}


class Unknown(Exception):
    """not the layout this was made for"""


def decode_swaps(di):
    """the container's byte-swap list -> [(offset, bytes)]"""
    out, pos = [], 0
    for i in range(0, len(di), 2):
        w = struct.unpack_from('<H', di, i)[0]
        if w == 0:
            break
        pos += (w & 0x7f) * 2
        typ, loops = (w >> 13) & 7, (w >> 7) & 0x3f
        if typ == 0:
            pos += 256 * loops
            continue
        for _ in range(loops + 1):
            out.append((pos, SWL[typ]))
            pos += SWL[typ]
    return out


def encode_swaps(sw):
    words, pos, i = [], 0, 0
    rev = {2: 1, 4: 2, 8: 3}
    while i < len(sw):
        p, n = sw[i]
        j = i
        while j + 1 < len(sw) and j + 1 - i < 64 and sw[j + 1] == (sw[j][0] + n, n):
            j += 1
        gap = p - pos
        assert gap >= 0 and gap % 2 == 0, (p, pos)
        while gap > 254:
            loops = min(63, gap // 256)
            if loops == 0:
                words.append(127)
                gap -= 254
                continue
            words.append(loops << 7)
            gap -= 256 * loops
        words.append((rev[n] << 13) | ((j - i) << 7) | (gap // 2))
        pos = p + n * (j - i + 1)
        i = j + 1
    words.append(0)
    return b''.join(struct.pack('<H', w) for w in words)


def apply_swaps(data, sw):
    d = bytearray(data)
    for p, n in sw:
        d[p:p + n] = d[p:p + n][::-1]
    return d


class Movie:
    """the AP2 movie, unscrambled (D), with its swap list kept in step"""

    def __init__(self, swf, swaps):
        self.swaps = list(swaps)
        self.D = apply_swaps(swf, swaps)
        if struct.unpack_from('<I', self.D, 4)[0] != len(self.D):
            raise Unknown("AP2 length")
        self.str_off, self.str_size = struct.unpack_from('<II', self.D, 48)
        if self.str_off + self.str_size != len(self.D):
            raise Unknown("the string table does not end the AP2")

    # -- strings (scrambled: byte + 128 + its offset)
    def string_at(self, o):
        s, i = bytearray(), 0
        while True:
            c = (self.D[self.str_off + o + i] - 128 - (o + i)) & 0xff
            if c == 0:
                return s.decode('utf-8', 'replace')
            s.append(c)
            i += 1

    def find_string(self, name):
        i = 0
        while i < self.str_size:
            s = self.string_at(i)
            if s == name and i:
                return i
            i += len(s.encode()) + 1
        return None

    def add_string(self, name):
        # a name starts on 4: the game finds a cell only by a name that does (flZoneECL and
        # flZoneDown at offsets 4600 and 4628 were found, the four at 4582, 4591, 4610 and 4619
        # never, 2026-11-01); the room before it is empty strings
        while self.str_size % 4:
            self.D += bytes([(128 + self.str_size) & 0xff])
            self.str_size += 1
        o = self.str_size
        b = name.encode() + b'\0'
        self.D += bytes(((c + 128 + o + k) & 0xff) for k, c in enumerate(b))
        self.str_size += len(b)
        return o

    def name_offset(self, name):
        o = self.find_string(name)
        return self.add_string(name) if o is None else o

    # -- tags
    def tags_of(self, sub):
        """[(offset of tag word, tag id, size)] of the tag list whose header is at sub"""
        fl, nl, nf, nt, lo, fo, to = struct.unpack_from('<HHIIIII', self.D, sub)
        p, out = sub + to, []
        for _ in range(nt):
            w = struct.unpack_from('<I', self.D, p)[0]
            out.append((p, w >> 22, w & 0x3fffff))
            p += (((w & 0x3fffff) + 3) & ~3) + 4
        return out

    def sprite(self, sid):
        for p, tid, size in self.tags_of(struct.unpack_from('<I', self.D, 36)[0]):
            if tid == 0x79:
                fl, i = struct.unpack_from('<HH', self.D, p + 4)
                if i == sid:
                    return p, p + 4 + struct.unpack_from('<I', self.D, p + 8)[0]
        raise Unknown("no sprite %d" % sid)

    def frames(self, sub):
        nf, fo = struct.unpack_from('<I', self.D, sub + 4)[0], struct.unpack_from('<I', self.D, sub + 16)[0]
        return [(sub + fo + 4 * i, struct.unpack_from('<I', self.D, sub + fo + 4 * i)[0]) for i in range(nf)]

    def place_info(self, p):
        """PLACE_OBJECT at tag word p -> flags, depth, name, offsets of the a/d and tx/ty fields"""
        D = self.D
        flags, depth = struct.unpack_from('<IH', D, p + 4)
        q = p + 12
        info = {'flags': flags, 'depth': depth}
        if flags & 0x80000000:
            q += 4
        if flags & 2:
            q += 2
        if flags & 0x10:
            q += 2
        if flags & 0x20:
            info['name_field'] = q
            info['name'] = self.string_at(struct.unpack_from('<H', D, q)[0])
            q += 2
        if flags & 0x40:
            q += 2
        if flags & 0x20000:
            q += 1
        q = (((q - (p + 4)) + 3) & ~3) + p + 4
        if flags & 0x100:
            info['a'] = q
            q += 8
        if flags & 0x200:
            q += 8
        if flags & 0x400:
            info['tx'] = q
            q += 8
        info['end'] = q
        return info

    def insert(self, pos, blob, rel_swaps):
        assert len(blob) % 4 == 0
        self.D[pos:pos] = blob
        self.str_off += len(blob)
        moved = [(p + len(blob) if p >= pos else p, n) for p, n in self.swaps]
        self.swaps = sorted(moved + [(pos + p, n) for p, n in rel_swaps])

    def tag(self, p):
        w = struct.unpack_from('<I', self.D, p)[0]
        size = w & 0x3fffff
        return w, size, bytearray(self.D[p:p + 4 + ((size + 3) & ~3)])

    def swaps_in(self, p, n):
        return [(q - p, k) for q, k in self.swaps if p <= q < p + n]

    def cells(self, sid, names):
        """{name: (create tag, info)} in frame 0 and {name: (update tag, info)} in frame 3 of
        sprite sid (its 5 frames: on, ..., upDownDisp_off), the update found by the depth"""
        tw, sub = self.sprite(sid)
        tl, fr = self.tags_of(sub), self.frames(sub)
        if len(fr) != 5:
            raise Unknown("sprite %d has %d frames" % (sid, len(fr)))
        f0s, f0n = fr[0][1] & 0xfffff, fr[0][1] >> 20
        f3s, f3n = fr[3][1] & 0xfffff, fr[3][1] >> 20
        create, by_depth, update = {}, {}, {}
        for k in range(f0s, f0s + f0n):
            if tl[k][1] == 0x7f:
                inf = self.place_info(tl[k][0])
                if inf.get('name') in names:
                    create[inf['name']] = (tl[k][0], inf)
                    by_depth[inf['depth']] = inf['name']
        for k in range(f3s, f3s + f3n):
            if tl[k][1] == 0x7f:
                inf = self.place_info(tl[k][0])
                if inf['depth'] in by_depth:
                    update[by_depth[inf['depth']]] = (tl[k][0], inf)
        missing = [n for n in names if n not in create or n not in update]
        if missing:
            raise Unknown("sprite %d has no %s" % (sid, ", ".join(missing)))
        used = {self.place_info(p)['depth'] for p, tid, _ in tl if tid == 0x7f}
        return tw, sub, tl, fr, create, update, used

    def add_cell(self, sid, create_tag, update_tag, rel_c, rel_u):
        """one more cell in sprite sid: its create tag after frame 0's last, its update tag after
        frame 3's last; the frame table, the tag count and the sprite's size follow"""
        tw, sub = self.sprite(sid)
        tl, fr = self.tags_of(sub), self.frames(sub)
        f0s, f0n = fr[0][1] & 0xfffff, fr[0][1] >> 20
        f3s, f3n = fr[3][1] & 0xfffff, fr[3][1] >> 20
        e3, e0 = tl[f3s + f3n - 1], tl[f0s + f0n - 1]
        pos3 = e3[0] + ((e3[2] + 3) & ~3) + 4
        pos0 = e0[0] + ((e0[2] + 3) & ~3) + 4
        assert pos0 < pos3
        self.insert(pos3, bytes(update_tag), rel_u)            # the later one first
        self.insert(pos0, bytes(create_tag), rel_c)
        nt = struct.unpack_from('<I', self.D, sub + 8)[0]
        struct.pack_into('<I', self.D, sub + 8, nt + 2)
        for k, (fp, v) in enumerate(fr):
            s, n = v & 0xfffff, v >> 20
            if k == 0:
                n += 1
            elif k == 3:
                s, n = s + 1, n + 1
            else:
                s += 1 if k < 3 else 2
            struct.pack_into('<I', self.D, fp, s | (n << 20))
        w = struct.unpack_from('<I', self.D, tw)[0]
        struct.pack_into('<I', self.D, tw, (w & ~0x3fffff) | ((w & 0x3fffff) + len(create_tag) + len(update_tag)))

    def finish(self):
        """pad the string table to 4, fix the header; -> (scrambled AP2, swap list)"""
        while len(self.D) % 4:
            self.D += bytes([(128 + self.str_size) & 0xff])
            self.str_size += 1
        struct.pack_into('<I', self.D, 4, len(self.D))
        struct.pack_into('<II', self.D, 48, self.str_off, self.str_size)
        di = encode_swaps(self.swaps)
        assert decode_swaps(di) == self.swaps
        return bytes(apply_swaps(self.D, self.swaps)), di


def header_cell(m, x_on, x_off, depth):
    """title_MatchesPlayed: a copy of the row's num_Points, HEAD_DY over it, white through the
    colour fields the game's layouts use (0x2000 multiply ff000000 and 0x4000 add 00ffffff, one
    u32 each; the DLL gives it title_Points' FontColor as well, which is what draws it white)"""
    names = ['num_Points']
    tw, sub, tl, fr, create, update, used = m.cells(ROW_SPRITE, names)
    if depth in used:
        raise Unknown("depth %d is taken in the row" % depth)
    name = m.name_offset(NEW_HEAD)

    def make(p, inf, x, named):
        w, size, t = m.tag(p)
        flags = struct.unpack_from('<I', t, 4)[0]
        if flags & 0x80007800 or 'tx' not in inf or 'a' not in inf or inf['end'] != p + 4 + size:
            raise Unknown("num_Points' tag is not a plain one")
        sw = m.swaps_in(p, 4 + size)
        struct.pack_into('<I', t, 4, flags | 0x6000)
        struct.pack_into('<H', t, 8, depth)
        if named:
            struct.pack_into('<H', t, inf['name_field'] - p, name)
        struct.pack_into('<ii', t, inf['a'] - p, 1024, 1024)            # no 1.05 zoom: a header
        struct.pack_into('<i', t, inf['tx'] - p, int(round(x * 20)))
        ty = struct.unpack_from('<i', m.D, inf['tx'] + 4)[0]
        struct.pack_into('<i', t, inf['tx'] - p + 4, ty + HEAD_DY * 20)
        t += bytes([0xff, 0, 0, 0, 0, 0xff, 0xff, 0xff])
        struct.pack_into('<I', t, 0, (w & ~0x3fffff) | (size + 8))
        return t, sw + [(4 + size, 4), (8 + size, 4)]

    c, sc = make(*create['num_Points'], x_on, True)
    u, su = make(*update['num_Points'], x_off, False)
    m.add_cell(ROW_SPRITE, c, u, sc, su)


def columns(m, sid, prefix, add):
    """move sprite sid's seven number columns to XS_* and, with add, put num_MatchesPlayed after
    Points (a copy of its cell, at the next depth)"""
    names = [prefix + c for c in COLS]
    order = names[:]
    order.insert(1, prefix + "MatchesPlayed")
    tw, sub, tl, fr, create, update, used = m.cells(sid, names)
    for nm in names:
        i = order.index(nm)
        p, inf = create[nm]
        struct.pack_into('<i', m.D, inf['a'], 1024)
        struct.pack_into('<i', m.D, inf['tx'], int(round(XS_ON[i] * 20)))
        p, inf = update[nm]
        struct.pack_into('<i', m.D, inf['a'], int(round(1.05 * 1024)))
        struct.pack_into('<i', m.D, inf['tx'], int(round(XS_OFF[i] * 20)))
    if not add:
        return
    tp, tinf = create[prefix + "Points"]
    up, uinf = update[prefix + "Points"]
    depth = tinf['depth'] + 1
    if depth in used:
        raise Unknown("depth %d is taken in sprite %d" % (depth, sid))
    name = m.name_offset(NEW_NUM)
    _, size_c, c = m.tag(tp)
    _, size_u, u = m.tag(up)
    sc, su = m.swaps_in(tp, len(c)), m.swaps_in(up, len(u))
    struct.pack_into('<H', c, 8, depth)
    struct.pack_into('<H', c, tinf['name_field'] - tp, name)
    struct.pack_into('<i', c, tinf['tx'] - tp, int(round(XS_ON[1] * 20)))
    struct.pack_into('<H', u, 8, depth)
    struct.pack_into('<i', u, uinf['tx'] - up, int(round(XS_OFF[1] * 20)))
    m.add_cell(sid, c, u, sc, su)


def add_cell0(m, sid, tag, rel):
    """one more cell in frame 0 of sprite sid only (after its last tag): the later frames start
    one tag on, the tag count and the sprite's size follow"""
    tw, sub = m.sprite(sid)
    tl, fr = m.tags_of(sub), m.frames(sub)
    f0s, f0n = fr[0][1] & 0xfffff, fr[0][1] >> 20
    e0 = tl[f0s + f0n - 1]
    m.insert(e0[0] + ((e0[2] + 3) & ~3) + 4, bytes(tag), rel)
    struct.pack_into('<I', m.D, sub + 8, struct.unpack_from('<I', m.D, sub + 8)[0] + 1)
    for k, (fp, v) in enumerate(fr):
        s, n = v & 0xfffff, v >> 20
        if k == 0:
            n += 1
        else:
            s += 1
        struct.pack_into('<I', m.D, fp, s | (n << 20))
    w = struct.unpack_from('<I', m.D, tw)[0]
    struct.pack_into('<I', m.D, tw, (w & ~0x3fffff) | ((w & 0x3fffff) + len(tag)))


def zone_cells(m):
    """the zone strip's cell in the rows (see ZONE_CELL): a copy of num_Points' tag at the row's
    left edge, the last of frame 0"""
    _, sub = m.sprite(ROW_SPRITE)
    tl, fr = m.tags_of(sub), m.frames(sub)
    f0s, f0n = fr[0][1] & 0xfffff, fr[0][1] >> 20
    f0 = {}
    for p, tid, _ in tl[f0s:f0s + f0n]:
        if tid == 0x7f:
            inf = m.place_info(p)
            f0[inf.get('name')] = (p, inf)
    used = {m.place_info(p)['depth'] for p, tid, _ in tl if tid == 0x7f}
    if "num_Points" not in f0:
        raise Unknown("the row has no num_Points")
    if ZONE_DEPTH in used:
        raise Unknown("depth %d is taken in the row" % ZONE_DEPTH)
    tp, tinf = f0["num_Points"]
    w, size, t = m.tag(tp)
    flags = struct.unpack_from('<I', t, 4)[0]
    if flags & 0x80007800 or 'tx' not in tinf or 'a' not in tinf or tinf['end'] != tp + 4 + size:
        raise Unknown("num_Points' tag is not a plain one")
    sw = m.swaps_in(tp, 4 + size)
    struct.pack_into('<H', t, 8, ZONE_DEPTH)
    struct.pack_into('<H', t, tinf['name_field'] - tp, m.name_offset(ZONE_CELL))
    struct.pack_into('<ii', t, tinf['a'] - tp, ZONE_A, ZONE_D)
    struct.pack_into('<ii', t, tinf['tx'] - tp, ZONE_X * 20, ZONE_Y * 20)
    add_cell0(m, ROW_SPRITE, t, sw)


def copy_place(m, p, inf, depth, name=None, xy=None, y=None):
    """a copy of the PLACE_OBJECT at p (a plain one: name, matrix, translation) at depth, with name (an offset in the
    string table), at xy (px), or with only its y moved; -> (tag bytes, its byte swaps)"""
    w, size, t = m.tag(p)
    flags = struct.unpack_from('<I', t, 4)[0]
    if flags & 0x80007800 or 'tx' not in inf or inf['end'] != p + 4 + size:
        raise Unknown("the tag at %d is not a plain one" % p)
    sw = m.swaps_in(p, 4 + size)
    struct.pack_into('<H', t, 8, depth)
    if name is not None:
        if 'name_field' not in inf:
            raise Unknown("the tag at %d has no name" % p)
        struct.pack_into('<H', t, inf['name_field'] - p, name)
    if xy is not None:
        struct.pack_into('<ii', t, inf['tx'] - p, int(round(xy[0] * 20)), int(round(xy[1] * 20)))
    elif y is not None:
        struct.pack_into('<i', t, inf['tx'] - p + 4, int(round(y * 20)))
    return t, sw


def style_cells(m):
    """the points band and the legend (see PTS_BAND): flPtsBand in frames 0 and 3, the legend's cells in frame 0"""
    _, sub = m.sprite(ROW_SPRITE)
    tl = m.tags_of(sub)
    used = {m.place_info(p)['depth'] for p, tid, _ in tl if tid == 0x7f}
    ours = [PTS_BAND_DEPTH] + LEG_CHIP_DEPTHS + LEG_TEXT_DEPTHS
    taken = [d for d in ours if d in used]
    if taken:
        raise Unknown("depths %s are taken in the row" % taken)
    if max(ours) > max(used):
        raise Unknown("depth %d is past the row's last, %d" % (max(ours), max(used)))
    name = m.name_offset(PTS_BAND)
    _, _, _, _, create, update, _ = m.cells(ROW_SPRITE, ["num_Points"])
    c, sc = copy_place(m, *create["num_Points"], PTS_BAND_DEPTH, name=name, y=ZONE_Y)
    u, su = copy_place(m, *update["num_Points"], PTS_BAND_DEPTH, y=ZONE_Y)
    m.add_cell(ROW_SPRITE, c, u, sc, su)
    for k in range(LEG_N):
        for fmt, depth, x in ((LEG_CHIP, LEG_CHIP_DEPTHS[k], LEG_X + k * LEG_STEP),
                              (LEG_TEXT, LEG_TEXT_DEPTHS[k], LEG_X + k * LEG_STEP + LEG_TDX)):
            name = m.name_offset(fmt % k)
            _, _, _, _, create, _, _ = m.cells(ROW_SPRITE, ["num_Points"])
            t, sw = copy_place(m, *create["num_Points"], depth, name=name, xy=(x, LEG_Y))
            add_cell0(m, ROW_SPRITE, t, sw)


def check(m):
    """the layout this was made for: the seven columns of the rows at the game's x, nothing of ours"""
    if m.find_string(NEW_NUM) is not None or m.find_string(NEW_HEAD) is not None:
        raise Unknown("it has an MP column already")
    _, _, _, _, create, _, _ = m.cells(ROW_SPRITE, ["num_" + c for c in COLS])
    xs = [int(round(struct.unpack_from('<i', m.D, create["num_" + c][1]['tx'])[0] / 20)) for c in COLS]
    if xs != XS_GAME_ON:
        raise Unknown("its columns stand at %s, not %s" % (xs, XS_GAME_ON))
    m.cells(HEAD_SPRITE, ["title_" + c for c in COLS])


def mp_edit(m):
    check(m)
    # the header cell first (see the module's doc), then the column, then the header's titles
    header_cell(m, XS_ON[1] + MP_DX + HEAD_DX, XS_OFF[1] + MP_DX + HEAD_DX, 16)
    XS_ON[1] += MP_DX
    XS_OFF[1] += MP_DX
    try:
        columns(m, ROW_SPRITE, "num_", True)
        columns(m, HEAD_SPRITE, "title_", False)
        zone_cells(m)
        style_cells(m)
    finally:
        XS_ON[1] -= MP_DX
        XS_OFF[1] -= MP_DX


def make(data):
    """the layout's bytes (WESYS or raw) -> the layout with the MP column (WESYS)"""
    return rebuild(data, mp_edit)


def rebuild(data, edit):
    """a menu layout's bytes (WESYS or raw) -> the layout after edit(Movie) (WESYS); tools/
    mkteamcrest.py uses it too"""
    raw = zlib.decompress(data[16:]) if data[3:8] == b'WESYS' else data
    pk_off, pk_len = struct.unpack_from('<II', raw, 8)
    T = bytearray(raw[pk_off:pk_off + pk_len])
    if T[:4] != b'TXP2' or struct.unpack_from('>I', T, 12)[0] != len(T):
        raise Unknown("no TXP2 container")
    feat = struct.unpack_from('>I', T, 20)[0]
    ho, sec = 24, {}
    for bit, n in TXP2_ORDER:
        if feat & bit:
            sec[bit] = ho
            ho += n
    if 0x800 not in sec or 0x20000 not in sec:
        raise Unknown("the container has no movie or no swap list")
    cnt, ent = struct.unpack_from('>II', T, sec[0x800])
    if cnt != 1:
        raise Unknown("%d movies" % cnt)
    _, swf_len, swf_off = struct.unpack_from('>III', T, ent)
    hdr_tab = struct.unpack_from('>I', T, sec[0x20000])[0]
    zero, di_len, di_off = struct.unpack_from('>III', T, hdr_tab)
    if zero or not swf_off + swf_len <= di_off <= len(T):
        raise Unknown("the swap list is not after the movie")
    swaps = decode_swaps(T[di_off:di_off + di_len])
    if decode_swaps(encode_swaps(swaps)) != swaps:
        raise Unknown("a swap list this cannot write back")
    m = Movie(bytes(T[swf_off:swf_off + swf_len]), swaps)
    edit(m)
    S2, DI2 = m.finish()

    # the container: the movie grows in place, everything after it moves by delta (a multiple of
    # 16, so their alignment holds), and every big-endian word of the header and of those tables
    # that points at or past the movie's old end moves with them
    old_end = swf_off + swf_len
    S2p = bytearray(S2)
    while len(S2p) % 16 != swf_len % 16:
        S2p += b'\0'
    delta = len(S2p) - swf_len

    def shift(buf, base):
        for p in range(0, len(buf) - 3, 4):
            if base + p == 12:
                continue
            v = struct.unpack_from('>I', buf, p)[0]
            if old_end <= v <= len(T):
                struct.pack_into('>I', buf, p, v + delta)

    H = bytearray(T[:swf_off])
    shift(H, 0)
    tail = bytearray(T[old_end:di_off])
    shift(tail, old_end)
    struct.pack_into('>III', H, ent, struct.unpack_from('>I', H, ent)[0], len(S2), swf_off)
    T2 = H + S2p + tail + DI2
    while len(T2) % 4:
        T2 += b'\0'
    struct.pack_into('>III', T2, hdr_tab + delta, 0, len(DI2), di_off + delta)
    struct.pack_into('>I', T2, 12, len(T2))

    out = bytearray(raw[:pk_off])
    struct.pack_into('<I', out, 12, len(T2))
    out += T2
    while len(out) % 16:
        out += b'\0'
    z = zlib.compress(bytes(out), 9)
    return b'\x00\x01\x01WESYS' + struct.pack('<II', len(z), len(out)) + z


def has_mp(path):
    """a layout this wrote (its strings are scrambled, so it is read, not searched)"""
    try:
        make(open(path, "rb").read())
    except Unknown as e:
        return "MP column already" in str(e)
    except (OSError, zlib.error, struct.error, IndexError):
        return False
    return False


def has_zones(path):
    """a layout this wrote with the zone strip (0.3.0); one of 0.2.5's has the MP column only"""
    got = []
    try:
        rebuild(open(path, "rb").read(), lambda m: got.append(m.find_string(ZONE_CELL) is not None))
    except Exception:
        return False
    return bool(got and got[0])


def has_style(path):
    """a layout this wrote with the points band and the legend (lab 15/12/2026); one of 0.3.0's has the strip only"""
    got = []
    try:
        rebuild(open(path, "rb").read(), lambda m: got.append(m.find_string(PTS_BAND) is not None))
    except Exception:
        return False
    return bool(got and got[0])


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    get = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
    root, game, base, out = get("--root"), get("--game"), get("--base"), get("--out")
    if not (root and game) and not (base and out):
        raise SystemExit(__doc__)
    src = None
    try:
        if not base:
            import mkcatflags
            src = mkcatflags.Source(game, root)
            # never a layout of ours (another world's, or this one installed elsewhere) as the base
            base = src.find(PACKAGE, lambda p: not has_mp(p))
            if not base:
                raise SystemExit("no %s in the sider roots or the game's CPKs" % PACKAGE)
        try:
            data = make(open(base, "rb").read())
        except Unknown as e:
            print("left as it is: %s is not the standings layout this knows (%s)" % (base, e))
            return 0
        out = out or os.path.join(root, *PACKAGE.split("/"))
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        open(out, "wb").write(data)
    finally:
        if src:
            src.close()
    print("wrote %s: the MP column, from %s" % (out, base))
    return 0


if __name__ == "__main__":
    sys.exit(main())
