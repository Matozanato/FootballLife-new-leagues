/* Data providers for an isolated three-season replay. The native regional
   tick determines brackets and winners from the simulated score sheets. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#ifdef NDEBUG
#error enable_assertions
#endif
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
static int day,test_day[191];
#include "fl26swiss.c"

static unsigned char records[4][0x314],matches[190][MATCH_STRIDE],rounds[4][0x210];
static uint32_t top[14],low[17],topresults[91][4],groupresults[54][4];
static unsigned used,scheduled,year;
static const uint32_t pair2026[8][2]={{73606,73616},{73609,73603},{73613,73614},{73608,73605},
    {73604,73624},{73611,899},{71675,73610},{73602,73607}};
static const unsigned goals[15][4]={{3,0},{1,1,3,4},{5,3},{1,1,2,4},{1,1,4,1},{0,2},{1,1,4,2},{3,1},
    {0,1},{4,1},{0,0,9,8},{3,0},{0,0,2,4},{3,1},{1,1,4,5}};
static unsigned char* test_rec(uint16_t r){return r==VEN_TOP?records[0]:r==VEN_LOW?records[1]:r==VEN_GROUP?records[2]:r==VEN_CUP?records[3]:NULL;}
static unsigned char* test_round(uint16_t r,uint32_t k){return r==VEN_CUP && k>=0x32 && k<=0x35?rounds[k-0x32]:NULL;}
static unsigned char* test_match(uint16_t id){return id>0 && id<=used?matches[id-1]:NULL;}
static unsigned char* test_matches(uint32_t* cap){*cap=used;return matches[0];}
static unsigned char roster[31][TEAM_STRIDE];
static unsigned nlow;
static unsigned started,registered,copied;
static unsigned char* test_teams(uint32_t* n){*n=14+nlow;return roster[0];}
static char test_start(uint16_t r){assert(r==VEN_GROUP && copied==1 && !started);started++;return 1;}
static void test_register(uint16_t r){assert(r==VEN_GROUP && started==1 && !registered && !brreg_defer_grid(r));registered++;}
static void test_list(uint16_t reg,const uint32_t* list,unsigned n){
    if(reg!=VEN_GROUP)return;
    copied++;unsigned char* rec=test_rec(reg);*(uint32_t*)(rec+0x308)=n<<16;
    for(unsigned j=0;j<n;j++)rec_clubs(rec)[n-j-1]=list[j];
}
static unsigned read_number(void){unsigned n;assert(scanf("%u",&n)==1);return n;}
static void read_vec(uint32_t* v,unsigned n){for(unsigned j=0;j<n;j++) v[j]=read_number();}
static void set_record(unsigned reg,const uint32_t* ids,unsigned n){
    unsigned char* rec=test_rec(reg);
    *(uint16_t*)rec=reg;*(uint32_t*)(rec+0x308)=n<<16;
    for(unsigned j=0;j<n;j++) rec_clubs(rec)[n-1-j]=ids[j]<<14;
}
static unsigned append(unsigned reg,uint32_t h,uint32_t a,unsigned x,unsigned y,int played){
    assert(used<190 && h!=a);unsigned char* m=matches[used++];
    *(uint32_t*)m=used;*(uint16_t*)(m+4)=reg;*(uint16_t*)(m+8)=year;
    *(uint32_t*)(m+0x14)=h<<14;*(uint32_t*)(m+0x18)=a<<14;m[0x1c]=x;m[0x1f]=y;m[7]=played?0x40:0;
    return used;
}
static int record_draw(uint16_t r,uint8_t kind,uint32_t* field,unsigned count,int yr,int first,int second){
    unsigned f=scheduled++;assert(r==VEN_CUP && f<4 && kind==0x32+f && yr==year && !second && day==first);
    assert(count==(8u>>f));unsigned char* rd=rounds[f];rd[0x204]=count;
    for(unsigned t=0;t<count;t++){
        unsigned h=field[2*t]>>14,a=field[2*t+1]>>14;
        if(year==2026 && f==0){assert(h==pair2026[t][0] && a==pair2026[t][1]);}
        unsigned k=(f==0?0:f==1?8:f==2?12:14)+t;
        unsigned id=append(r,h,a,goals[k][0],goals[k][1],0);
        test_day[id]=first;test_match(id)[0x1e]=goals[k][2];test_match(id)[0x21]=goals[k][3];
        uint32_t* slot=ko_slot(rd,t);slot[0]=field[2*t];slot[1]=field[2*t+1];slot[2]=UINT32_MAX;slot[3]=t<<22;
        ((uint16_t*)(slot+2))[0]=id;
    }
    return 1;
}

int main(void){
    uint32_t vec[600];unsigned n=read_number();read_vec(vec,n);assert(fl26_swiss_brgrid(vec,n)==182);
    for(unsigned y=0;y<2;y++){
        n=read_number();read_vec(vec,n);assert(fl26_swiss_brgrid(vec,n)==(y?60:54));
        n=read_number();read_vec(vec,n);assert(fl26_swiss_brregional(vec,n)==4);
    }
    read_vec(&nlow,1);assert(nlow==16 || nlow==17);read_vec(top,14);read_vec(low,nlow);
    for(unsigned i=0;i<91;i++)read_vec(topresults[i],4);
    for(unsigned i=0;i<54;i++)read_vec(groupresults[i],4);
    for(unsigned j=0;j<14+nlow;j++) *(uint32_t*)roster[j]=((j<14?top[j]:low[j-14])<<14)|j;
    cal=calloc((size_t)TODAY_OFF+16,1);assert(cal);g_base=1;g_tramp_setcl=(void*)1;
    for(year=2026;year<=2028;year++){
        memset(matches,0,sizeof matches);memset(rounds,0,sizeof rounds);used=scheduled=0;
        *(uint16_t*)(cal+TODAY_OFF+8)=year;
        brreg_t* cfg=brreg+(year!=2026);
        cfg->year=year;cfg->done=cfg->opening=0;
        assert(brreg_in_year(cfg,year) && !brreg_in_year(brreg+(cfg==brreg),year));
        assert(fl26_swiss_brregional_blocks_legacy(VEN_CUP,year));
        uint32_t high[14],lower[17];memcpy(high,top,sizeof top);memcpy(lower,low,sizeof low);
        if(year==2028){/* Physical divisional exchange before opening the cup. */
            uint32_t tmp=high[0];high[0]=lower[0];lower[0]=tmp;
        }
        set_record(VEN_TOP,high,14);set_record(VEN_LOW,lower,nlow);
        for(unsigned i=0;i<91;i++){
            uint32_t* p=topresults[i];unsigned a=p[0],b=p[1];
            if(year==2028){if(a==top[0])a=high[0];if(b==top[0])b=high[0];}
            append(VEN_TOP,a,b,p[2],p[3],1);
        }
        day=cfg->first;started=registered=copied=0;
        unsigned char* last=test_match(used);last[7]=0;
        assert(brreg_defer_grid(VEN_GROUP));brreg_tick();assert(!registered && !copied && !started);
        last[7]=0x40;brreg_tick();assert(registered==1 && copied==1 && started==1);
        brreg_tick();assert(registered==1 && copied==1);
        n=cfg->group_sizes[0];assert(n==(year==2026?19:20));assert(rec_count(test_rec(VEN_GROUP))==n);
        brgrid_t* grid=brgrid+(year==2026?1:2);
        if(year==2026){
            for(unsigned i=0;i<54;i++){uint32_t* p=groupresults[i];append(VEN_GROUP,p[0],p[1],p[2],p[3],1);}
        }else{
            for(unsigned i=0;i<grid->count;i++){
                brgrid_pair_t p=grid->pairs[i];unsigned a=grid->ids[p.home],b=grid->ids[p.away];
                /* Different campaigns by team strength. Distinct winning margins separate runners. */
                unsigned hi=a>b?a:b,lo=a>b?b:a,v=1+(hi*13+lo*7)%23;
                append(VEN_GROUP,a,b,a>b?v:0,a>b?0:v,1);
            }
        }
        br_row_t seeds[20];assert(ven_seeds(cfg,year,seeds));
        if(year==2028){unsigned hit=0;for(unsigned j=0;j<8;j++) hit+=seeds[j].club>>14==high[0];assert(hit==1);}
        day=cfg->phases[0].first;
        last=test_match(used);last[7]=0;assert(!ven_seeds(cfg,year,seeds));brreg_tick();assert(!scheduled);last[7]=0x40;
        for(unsigned f=0;f<4;f++){
            day=cfg->phases[f].first;
            /* Pre-register one future sheet so the test never calls the game's calendar allocator. */
            if(!f)append(VEN_CUP,1,2,0,0,0);
            unsigned before=used;brreg_tick();assert(scheduled==f+1);
            uint32_t winners[8];assert(!brreg_results(cfg,f,winners,NULL));
            for(unsigned j=before+1;j<=used;j++)test_match(j)[7]=0x40;
            assert(brreg_results(cfg,f,winners,NULL));
            if(year==2026 && f==2)assert(winners[0]>>14==73603 && winners[1]>>14==71675);
            if(f==3){
                uint32_t champ=winners[0];assert(fl26_swiss_cup_winner(VEN_GROUP)==champ);
                unsigned char* m=test_match(used);m[0x1e]=6;assert(brreg_results(cfg,f,winners,NULL) && winners[0]!=champ);
                m[7]=0;assert(!brreg_results(cfg,f,winners,NULL) && !fl26_swiss_cup_winner(VEN_GROUP));
            }
        }
        /* Reload to the first day of the same edition with a new timeline. */
        used=91;started=registered=copied=0;day=cfg->first;g_timeline++;
        memset(rounds,0,sizeof rounds);
        assert(brreg_defer_grid(VEN_GROUP));brreg_tick();
        assert(registered==1 && copied==1 && started==1);
    }
    /* Ties on all global goals: direct points then wins, discipline unavailable. */
    ven_scores_t mini;memset(&mini,0,sizeof mini);memset(mini.gf,-1,sizeof mini.gf);memset(mini.ga,-1,sizeof mini.ga);
    br_row_t tied[2]={{.pos=0,.club=11},{.pos=1,.club=22}};
    assert(!ven_order(tied,2,1,&mini,0));
    mini.gf[0][1]=0;mini.ga[0][1]=1;
    assert(ven_order(tied,2,1,&mini,0) && tied[0].club==22);
    free(cal);puts("3 temporadas: 91 jogos do Apertura, 54/60/60 dos grupos, 8+4+2+1 eliminatorias por ano, penaltis e troca de divisao.");
}
