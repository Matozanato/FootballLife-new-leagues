#define FL26_BETPLAY_TEST
#include "fl26swiss.c"
#include <assert.h>

static unsigned char rounds[64][0x210], matches[128][64];
static int count;

static unsigned char* test_round(uint16_t reg, unsigned kind)
{
  assert(kind<64);
  return rounds[reg>=534 && reg<=538 ? reg-534 : kind];
}
static unsigned char* test_match(uint16_t id,uint16_t reg)
{
  return id<count ? matches[id] : NULL;
}

static void load(const char* path)
{
  FILE* f=fopen(path,"r");
  assert(f);
  char line[65536],name[80];
  while(fgets(line,sizeof line,f)) {
    int off=0;
    if (sscanf(line,"sline fl26_swiss_%79s %n",name,&off)!=1 || !off) continue;
    uint32_t v[512]; int n=0;
    for(char* p=line+off;n<512;) {
      char* e;
      unsigned long x=strtoul(p,&e,10);
      if(e==p) break;
      v[n++]=x; p=e;
    }
    if (!n) continue;
    if (!strcmp(name,"tcup") && (v[0]==126 || (v[0]>=530 && v[0]<=539))) fl26_swiss_tcup(v,n);
    if (!strcmp(name,"tgroup") && v[0]>=72 && v[0]<=81) fl26_swiss_tgroup(v,n);
    if (!strcmp(name,"gdraw") && v[0]==6) assert(fl26_swiss_gdraw(v,n)==20);
  }
  fclose(f);
  assert(g_ntc==11 && g_ntg==82 && co_seed);
}

static void season(int reg,int year,int expected)
{
  memset(rounds,0,sizeof rounds);
  memset(matches,0,sizeof matches);
  count=0;
  int n=co_plan(reg,&co_cup);
  assert(n==(reg==126?36:8));
  co_reading=1;
  for(int i=0;i<n;i++) co_field[i]=((i+1)<<14)|i;
  co_frozen=reg==126 && year%2;
  if (co_frozen) for (int i=0;i<20;i++) {
    int pos=(i*7)%20;
    co_draw[i]=co_field[pos<12?8+pos:16+pos];
    assert(gd_member(&co_cup,6,i,year)==co_draw[i]);
  }
  int games[37]={0};
  for(int r=0;r<co_cup.nr;r++) {
    uint32_t used[36]; int nu=0;
    unsigned char* rnd=rounds[co_cup.kind[r][0]];
    for(int k=0;k<co_cup.nt;k++) {
      tc_tie_t* t=&co_cup.t[k];
      if(t->round!=r) continue;
      uint32_t* sl=ko_slot(rnd,t->slot);
      for(int z=0;z<2;z++) {
        uint32_t x=tc_source(&co_cup,z?t->b:t->a,year,used,nu);
        assert(x && (x>>14)<=n && !has_club(used,nu,x));
        used[nu++]=x;
        sl[co_cup.legs[r]==2?1-z:z]=x;
        games[x>>14]++;
      }
      sl[2]=0xffffffff; sl[3]=t->slot<<22;
      for(int leg=0;leg<co_cup.legs[r];leg++) {
        assert(count<128);
        ((uint16_t*)(sl+2))[leg]=count;
        unsigned char* m=matches[count++];
        *(uint16_t*)(m+4)=reg; *(uint16_t*)(m+8)=year;
        m[7]=0x40; m[0x1c]=(k+year)%3; m[0x1f]=(k+leg)%2;
      }
      (*(uint32_t*)(rnd+0x204))++;
    }
    if (r==(reg==126?4:5)) {
      for(int i=1;i<=n;i++) assert(games[i]==(reg==126?(i<=8 || (i>20 && i<=28)?0:4):6));
      matches[count-1][7]=0;
      assert(!tg_place(reg==126?81:reg==531?73:reg==533?75:77,1,year));
      matches[count-1][7]=0x40;
    }
  }
  uint32_t w,l;
  assert(count==expected && tc_result(&co_cup,co_cup.nt-1,year,&w,&l) && w && l && !same_club(w,l));
  assert(!tc_result(&co_cup,co_cup.nt-1,year+1,&w,&l));
}
static void final_result(int reg,int year,int winner,int loser)
{
  unsigned char* rnd=test_round(reg,0x35);
  *(uint32_t*)(rnd+0x204)=1;
  uint32_t* slot=ko_slot(rnd,0);
  slot[0]=loser<<14; slot[1]=winner<<14; slot[3]=0;
  for(int i=0;i<2;i++) {
    ((uint16_t*)(slot+2))[i]=count;
    unsigned char* m=matches[count++];
    *(uint16_t*)(m+4)=reg; *(uint16_t*)(m+8)=year;
    m[7]=0x40; m[i?0x1c:0x1f]=1;
  }
}

static void annual_final(void)
{
  count=0;
  co_reading=0;
  memset(matches,0,sizeof matches);
  memset(rounds,0,sizeof rounds);
  uint32_t winner,loser;
  final_result(534,2027,1,2);
  final_result(536,2027,1,3);
  assert(fl26_swiss_tcup_result_y(537,0,2027,&winner,&loser));
  assert(winner==(1<<14) && !loser);
  assert(!fl26_swiss_tcup_result_y(537,0,2028,&winner,&loser));
  final_result(536,2027,4,3);
  assert(!fl26_swiss_tcup_result_y(537,0,2027,&winner,&loser));
  final_result(537,2027,4,1);
  matches[count-1][7]=0;
  assert(!fl26_swiss_tcup_result_y(537,0,2027,&winner,&loser));
  matches[count-1][7]=0x40;
  assert(fl26_swiss_tcup_result_y(537,0,2027,&winner,&loser));
  assert(winner==(4<<14) && loser==(1<<14));
}

int main(int argc,char** argv)
{
  assert(argc==2);
  load(argv[1]);
  annual_final();
  co_year_t current={.year=2028,.games=38},history[2]={0};
  for(int i=0;i<20;i++) {
    current.team[i]=(i+1)<<14; current.pts[i]=60-i;
  }
  uint32_t down[2];
  co_average(&current,history,down);
  assert(down[0]==current.team[18] && down[1]==current.team[19]);
  history[0]=current; history[0].year--;
  history[0].pts[0]=0; history[0].pts[19]=90;
  history[1]=history[0]; history[1].year-=2;
  history[1].pts[1]=0;
  co_average(&current,history,down);
  assert(down[0]==current.team[18] && down[1]==current.team[0]);
  for(int y=2026;y<2036;y++) {
    season(126,y,86);
    season(530,y,14);
    season(531,y,26);
    season(533,y,26);
    season(535,y,26);
  }
  puts("BetPlay: 10 seasons, Copa 86 matches + 26 per half, incomplete groups and stale results rejected");
  return 0;
}
