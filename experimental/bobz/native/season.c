/* Standalone synthetic season. Run with assertions enabled. */
#include <assert.h>
#include "competition.c"
#define LEN(a) (sizeof(a)/sizeof((a)[0]))

static void divisions(void) {
  uint32_t move[]={2,2,1,1,2, 91001,91002, 91003,91004, 91002,91003}, result[6];
  assert(fl26_join_brstate_move(move,LEN(move),result,6)==6);
  assert(result[3]==91003 && result[5]==91002);
  uint32_t words[512]={0,2,91002,91004}, selected[96];
  unsigned n=4;
  for(unsigned s=0;s<27;s++){
    words[n++]=2+(s<10);
    words[n++]=4;
    for(unsigned t=0;t<4;t++)words[n++]=92000+4*s+t;
  }
  for(unsigned k=0;k<32;k++)words[n++]=k<2?92000+k:93000+k;
  words[n++]=0;
  assert(fl26_join_brd_qualify(words,n,selected,96)==96);
  assert(selected[0]==91002 && selected[95]==93031);
  words[4]=1;
  assert(!fl26_join_brd_qualify(words,n,selected,96));
}

static void cup(void) {
  uint32_t in[512],seed[129]={2042},cfg[38]={790,2042},day=10;
  unsigned n=0;
  for(unsigned i=0;i<20;i++)in[n++]=94000+i;
  for(unsigned i=0;i<6;i++){
    in[n++]=2; in[n++]=94000; in[n++]=94100+i;
  }
  for(unsigned s=0;s<27;s++){
    unsigned q=3+(s<21);
    in[n++]=q; in[n++]=q;
    for(unsigned j=0;j<q;j++)in[n++]=94200+s*4+j;
  }
  in[n++]=108;
  for(unsigned j=0;j<108;j++)in[n++]=94200+j;
  assert(fl26_swiss_brcup_qualify(in,n,seed+1,128)==128);
  assert(seed[103]==94100 && seed[109]==94000);
  unsigned slots[]={1,1,1,1,4,4,2,2,1};
  for(unsigned p=0;p<9;p++)for(unsigned j=0;j<slots[p];j++,day+=12)cfg[2+4*p+j]=day;
  assert(fl26_swiss_brcup(cfg,38)==9);
  assert(fl26_swiss_brcup_seed(seed,129)==128);
  assert(!fl26_swiss_brcup_takeover(cfg,2));
  for(unsigned p=1;p<9;p++){
    unsigned size=brcup_field[p];
    uint32_t route[86]={2042,p+1};
    assert(size==brcup_field[p-1]/2+brcup_entries[p]);
    for(unsigned i=0;i<size;i++)route[i+2]=size-i;
    assert(fl26_swiss_brcup_route(route,size+2)==size);
  }
  assert(fl26_swiss_brcup_takeover(cfg,2)==128);
  uint32_t finalists[]={94000u<<14,94001u<<14};
  assert(brcup_pair_order(8,finalists,2) && finalists[0]==(94001u<<14));
}

static void regional(void){
  brreg_states_t standings={0};
  for(unsigned i=0;i<15;i++){
    standings.regs[i]=701+i; standings.counts[i]=4;
    for(unsigned j=0;j<4;j++)standings.ids[i][j]=95000+4*i+j;
  }
  uint32_t blocked[]={95000,95001}, groups[4][32];
  assert(brreg_build_renewed_field(716,&standings,blocked,2,0,groups));
  assert(groups[0][0]==95002 && groups[3][4]==95007);
  assert(brreg_build_renewed_field(717,&standings,blocked,2,0,groups));
  assert(groups[0][0]==95036 && groups[1][5]==95057);
}

static void fixtures(void){
  uint32_t plan[]={803,2|BRGRID_RETURN,2,2,1,96001,96002,2,96002,96001};
  assert(fl26_swiss_brgrid(plan,LEN(plan))==2);
  uint32_t handles[]={96002u<<14,96001u<<14,96003u<<14,96004u<<14}, pairs[4];
  unsigned slots[2];
  assert(brgrid_slots(brgrid,handles,slots) && slots[0]==1 && slots[1]==0);
  plan[1]=2;
  assert(!fl26_swiss_brgrid(plan,LEN(plan)));
  br_row_t rows[]={{handles[0],6,1},{handles[1],6,2}};
  br_sort(rows,2);
  assert(rows[0].club==handles[1]);
  uint8_t districts[]={0,1,0,1};
  assert(pe_sortear_pares(handles,4,handles,districts,4,2,2042,pairs));
  districts[3]=0;
  assert(!pe_sortear_pares(handles,4,handles,districts,4,2,2042,pairs));
}

int main(void){
  divisions();cup();regional();fixtures();
  puts("Native qualification, cup, regional, grid, standings and draw passed.");
}
