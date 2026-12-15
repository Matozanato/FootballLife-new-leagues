#pragma once
#include <stddef.h>
#include <stdint.h>
#include "calendar.h"

typedef struct { uint32_t home,away; int day; } fixture;
typedef struct { int day, gap, unresolved; } placement;

/* Group-stage scheduling, with the native booking adapter replaced by caller data.
   Input must exclude the fixture being scheduled. A pre-reserved day can represent
   a protected national round or a cup commitment. */
static placement place_group_fixture(const fixture *scheduled,size_t count,
    const uint8_t *reserved,fixture game,int today,int latest,int radius,int gap)
{
  placement invalid={-1,0,1};
  if((count && !scheduled) || !game.home || !game.away || game.home==game.away ||
     today<0 || latest>364 || today>latest || game.day<0 || game.day>364 ||
     radius<0 || radius>364 || gap<1 || gap>365) return invalid;
  uint8_t busy[365]={0};
  if(reserved) for(int d=0;d<365;d++) busy[d]=reserved[d];
  for(size_t i=0;i<count;i++){
    fixture f=scheduled[i];
    if(f.day<0 || f.day>364) return invalid;
    if(f.home==game.home || f.home==game.away || f.away==game.home || f.away==game.away)
      busy[f.day]=1;
  }
  for(int g=gap;g>=1;g--){
    int d=brreg_nearby_day(busy,game.day,today,latest,radius,g);
    if(d>=0) return (placement){d,g,0};
  }
  return (placement){game.day,0,1};
}
