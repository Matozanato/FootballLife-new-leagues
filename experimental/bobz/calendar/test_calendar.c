#include <assert.h>
#include <stdio.h>
#define JANELA_FIM(d) ((d)==10)
#include "calendar.h"
int main(void) {
  uint8_t busy[365]={0};
  draw_key draws[]={{1,0},{2,0}};
  uint64_t seen=0;
  assert(draws_changed(&seen,draws,2,2));
  assert(!draws_changed(&seen,draws,2,2));
  draws[1].done_key=1;
  assert(!draws_changed(&seen,draws,3,2));
  assert(draws_changed(&seen,draws,2,2));
  assert(brreg_nearby_day(busy,10,0,364,4,3)==9);
  busy[9]=1;
  assert(brreg_nearby_day(busy,10,0,364,4,3)==12);
  assert(brreg_nearby_day(busy,10,7,11,4,3)==-1);
  assert(brreg_nearby_day(busy,10,7,11,4,2)==11);
  assert(brreg_nearby_day(busy,0,-1,364,4,3)==0);
  assert(brreg_nearby_day(busy,364,0,365,4,3)==364);
  puts("calendar OK");
}
