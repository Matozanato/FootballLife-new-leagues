#ifndef FL27_INTERCONTINENTAL_H
#define FL27_INTERCONTINENTAL_H

static const uint8_t ic_kind[5]={0x2e,0x33,0x33,0x34,0x35};
static const uint8_t ic_round[5]={0,1,1,2,3};

static int ic_debut(const uint32_t* clubs,uint32_t user)
{
  static const int debut[6]={0,0,1,2,2,4};
  if(!clubs || !(user>>14) || (user>>14)==0x3ffff) return -1;
  for(int i=0;i<6;i++) if((clubs[i]>>14)==(user>>14)) return debut[i];
  return -1;
}

static unsigned ic_day(int stage,int debut)
{
  return 62+7*(ic_round[stage]-ic_round[debut]);
}

#endif
