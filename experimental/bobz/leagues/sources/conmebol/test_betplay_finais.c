/* Only game records, fixture writes and stage registration are provided by the harness. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
static unsigned char* test_rec(uint16_t);
static unsigned char* test_round(uint16_t,uint32_t);
static unsigned char* test_match(uint16_t);
static unsigned char* test_matches(uint32_t*);
static int record_draw(uint16_t,uint8_t,uint32_t*,unsigned,int,int,int);
static unsigned char* cal;
static unsigned char* test_teams(uint32_t*);
static void test_list(uint16_t,const uint32_t*,unsigned);
static char test_start(uint16_t);
static void test_register(uint16_t);
static int day,test_day[501];
#define STATE_OFF
#include "fl26swiss.c"

static unsigned char records[5][0x314],sheets[500][MATCH_STRIDE],rounds[4][0x210],roster[20][TEAM_STRIDE];
static const unsigned rid[5]={COL_I,COL_II,COL_QF,COL_GROUPS,COL_FINAL};
static unsigned used,scheduled,registered,started,copied,year;
static uint32_t clubs[20],regular[2][190][4],ranking[2][8],ko[14][6],groups[24][4];
static unsigned char* test_rec(uint16_t r){for(int i=0;i<5;i++)if(r==rid[i])return records[i];return NULL;}
static unsigned char* test_round(uint16_t r,uint32_t k){
    if(r==COL_QF && k>=0x33 && k<=0x35)return rounds[k-0x33];
    return r==COL_FINAL && k==0x35?rounds[3]:NULL;
}
static unsigned char* test_match(uint16_t n){return n>0 && n<=used?sheets[n-1]:NULL;}
static unsigned char* test_matches(uint32_t* n){*n=used;return sheets[0];}
static unsigned char* test_teams(uint32_t* n){*n=20;return roster[0];}
static void test_list(uint16_t r,const uint32_t* v,unsigned n){
    if(r!=COL_GROUPS)return;
    assert(n==8 && !copied++);unsigned char* rec=test_rec(r);*(uint32_t*)(rec+0x308)=n<<16;
    for(unsigned i=0;i<n;i++)rec_clubs(rec)[n-i-1]=v[i];
}
static char test_start(uint16_t r){assert(r==COL_GROUPS && copied==1 && !started++);return 1;}
static void test_register(uint16_t r){assert(r==COL_GROUPS && started==1 && !registered++ && !brreg_defer_grid(r));}
static unsigned num(void){unsigned n;assert(scanf("%u",&n)==1);return n;}
static void read_vec(unsigned* v,unsigned n){for(unsigned i=0;i<n;i++)v[i]=num();}
static unsigned promoted(unsigned id){return year==2028 && id==2193?73680:id;}
static unsigned add(unsigned r,unsigned h,unsigned a,unsigned x,unsigned y,int played){
    assert(used<500);unsigned char* m=sheets[used++];*(uint16_t*)m=used;*(uint16_t*)(m+4)=r;*(uint16_t*)(m+8)=year;
    *(uint32_t*)(m+0x14)=h<<14;*(uint32_t*)(m+0x18)=a<<14;m[0x1c]=x;m[0x1f]=y;m[7]=played?0x40:0;
    return used;
}
static int record_draw(uint16_t r,uint8_t kind,uint32_t* field,unsigned n,int yr,int first,int second){
    unsigned char* rd=test_round(r,kind);
    assert(rd && day==first && second>first && yr==year && scheduled<4);
    assert(n==(scheduled<3?(4u>>scheduled):1u));scheduled++;rd[0x204]=n;
    for(unsigned j=0;j<n;j++){
        unsigned h=field[2*j]>>14,a=field[2*j+1]>>14;uint32_t* slot=ko_slot(rd,j);
        slot[0]=field[2*j];slot[1]=field[2*j+1];slot[2]=UINT32_MAX;slot[3]=j<<22;
        for(unsigned leg=0;leg<2;leg++){
            unsigned x=h>a?2:0,y=h>a?0:2,ph=0,pa=0;
            if(r==COL_QF && year==2026){
                unsigned k=0;while(k<14 && (ko[k][0]!=h || ko[k][1]!=a))k++;
                assert(k<14);x=ko[k][2];y=ko[k][3];ph=ko[k][4];pa=ko[k][5];
            }
            unsigned id=add(r,h,a,x,y,0);unsigned char* m=test_match(id);
            test_day[id]=leg?second:first;m[0x1e]=ph;m[0x21]=pa;((uint16_t*)(slot+2))[leg]=id;
            unsigned swap=h;h=a;a=swap;
        }
    }
    return 1;
}
static void replay_phase(brreg_t* cfg,int phase){
    day=cfg->phases[phase].first;unsigned before=used,count=scheduled;
    brreg_tick();assert(scheduled==count+1);
    uint32_t winners[4];assert(!brreg_results(cfg,phase,winners,NULL));
    for(unsigned j=before+1;j<=used;j++)test_match(j)[7]=0x40;
    day=cfg->phases[phase].second;
    assert(brreg_results(cfg,phase,winners,NULL));
}
int main(void){
    unsigned v[620];
    for(int i=0;i<5;i++){
        unsigned n=num();assert(n<=620);read_vec(v,n);
        if(i<3)assert(fl26_swiss_brgrid(v,n)==(i==2?24:190));
        else assert(fl26_swiss_brregional(v,n)==(i==3?3:1));
    }
    read_vec(clubs,20);for(int s=0;s<2;s++){for(int j=0;j<190;j++)read_vec(regular[s][j],4);read_vec(ranking[s],8);}
    for(int i=0;i<14;i++)read_vec(ko[i],6);
    for(int i=0;i<24;i++)read_vec(groups[i],4);
    cal=calloc((size_t)TODAY_OFF+16,1);assert(cal);g_base=1;g_tramp_setcl=(void*)1;
    unsigned fixed[8];memcpy(fixed,brgrid[2].ids,sizeof fixed);
    for(year=2026;year<=2028;year++){
        memset(records,0,sizeof records);memset(sheets,0,sizeof sheets);memset(rounds,0,sizeof rounds);
        registered=started=copied=scheduled=used=0;*(uint16_t*)(cal+TODAY_OFF+8)=year;
        assert(!fl26_swiss_brregional_blocks_legacy(COL_QF,year) && !fl26_swiss_brregional_blocks_legacy(COL_FINAL,year));
        for(int i=0;i<5;i++){*(uint16_t*)records[i]=rid[i];*(uint32_t*)(records[i]+0x80)=122;}
        assert(fl26_swiss_brregional_blocks_legacy(COL_QF,year) && fl26_swiss_brregional_blocks_legacy(COL_FINAL,year));
        for(int s=0;s<2;s++){
            unsigned char* rec=records[s];*(uint32_t*)(rec+0x308)=20u<<16;
            for(int j=0;j<20;j++){
                unsigned handle=(promoted(clubs[j])<<14)|j;*(uint32_t*)roster[j]=handle;rec_clubs(rec)[19-j]=handle;
            }
            for(int j=0;j<190;j++){unsigned* p=regular[s][j];add(rid[s],promoted(p[0]),promoted(p[1]),p[2],p[3],1);}
            co_row_t best[20];assert(co_regular(rid[s],year,best));
            for(int j=0;j<8;j++)assert(best[j].club>>14==promoted(ranking[s][j]));
            unsigned char* last=test_match(used);last[7]=0;assert(!co_regular(rid[s],year,best));last[7]=0x40;
            (*(uint16_t*)last)--;assert(!co_regular(rid[s],year,best));(*(uint16_t*)last)++;
        }
        add(COL_QF,1,2,0,0,0);add(COL_FINAL,1,2,0,0,0);
        for(int p=0;p<3;p++)replay_phase(brreg,p);
        uint32_t champion=fl26_swiss_cup_winner(COL_I);assert(champion>>14);
        if(year==2026)assert(champion>>14==2285);
        day=brreg[1].first;unsigned char* last_regular=test_match(380);
        last_regular[7]=0;brreg_tick();assert(!registered);last_regular[7]=0x40;
        brreg_tick();brreg_tick();assert(registered==1 && started==1 && copied==1 && brreg[0].done);
        brgrid_t* grid=brgrid+2;assert(grid->count==24);
        for(int j=0;j<24;j++){
            brgrid_pair_t p=grid->pairs[j];unsigned h=grid->ids[p.home],a=grid->ids[p.away],x=h>a?2:0,y=h>a?0:2;
            if(year==2026){assert(groups[j][0]==h && groups[j][1]==a);if(groups[j][2]!=255){x=groups[j][2];y=groups[j][3];}}
            add(COL_GROUPS,h,a,x,y,1);
        }
        if(year!=2026)assert(memcmp(fixed,grid->ids,sizeof fixed));
        day=brreg[1].phases[0].first;test_match(used)[7]=0;brreg_tick();assert(scheduled==3);test_match(used)[7]=0x40;
        replay_phase(brreg+1,0);
        uint32_t b=fl26_swiss_cup_winner(COL_II);assert(b>>14 && same_club(b,fl26_swiss_cup_winner(COL_GROUPS)));
        brreg_tick();assert(brreg[1].done);test_match(used)[7]=0;
        brreg_tick();assert(!brreg[1].done && !fl26_swiss_cup_winner(COL_II));
    }
    co_row_t seed={.points=10,.head=1,.gf=3,.ga=8},other={.points=10,.gf=18,.ga=1};
    assert(co_cmp(&seed,&other)<0);
    free(cal);puts("Liga BetPlay 2026/27/28: tabelas 190+190, 14 jogos da Liga I, quadrangulares 24, final em duas partidas e titulares de cada semestre.");
}
