/* The Mod Studio sports selectors run unchanged. The adapters supply the
   Serie A field, six resolved cup finals and the publication destination. */
#define FL26_JOIN_TEST
#include "fl26join.c"
#include <assert.h>
static uint32_t cb[128],sa=1;
static int(*qualify)(const uint32_t*,int,uint32_t*,int);
static int test_list(unsigned r,uint32_t* out){for(int i=0;i<20;i++)out[i]=(sa+i)<<14;return 20;}
static int test_title(uint32_t reg,uint32_t kind,uint32_t tie,uint32_t y,uint32_t* out){out[0]=100+reg;out[1]=200+reg;return 2;}
static int test_publish(uint32_t y,const uint32_t* in,int n,const uint32_t* rank,unsigned size){return qualify(in,n,cb,128);}
static void* test_export(HMODULE lib,const char* name){
    if(!strcmp(name,"fl26_swiss_brcup_edition"))return (void*)test_publish;
    if(!strcmp(name,"fl26_swiss_brcup_finalists"))return (void*)test_title;
    return (void*)GetProcAddress(lib,name);
}
#include "sp_cup_test.h"
int main(int argc,char**argv){
    assert(argc==2);HMODULE dll=LoadLibraryW(L"fl26brasil.dll");assert(dll);
    qualify=(void*)GetProcAddress(dll,"fl26_swiss_brcup_qualify");assert(qualify);
    uint32_t order[]={26001,26002,26003,26004},moves[]={2028,26002,26001,26001,26002,26003,26004};
    br_ranking[0]=26001;br_ranking_size=1;br_ranking_year=2027;br_configured=1;
    for(unsigned i=0;i<6;i++)br_cup_titles[i].reg=i+1;
    for(unsigned i=0;i<27;i++){
        br_federations[i].reg=br_cup_feds[i].reg=i?700+i:1015;
        br_federations[i].quota=i==0?4:i<9?3:2;
        br_cup_feds[i].quota=i<21?4:3;
        br_order_t* table=&br_cup_state_order[i];
        table->year=2028;table->size=6;
        for(int k=0;k<6;k++)table->ids[k]=1000+10*i+k;
        br_fed_order[i]=*table;
    }
    br_fed_selective[0]=72;br_cup_selective_place[0]=2;
    br_selective_order[0]=(br_order_t){.year=2028,.size=4};
    memcpy(br_selective_order[0].ids,order,sizeof order);
    for(unsigned mode=0;mode<3;mode++){
        moves[1]=mode==0?26002:mode==1?26001:26003;
        moves[2]=mode==0?26001:mode==1?26002:26004;
        assert(fl26_join_sp_escolha(moves,7)==4);
        uint32_t sd[96],down[]={801,802},last[32];
        last[0]=801;last[1]=802;for(unsigned i=2;i<32;i++)last[i]=10000+i;
        assert(br_make_field(2028,NULL,0,down,2,last,sd)==96);
        assert(brd_contains(sd,96,moves[1]) && !brd_contains(sd,96,moves[2]));
        assert(sp_test_cup(dll,2028)==128);
        assert(brd_contains(cb,128,moves[2]) && !brd_contains(cb,128,moves[1]));
        assert(!br_make_field(2028,moves+1,1,down,2,last,sd));
        sa=moves[2];assert(!sp_test_cup(dll,2028));sa=1;
        assert(!sp_choice(0,2027));br_selective_order[0].ids[3]=26006;
        assert(!sp_choice(0,2028));br_selective_order[0].ids[3]=26004;
        printf("FPF: 96 Serie D (%u), 128 Copa do Brasil (%u)\n",moves[1],moves[2]);
    }
    return 0;
}
