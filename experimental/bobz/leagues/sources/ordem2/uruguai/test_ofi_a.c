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
static int year_test=2026,day_test,dates[131];
static unsigned char* block_test;
#include "fl26swiss.c"

static unsigned char games[131][MATCH_STRIDE], rounds[5][0x210], league_rec[0x314], cup_rec[0x314];
static unsigned count,stages,alternative;
typedef struct {unsigned kind,leg,a,b,ga,gb,pa,pb;} historical;
static historical edition[130];
static unsigned num(void){unsigned n;assert(scanf("%u",&n)==1);return n;}
static unsigned char* reg_test(uint16_t r){return r==OFI_A?league_rec:r==OFI_A_CUP?cup_rec:NULL;}
static unsigned char* round_test(uint16_t r,uint32_t k){return r==OFI_A_CUP && k>=49 && k<=53?rounds[k-49]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=count;return games[1];}
static unsigned char* match_test(uint16_t id){return id && id<=count?games[id]:NULL;}
static unsigned game(unsigned rid,unsigned kind,unsigned d,unsigned a,unsigned b,unsigned ga,unsigned gb){
    assert(count<130);unsigned id=++count;unsigned char* m=games[id];
    *(uint32_t*)m=id;*(uint16_t*)(m+4)=rid;*(uint16_t*)(m+8)=year_test;m[6]=kind;
    *(uint32_t*)(m+0x14)=a;*(uint32_t*)(m+0x18)=b;m[0x1c]=ga;m[0x1f]=gb;dates[id]=d;return id;
}
static int schedule_test(uint16_t rid,uint8_t kind,uint32_t* field,unsigned n,int first,int second){
    assert(rid==OFI_A_CUP && kind>=49 && kind<=53 && second>first);
    unsigned char* rd=round_test(rid,kind);assert(!ko_slots(rd));rd[0x204]=(uint8_t)n;++stages;
    for(unsigned i=0;i<n;i++) {
        uint32_t a=field[2*i],b=field[2*i+1],*slot=ko_slot(rd,i);slot[0]=a;slot[1]=b;slot[2]=UINT32_MAX;slot[3]=i<<22;
        uint16_t* legs=(uint16_t*)(slot+2);historical *home=NULL,*away=NULL;
        for(unsigned j=0;j<130;j++){
            historical *x=edition+j;
            if(x->kind==kind && x->a==a>>14 && x->b==b>>14)home=x;
            if(x->kind==kind && x->a==b>>14 && x->b==a>>14)away=x;
        }
        if(!home || !away)fprintf(stderr,"fase %u par %u x %u\n",kind,a>>14,b>>14);
        assert(home && away);
        legs[0]=(uint16_t)game(rid,kind,first,a,b,home->ga,home->gb);
        legs[1]=(uint16_t)game(rid,kind,second,b,a,away->ga,away->gb);
        games[legs[1]][0x1e]=away->leg==2?away->pa:home->pb;
        games[legs[1]][0x21]=away->leg==2?away->pb:home->pa;
        if(alternative && kind==53) {
            games[legs[0]][0x1c]=games[legs[0]][0x1f]=0;
            games[legs[1]][0x1c]=(b>>14)==78828?2:0;
            games[legs[1]][0x1f]=(a>>14)==78828?2:0;
        }
    }
    return 1;
}
int main(int argc,char** argv) {
    assert(argc==2);alternative=atoi(argv[1]);unsigned n=num();uint32_t g[400],k[200],q[10];
    assert(n<400);for(unsigned i=0;i<n;i++)g[i]=num();assert(fl26_swiss_brgrid(g,n)==96);
    n=num();assert(n<200);for(unsigned i=0;i<n;i++)k[i]=num();
    assert(fl26_swiss_brregional(k,n)==4);
    uint32_t tmp=k[0];k[0]=5120;k[1]=6144;assert(!fl26_swiss_brregional(k,n));k[0]=tmp;
    *(uint16_t*)league_rec=OFI_A;*(uint32_t*)(league_rec+0x308)=32u<<16;*(uint16_t*)cup_rec=OFI_A_CUP;
    for(unsigned i=0;i<32;i++)rec_clubs(league_rec)[31-i]=num()<<14;
    for(unsigned i=0;i<130;i++){
        historical* j=edition+i;
        j->kind=num();j->leg=num();j->a=num();j->b=num();j->ga=num();j->gb=num();j->pa=num();j->pb=num();
        if(!j->kind){unsigned id=game(OFI_A,0,130+7*j->leg,j->a<<14,j->b<<14,j->ga,j->gb);games[id][7]|=0x40;}
    }
    assert(count==96);uint32_t expect[10];for(unsigned i=0;i<10;i++)expect[i]=num();
    block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);
    *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;g_base=1;g_tramp_setcl=(unsigned char*)1;
    for(unsigned r=0;r<4;r++) {
        day_test=brreg[0].phases[r].first;
        if(!r){games[96][7]&=~0x40;brreg_tick();assert(!stages);games[96][7]|=0x40;}
        unsigned old=count;brreg_tick();assert(count>old);
        if(!r)assert(!fl26_swiss_ofi_qualificados(OFI_A,year_test,q,10));
        for(unsigned i=old+1;i<=count;i++)games[i][7]|=0x40;
        if(r==1){
            assert(fl26_swiss_ofi_qualificados(OFI_A,year_test,q,10)==10);
            for(unsigned i=0;i<10;i++){unsigned j=0;while(j<10 && q[j]!=expect[i])j++;assert(j<10);}
        }
    }
    day_test=brreg[0].phases[3].second;brreg_tick();
    assert(stages==5 && count==130 && brreg[0].done);
    unsigned winner=fl26_swiss_cup_winner(OFI_A_CUP)>>14;
    assert(winner==(alternative?78828u:78817u));
    assert(!fl26_swiss_ofi_qualificados(OFI_A,year_test+1,q,10));
    free(block_test);
    printf("OFI A %u partidas, 10 vagas Copa AUF, campeao %u\n",count,winner);return 0;
}
