#include <assert.h>
#include <stdio.h>
#define JANELA_FIM(day) ((day)==10)
#include "group_fixture.h"
int main(void){
  fixture league={1,2,11};
  fixture existing[]={{3,4,11},{5,6,12}};
  uint64_t seen=0;
  draw_key cup[]={{1,0}};
  assert(draws_changed(&seen,cup,1,1));
  placement p=place_group_fixture(existing,2,NULL,league,7,15,4,3);
  assert(p.day==11 && p.gap==3 && !p.unresolved);
  existing[1].away=1;
  cup[0].done_key++;
  assert(draws_changed(&seen,cup,1,1));
  p=place_group_fixture(existing,2,NULL,league,7,15,4,3);
  assert(p.day==9 && p.gap==3);
  assert(!draws_changed(&seen,cup,1,1));
  uint8_t reserved[365]={0};
  reserved[9]=1;
  p=place_group_fixture(existing,2,reserved,league,7,15,4,3);
  assert(p.day==15 && p.gap==3);
  p=place_group_fixture(existing,2,reserved,league,7,14,4,3);
  assert(p.day==14 && p.gap==2); /* closer to 11 than day 7 */
  p=place_group_fixture(existing,2,reserved,league,7,13,4,3);
  assert(p.day==7 && p.gap==2);
  reserved[11]=1;
  p=place_group_fixture(existing,2,reserved,league,10,12,4,3);
  assert(p.day==11 && p.unresolved);
  unsigned cases=0;
  for(int nominal=0;nominal<365;nominal++)for(int d=0;d<365;d++){
    league.day=nominal; existing[1].day=d;
    p=place_group_fixture(existing,2,NULL,league,0,364,4,3);
    assert(!p.unresolved && p.day>=0 && p.day<=364 && p.day!=10 && p.day!=d);
    assert(p.day<=nominal+4 && p.day>=nominal-4);
    assert(p.day-d>=p.gap || d-p.day>=p.gap);
    cases++;
  }
  printf("%u placements passed\n",cases);
}
