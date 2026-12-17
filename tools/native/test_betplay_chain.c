#include "fl26chain.c"
#include <assert.h>

int main(void)
{
  uint32_t a[20], b[16], c[30];
  for(int i=0;i<20;i++) a[i]=(i+1)<<14;
  for(int i=0;i<16;i++) b[i]=(i+21)<<14;
  for(int i=0;i<30;i++) c[i]=(i+37)<<14;
  uint32_t ab[]={a[12],a[15],b[6],b[2]},bc[]={b[14],b[15],c[0],c[1]};
  assert(bet_exchange(a,20,b,16,ab));
  assert(bet_exchange(b,16,c,30,bc));
  assert(a[12]==ab[2] && a[15]==ab[3] && b[6]==ab[0] && b[2]==ab[1]);
  assert(b[14]==bc[2] && b[15]==bc[3] && c[0]==bc[0] && c[1]==bc[1]);
  assert(!bet_exchange(b,16,c,30,bc));
  uint32_t invalid[]={a[0],a[0],b[0],b[1]};
  assert(!bet_exchange(a,20,b,16,invalid));
  puts("BetPlay: 20/16/30, four exchanges, duplicate and replay rejected");
  return 0;
}
