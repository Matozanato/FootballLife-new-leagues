"""Measure FL27 draw slices and standings rows without loading the game."""

import argparse
import hashlib
import os
import re
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path


def section(source, start, end):
    pos = source.index(start)
    return source[pos:source.index(end, pos)]


def inspect_layouts(game):
    import cpkread
    import mkmpcol

    def movies(data):
        if data[3:8] == b"WESYS":
            data = zlib.decompress(data[16:])
        start, size = struct.unpack_from("<II", data, 8)
        package = data[start:start + size]
        if package[:4] != b"TXP2":
            raise mkmpcol.Unknown("expected TXP2")
        features = struct.unpack_from(">I", package, 20)[0]
        offset, sections = 24, {}
        for bit, length in mkmpcol.TXP2_ORDER:
            if features & bit:
                sections[bit] = offset
                offset += length
        count, entries = struct.unpack_from(">II", package, sections[0x800])
        table = struct.unpack_from(">I", package, sections[0x20000])[0]
        for i in range(count):
            name, size, start = struct.unpack_from(">III", package, entries + 12 * i)
            _, length, pos = struct.unpack_from(">III", package, table + 12 * i)
            swaps = mkmpcol.decode_swaps(package[pos:pos + length])
            label = package[name:package.index(b"\0", name)].decode()
            yield label, mkmpcol.Movie(package[start:start + size], swaps)

    def inspect(movie):
        raw = movie.D[movie.str_off:]
        strings = bytes((v - 128 - i) & 255 for i, v in enumerate(raw)).split(b"\0")
        labels = sorted(x.decode() for x in strings if re.fullmatch(rb"num(?:Groups|Teams)_[0-9_]+", x))
        if labels:
            print("  labels:", ", ".join(labels))
        root = struct.unpack_from("<I", movie.D, 36)[0]
        for pos, kind, _ in movie.tags_of(root):
            if kind != 0x79:
                continue
            sid = struct.unpack_from("<H", movie.D, pos + 6)[0]
            sub = pos + 4 + struct.unpack_from("<I", movie.D, pos + 8)[0]
            cells = {}
            for tag, typ, _ in movie.tags_of(sub):
                if typ != 0x7F:
                    continue
                name = movie.place_info(tag).get("name", "")
                match = re.fullmatch(r"(choice|p_team|c_team)_(\d+)", name)
                if match:
                    cells.setdefault(match[1], set()).add(int(match[2]))
            for cell, ids in cells.items():
                print(f"  sprite {sid}, {cell}: {sorted(ids)}")

    cpk = game / "Data/dt11_x64.cpk"
    files = [x for x in cpkread.names(cpk) if Path(x).stem in {
        "groupLeagueTable", "rankingTeam", "rankingTeamAll", "rankingGroupLeaguePes",
        "rankingGroupLeagueAcl", "rankingPlayerGoals", "tournament",
    } and x.startswith("common/menu/") and x.endswith(".bin")]
    if not files:
        raise ValueError(f"No matching menu assets in {cpk}")
    with tempfile.TemporaryDirectory() as tmp:
        cpkread.extract(cpk, tmp, files)
        for name in files:
            raw = (Path(tmp) / name).read_bytes()
            print(name, hashlib.sha256(raw).hexdigest()[:12])
            try:
                for label, movie in movies(raw):
                    print(" ", label)
                    inspect(movie)
            except mkmpcol.Unknown as error:
                print("  not decoded:", error)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", type=Path, help="Also inspect the base dt11_x64.cpk layouts")
    args = parser.parse_args()
    if args.game:
        inspect_layouts(args.game)

    native = Path(__file__).parent / "native"
    cup = (native / "fl26cupmode.c").read_text(encoding="utf8")
    swiss = (native / "fl26swiss.c").read_text(encoding="utf8")
    code = r"""
#undef NDEBUG
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#define logf_(...)
#define logf(...)
static int cup_mode(void) { return 1; }
static int acle_boxes(unsigned char* s) { return 0; }
static int g_nnat[1],g_nheld[1],g_acle_count,g_acle_groups,g_acle_per;
static struct { unsigned groups; } g_cups[1];
"""
    code += section(cup, "#define ACLE_MAX", "static uint32_t g_acle_preview")
    code += section(cup, "static int acle_shape(", "static int acle_config(")
    code += section(cup, "#define BOX_ROWS", "static void* child_of(")
    code += section(cup, "static int elite_view(", "static unsigned char* acle_draw_record(")
    code += r"""
static int boxes,total,last;
static void inspect_draw(void* s) {
  span_t* vec=(span_t*)((unsigned char*)s+0x90);
  boxes=total=0;
  for(view_t* v=vec->b;v!=(view_t*)vec->e;v++) {
    boxes++;
    last=(int)(v->e-v->b);
    assert(last>0 && last<=4);
    for(uint32_t* row=v->b;row<v->e;row++) { total++; assert(*row==total); }
  }
}
#define g_base ((uintptr_t)inspect_draw-DRAW_FN)
#define draw_groups(s,e) inspect_draw(s)
#define title_boxes(...)
"""
    code += section(cup, "static void league_redraw(", "static unsigned league_focus_group(")
    code += r"""
#undef g_base
static void* mock_root(void* s) { return s; }
static void* child(void* s,uint64_t k) { return k<10?s:NULL; }
static int submitted,offset;
static unsigned char data[2][96*40];
static uint64_t inspect_table(void* ptr) {
  unsigned char* s=ptr;
  unsigned g=*(unsigned*)(s+0x90);
  span_t* v=*(span_t**)(s+0xa0)+g;
  submitted=((unsigned char*)v->e-(unsigned char*)v->b)/40;
  offset=*(unsigned char*)v->b;
  return 1;
}
#define g_base 0
#define UIROOT_RVA ((uintptr_t)mock_root)
#define UICHILD_RVA ((uintptr_t)child)
#define g_tramp_stand inspect_table
typedef void* (*uiroot_fn)(void*);
typedef void* (*uichild_fn)(void*,uint64_t);
typedef uint64_t (*stand_fn)(void*);
static int g_paging,g_stand_said;
"""
    code += section(swiss, "uint64_t stand_handler(", "/* ---- the current phase")
    code += r"""
int main(void) {
  int sizes[]={4,5,16,32,36,48,64,96};
  uint32_t ids[48];
  for(int i=0;i<48;i++) ids[i]=i+1;
  for(int z=0;z<8;z++) {
    int n=sizes[z];
    _Alignas(8) unsigned char s[0x120]={0};
    if(n<=48) {
      uint16_t id=1027;
      page_t page={&id,&id+1,&id+1};
      view_t view={.id=id,.b=ids,.e=ids+n,.cap=ids+n};
      *(span_t*)(s+0x90)=(span_t){&view,&view+1,&view+1};
      *(span_t*)(s+0xa8)=(span_t){&page,&page+1,&page+1};
      *(int*)(s+0xc4)=2;
      league_redraw(s);
      assert(total==n && ((span_t*)(s+0x90))->b==&view && ((span_t*)(s+0xa8))->b==&page);
      g_cups[0].groups=1; g_nnat[0]=n;
      printf("n=%d boxes=%d last=%d screen_shape=%d",n,boxes,last,acle_shape(0));
    } else printf("n=%d standings only",n);
    for(int groups=1;groups<=2;groups++) {
      span_t v[2];
      memset(s,0,sizeof s);
      for(int k=0;k<groups;k++) {
        v[k]=(span_t){data[k],data[k]+n*40,data[k]+n*40};
        for(int r=0;r<n;r++) data[k][r*40]=k*n+r;
      }
      *(span_t*)(s+0xa0)=(span_t){v,v+groups,v+groups};
      *(unsigned*)(s+0x94)=groups;
      printf(" table%d=",groups);
      int count=0;
      for(unsigned p=0;p<*(unsigned*)(s+0x94);p++) {
        assert(p<24);
        *(unsigned*)(s+0x90)=p;
        stand_handler(s);
        assert(*(span_t**)(s+0xa0)==v && *(span_t**)(s+0xa8)==v+groups);
        assert(offset==count && *(unsigned*)(s+0x90)==p);
        assert(submitted>0 && submitted<=8 && offset+submitted<=groups*n);
        count+=submitted;
        printf("%s%d",p?"+":"",submitted);
        for(int k=0;k<groups;k++) assert(v[k].e==data[k]+n*40);
      }
      assert(count>0);
      assert(count==groups*n);
      for(int p=*(unsigned*)(s+0x94)-1;p>=0;p--) {
        *(unsigned*)(s+0x90)=p;
        stand_handler(s);
        count-=submitted;
        assert(offset==count && *(unsigned*)(s+0x90)==p);
      }
      assert(!count);
    }
    puts("");
  }
}
"""
    sys.stdout.flush()
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "views.c"
        exe = Path(tmp) / "views.exe"
        src.write_text(code, encoding="utf8")
        compiler = [os.getenv("ZIG", "zig"), "cc", "-O2", "-fno-strict-aliasing"]
        subprocess.run([*compiler, str(src), "-o", str(exe)], check=True)
        subprocess.run([str(exe)], check=True)


if __name__ == "__main__":
    main()