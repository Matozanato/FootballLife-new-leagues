"""Run the actual Cup mode round selector with a simulated season and deterministic results."""

import os
import subprocess
import tempfile
from pathlib import Path


def main():
    source = (Path(__file__).parent / "native/fl26swiss.c").read_text(encoding="utf8")

    def section(start, end):
        pos = source.index(start)
        return source[pos : source.index(end, pos)]

    code = r"""
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#define STC_MAXCL 256
#define KC_ROUNDS 8
#define KC_CHUNKS 8
#define logf(...) ((void)0)
static const uint8_t KC_KIND[KC_ROUNDS][KC_CHUNKS] = {
  { 0x20, 0x29, 0x2a, 0x2b, 0x2c, 0x2d, 0x2e, 0x2f }, { 0x21, 0x22, 0x23, 0x24 },
  { 0x25, 0x26, 0x27, 0x28 }, { 0x30 }, { 0x31 }, { 0x33 }, { 0x34 }, { 0x35 } };
typedef unsigned char* (*owner_fn)(void);
static unsigned char* owner(void) { return NULL; }
#define g_base ((uintptr_t)owner)
#define OWNER_RVA 0
static struct { unsigned reg, day[8], fill[8], sf2; int year_made[8]; } g_kc;
static unsigned size, user, count[8], day, total;
static int decided;
static uint32_t field[8][256];
static int today(void) {return day;}
static int lpre_year(void) {return 2027;}
static int g_kc_tree;
static int tree;
static unsigned g_kc_late;
static int cup_tree(int reg) {return tree;}
static int cup_draw_order(int reg,uint32_t* c,int n) {return 0;}
static int kc_cup_mode(void) {return 1;}
static int season_ord(int d) {return d>=182 ? d-182 : d+183;}
static unsigned kc_league(uint16_t id,uint32_t* out,unsigned cap) {
  assert(id==65535 && cap>=size);
  for(unsigned i=0;i<size;i++) out[i]=i+1;
  return size;
}
static void stc_shuffle(uint32_t* a,unsigned n) {
  for(unsigned i=0;i<n/2;i++) {uint32_t t=a[i];a[i]=a[n-i-1];a[n-i-1]=t;}
}
static unsigned kc_user(void* b,uint32_t* a,unsigned n) {return user;}
static int same_club(unsigned a,unsigned b) {return a==b;}
static int has_club(uint32_t* a,unsigned n,unsigned x) {
  for(unsigned i=0;i<n;i++) if(a[i]==x) return 1;
  return 0;
}
static unsigned kc_ties(int r) {return count[r]/2;}
static int kc_winners(int r,uint32_t* w,unsigned* n) {
  if(r>decided || !count[r]) return 0;
  for(unsigned i=0;i<count[r];i+=2) w[(*n)++]=field[r][i];
  return 1;
}
static unsigned kc_clubs(int r,uint32_t* a,unsigned n) {
  memcpy(a,field[r],count[r]*4);
  return count[r];
}
static void kc_make(int r,uint32_t* a,unsigned n,uint32_t* other,unsigned m) {
  assert(!count[r] && r==decided+1);
  int first=size<=64?2:size<=128?1:0;
  unsigned bracket=256u>>first;
  assert(n==(r==first ? (2*size-bracket) : bracket>>(r-first)));
  if(r==first) assert(has_club(a,n,user));
  for(unsigned i=0;i<n;i++) {
    assert(a[i] && a[i]<=size && !has_club(a,i,a[i]));
    if(r>first && (r>first+1 || has_club(field[first],count[first],a[i]))) {
      unsigned j=0;
      while(j<count[r-1] && field[r-1][j]!=a[i]) j+=2;
      assert(j<count[r-1]);
    }
  }
  if(tree && r>first && (size==64 || size==128 || size==256))
    for(unsigned i=0;i<n;i++) assert(a[i]==field[r-1][2*i]);
  count[r]=n; total+=n/2;
  memcpy(field[r],a,n*4);
  g_kc.year_made[r]=2027;
}
"""
    code += (
        section("static const uint16_t KC7_DAY", "static unsigned kc_league(")
        .split("static uint32_t kc_user")[0]
        .split("/*")[0]
    )
    code += section("static int kc_window(int r)\n{", "\n}") + "\n}\n"
    code += section("static void kcup_cup_rounds(int year)\n{", "\n}") + "\n}\n"
    code += r"""
int main(void) {
  for(tree=0;tree<2;tree++)
  for(size=49;size<=256;size++) {
    if(size>96 && size!=128 && size!=256) continue;
    g_kc.reg=size==128?31:272;
    g_kc_cup256=size>128;
    for(user=1;user<=size;user++) {
      memset(count,0,sizeof count);
      memset(g_kc.year_made,0,sizeof g_kc.year_made);
      total=0;decided=size<=64?1:size<=128?0:-1;
      for(day=0;day<=111;day++) {
        kcup_cup_rounds(2027);
        kcup_cup_rounds(2027);
        if(decided<7 && day==(decided==5?kc_sf2():kc_day(decided+1))) {
          assert(count[decided+1]);
          decided++;
        }
      }
      assert(total==size-1 && decided==7 && count[7]==2);
    }
    printf("%u users: %u rounds, %u ties, no eliminated club returns\n",size,size<=64?6:size<=128?7:8,total);
  }
}
"""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "rounds.c"
        exe = Path(tmp) / "rounds.exe"
        path.write_text(code, encoding="utf8")
        subprocess.run(
            [os.environ.get("ZIG", "zig"), "cc", str(path), "-o", str(exe)], check=True
        )
        subprocess.run([str(exe)], check=True)


if __name__ == "__main__":
    main()
