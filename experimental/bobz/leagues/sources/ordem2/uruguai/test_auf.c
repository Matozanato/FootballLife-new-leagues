/* A súmula de grupo alimenta a DLL. Apenas o registro do calendário do jogo é
   substituído pela bancada. O módulo decide as chaves, os mandos e o acesso. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef NDEBUG
#error assertions required
#endif
static unsigned char* reg_test(uint16_t);
static unsigned char* round_test(uint16_t,uint32_t);
static unsigned char* match_test(uint16_t);
static unsigned char* matches_test(uint32_t*);
static int schedule_test(uint16_t,uint8_t,uint32_t*,unsigned,int,int);
static int year_test, day_test, dates[76];
static unsigned char* block_test;
#include "fl26swiss.c"

static unsigned char games[76][MATCH_STRIDE], rounds[4][0x210], league_rec[0x314], cup_rec[0x314];
static unsigned count, stages, mode;
static const unsigned ranking[12]={77804,77811,77809,77810,77802,77806,77803,77805,77800,77808,77807,77801};
static const unsigned expected_pairs[8]={77804,77805,77810,77802,77811,77803,77809,77806};
static unsigned char* reg_test(uint16_t r){return r==5120?league_rec:r==6144?cup_rec:NULL;}
static unsigned char* round_test(uint16_t r,uint32_t kind){return r==6144 && kind>=0x32 && kind<=0x35 ? rounds[kind-0x32]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=count;return games[1];}
static unsigned char* match_test(uint16_t id){return id && id<=count?games[id]:NULL;}
static unsigned read_number(void){unsigned n;assert(scanf("%u",&n)==1);return n;}
static unsigned new_game(unsigned rid,unsigned d,unsigned a,unsigned b,unsigned ga,unsigned gb)
{
    assert(count<75);
    unsigned id=++count;
    unsigned char* m=games[id];
    *(uint32_t*)m=id;*(uint16_t*)(m+4)=rid;*(uint16_t*)(m+8)=year_test;
    *(uint32_t*)(m+0x14)=a;*(uint32_t*)(m+0x18)=b;
    m[0x1c]=ga;m[0x1f]=gb;dates[id]=d;
    return id;
}
static int schedule_test(uint16_t rid,uint8_t kind,uint32_t* field,unsigned n,int first,int second)
{
    assert(rid==6144 && stages<4 && kind==(unsigned)(0x32+stages));
    unsigned phase=stages++;
    static const unsigned pairs[]={4,2,1,1};
    assert(n==pairs[phase] && first==day_test);
    unsigned char* rd=rounds[phase];rd[0x204]=(uint8_t)n;
    for(unsigned i=0;i<n;i++){
        uint32_t a=field[2*i],b=field[2*i+1];
        if(!phase)assert((a>>14)==expected_pairs[2*i] && (b>>14)==expected_pairs[2*i+1]);
        uint32_t* slot=ko_slot(rd,i);slot[0]=a;slot[1]=b;slot[2]=UINT32_MAX;slot[3]=i<<22;
        uint16_t* legs=(uint16_t*)(slot+2);
        legs[0]=(uint16_t)new_game(rid,first,a,b,0,0);
        if(phase==3){
            assert(second>first && (b>>14)==77804 && (a>>14)==77811);
            legs[1]=(uint16_t)new_game(rid,second,b,a,1,1);
            games[legs[1]][0x1e]=mode==1?5:4;games[legs[1]][0x21]=mode==1?4:5;
        } else {
            assert(!second);
            int right=(phase==2 && mode);
            games[legs[0]][0x1e]=right?3:4; games[legs[0]][0x21]=right?4:3;
        }
    }
    return 1;
}
int main(int argc,char** argv)
{
    assert(argc==2);mode=(unsigned)atoi(argv[1]);year_test=2026+(int)mode;
    uint32_t grid[202],bracket[49],order[12],winner;
    for(unsigned i=0;i<202;i++)grid[i]=read_number();
    for(unsigned i=0;i<49;i++)bracket[i]=read_number();
    assert(fl26_swiss_brgrid(grid,202)==66 && fl26_swiss_brregional(bracket,49)==4);
    *(uint16_t*)league_rec=5120;*(uint32_t*)(league_rec+0x308)=12u<<16;
    *(uint16_t*)cup_rec=6144;
    for(unsigned i=0;i<12;i++)rec_clubs(league_rec)[11-i]=bracket[9+i]<<14;
    for(unsigned i=0;i<66;i++){
        unsigned d=read_number(),a=read_number(),b=read_number(),ga=read_number(),gb=read_number();
        unsigned id=new_game(5120,d,a<<14,b<<14,ga,gb);games[id][7]|=0x40;
    }
    br_row_t groups[BRREG_GROUPS][BRREG_GROUP_SIZE],all[BRREG_GROUP_SIZE];
    assert(brreg_tables(&brreg[0],year_test,groups,all)==12);
    for(unsigned j=0;j<12;j++)assert(all[j].played==11 && all[j].club>>14==ranking[j]);
    block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);
    *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;g_base=1;g_tramp_setcl=(unsigned char*)1;
    uint32_t expected=mode==2?77811:77804;
    for(unsigned phase=0;phase<(mode?4u:3u);phase++){
        day_test=brreg[0].phases[phase].first;
        if(!phase){games[66][7]&=~0x40;brreg_tick();assert(!stages);games[66][7]|=0x40;}
        unsigned old=count;brreg_tick();assert(stages==phase+1 && count>old);
        assert(!auf_d_promoted(year_test,&winner));
        for(unsigned i=old+1;i<=count;i++)games[i][7]|=0x40;
        day_test=dates[count];
    }
    brreg_tick();
    assert(stages==(mode?4u:3u) && count==(mode?75u:73u) && brreg[0].done);
    assert(auf_d_promoted(year_test,&winner) && (winner>>14)==expected);
    assert(fl26_swiss_brstate_order(5120,year_test,order,12)==12 && order[0]==expected);
    assert((fl26_swiss_cup_winner(5120)>>14)==expected && (fl26_swiss_cup_winner(6144)>>14)==expected);
    brreg[0].done=0;g_ncupwin=0;
    assert(auf_d_promoted(year_test,&winner) && (winner>>14)==expected);
    games[count][7]&=~0x40;assert(!auf_d_promoted(year_test,&winner));
    free(block_test);
    printf("AUF D %d, %u jogos, %u fases eliminatorias, acesso %u\n",year_test,count,stages,expected);
    return 0;
}
