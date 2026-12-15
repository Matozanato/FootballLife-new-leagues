#include <assert.h>
#include "competition.c"
#include "verde.h"
int main(void){
  brreg_states_t st={0};
  uint16_t states[12];
  uint32_t north[]={90000,90001,90002,90003},west[]={90060,90061,90062};
  uint32_t a[4][BRREG_GROUP_SIZE],b[4][BRREG_GROUP_SIZE],excluded[]={90000};
  for(unsigned i=0;i<12;i++){
    states[i]=st.regs[i]=301+i;
    st.counts[i]=4;
    for(unsigned j=0;j<4;j++) st.ids[i][j]=90000+i*10+j;
  }
  for(unsigned year=2040;year<2140;year++){
    st.year=year;
    assert(verde_draw(&st,states,north,4,west,3,excluded,1,a));
    assert(verde_draw(&st,states,north,4,west,3,excluded,1,b));
    assert(!memcmp(a,b,sizeof a));
    for(unsigned g=0;g<4;g++){
      for(unsigned j=0;j<6;j++){
        unsigned id=a[g][j];
        assert(id!=90000 && (id-90000)/60==g/2);
      }
      for(unsigned i=0;i<5;i++){
        unsigned first=90000+60*(g/2)+10*i+(g<2 && i==0);
        assert(brcup_has(a[g],6,first)+brcup_has(a[g],6,first+1)==1);
      }
    }
  }
  assert(!verde_draw(&st,states,north,3,west,3,excluded,1,b));
  assert(!memcmp(a,b,sizeof a));
  west[2]=90003;
  assert(!verde_draw(&st,states,north,4,west,3,excluded,1,b));
  st.counts[2]=49;
  assert(!verde_draw(&st,states,north,4,west,3,excluded,1,b));
  puts("100 repeatable regional draws and rejection cases passed");
}
