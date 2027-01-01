/* Teste integrado dos leitores e da passagem entre as duas ligas do CID 818. */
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
static void publicar_pool(const uint32_t*,unsigned);
static int year_test,day_test,dates[300];
static unsigned char* block_test;
#include "fl26swiss.c"

static unsigned char registros[4][0x314],rodadas[3][0x210],partidas[900][MATCH_STRIDE];
static unsigned total,modo,publicado,agendadas;
static uint32_t inicial,esperado[18];
static const uint16_t ids[]={AUF_C_INICIAL,AUF_C_CHAVE,AUF_C_FINAL,AUF_C_ACESSO};
static uint32_t ler(void){unsigned x;assert(scanf("%u",&x)==1);return x;}
static unsigned char* reg_test(uint16_t r){for(unsigned i=0;i<4;i++)if(ids[i]==r)return registros[i];return NULL;}
static unsigned char* round_test(uint16_t r,uint32_t k){
    if(r==AUF_C_CHAVE && (k==0x34 || k==0x35))return rodadas[k-0x34];
    return r==AUF_C_ACESSO && k==0x35?rodadas[2]:NULL;
}
static unsigned char* match_test(uint16_t n){return n && n<=total?partidas[n]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=total;return partidas[1];}
static unsigned jogo(uint16_t r,uint32_t a,uint32_t b,unsigned ga,unsigned gb,int dia){
    unsigned id=++total;assert(id<900 && a && b && a!=b);
    unsigned char* m=partidas[id];
    *(uint32_t*)m=id;*(uint16_t*)(m+4)=r;*(uint16_t*)(m+8)=year_test;
    *(uint32_t*)(m+0x14)=a;*(uint32_t*)(m+0x18)=b;
    m[0x1c]=ga;m[0x1f]=gb;if(id<300)dates[id]=dia;return id;
}
static void publicar_pool(const uint32_t* clubes,unsigned n){
    assert(!publicado && n==18);
    uint32_t* campo=rec_clubs(registros[2]);
    for(unsigned i=0;i<n;i++){
        assert(clubes[i]==esperado[i]);
        for(unsigned j=0;j<i;j++)assert(!same_club(campo[j],clubes[i]));
        campo[i]=clubes[i];
    }
    *(uint32_t*)(registros[2]+0x308)=n<<16;publicado=n;
}
static int schedule_test(uint16_t reg,uint8_t kind,uint32_t* campo,unsigned n,int ida,int volta){
    assert(!volta && ida==day_test);
    assert((reg==AUF_C_CHAVE && (kind==0x34 || kind==0x35)) || (reg==AUF_C_ACESSO && kind==0x35));
    unsigned char* rodada=round_test(reg,kind);assert(rodada && !rodada[0x204]);
    rodada[0x204]=n;
    for(unsigned i=0;i<n;i++){
        uint32_t a=campo[2*i],b=campo[2*i+1];
        if(reg==AUF_C_ACESSO)assert(a==inicial && b!=a && modo<2);
        uint32_t* slot=ko_slot(rodada,i);slot[0]=a;slot[1]=b;slot[2]=UINT32_MAX;slot[3]=i<<22;
        unsigned id=jogo(reg,a,b,0,0,ida);*(uint16_t*)(slot+2)=(uint16_t)id;
        partidas[id][0x1e]=reg==AUF_C_ACESSO && modo==1?3:4;
        partidas[id][0x21]=reg==AUF_C_ACESSO && modo==1?4:3;
    }
    agendadas++;return 1;
}
static unsigned registrar(int (*func)(const uint32_t*,int)){
    unsigned n=ler();uint32_t v[512];assert(n<=512);
    for(unsigned i=0;i<n;i++)v[i]=ler();
    return func(v,n);
}
int main(int argc,char** argv){
    assert(argc==2);modo=atoi(argv[1]);year_test=2026+(int)modo;
    assert(registrar(fl26_swiss_brgrid)==117 && registrar(fl26_swiss_brgrid)==153);
    assert(registrar(fl26_swiss_brregional)==2 && registrar(fl26_swiss_brregional)==1);
    assert(registrar(fl26_swiss_brstate_pool)==1);
    assert(registrar(fl26_swiss_brstate_pool)==0); /* semente repetida */
    for(unsigned i=0;i<4;i++)*(uint16_t*)registros[i]=ids[i];
    *(uint32_t*)(registros[0]+0x308)=28u<<16;
    for(unsigned i=0;i<28;i++)rec_clubs(registros[0])[27-i]=ler()<<14;
    for(unsigned i=0;i<117;i++){
        unsigned a=ler(),b=ler(),ga=ler(),gb=ler();
        partidas[jogo(AUF_C_INICIAL,a<<14,b<<14,ga,gb,120)][7]|=0x40;
    }
    for(unsigned i=0;i<18;i++)esperado[i]=ler()<<14;
    block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);
    *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;g_base=1;g_tramp_setcl=(unsigned char*)1;
    brreg_t* principal=&brreg[0];
    day_test=br_state_pools[0].first;
    partidas[117][7]&=~0x40;br_state_pool_tick(year_test,day_test);assert(!publicado);
    partidas[117][7]|=0x40;br_state_pool_tick(year_test,day_test);assert(publicado==18);
    for(unsigned f=0;f<2;f++){
        day_test=principal->phases[f].first;
        unsigned anterior=total;brreg_tick();assert(agendadas==f+1);
        for(unsigned i=anterior+1;i<=total;i++)partidas[i][7]|=0x40;
    }
    inicial=auf_c_inicial_winner(year_test);assert(inicial);
    uint32_t ordem[18],promovidos[2];
    unsigned n=0;
    if(modo==2)ordem[n++]=inicial;
    for(unsigned i=0;i<18;i++)if(esperado[i]!=inicial)ordem[n++]=esperado[i];
    if(modo!=2)ordem[n++]=inicial;
    assert(n==18);
    for(unsigned i=0;i<18;i++)for(unsigned j=i+1;j<18;j++)
        partidas[jogo(AUF_C_FINAL,ordem[i],ordem[j],1,0,300)][7]|=0x40;
    day_test=brreg[1].phases[0].first;
    partidas[total][7]&=~0x40;brreg_tick();
    assert(agendadas==2 && !fl26_swiss_auf_c_acessos(year_test,promovidos,2));
    partidas[total][7]|=0x40;brreg_tick();
    assert(agendadas==(modo==2?2u:3u));
    if(modo!=2){
        assert(!fl26_swiss_auf_c_acessos(year_test,promovidos,2));
        partidas[total][7]|=0x40;brreg_tick();
    }
    assert(fl26_swiss_auf_c_acessos(year_test,promovidos,2)==2);
    assert(promovidos[0]==ordem[0]>>14 && promovidos[1]==(modo==0?inicial:ordem[1])>>14);
    assert(promovidos[0]!=promovidos[1]);
    g_ncupwin=0;brreg[0].done=brreg[1].done=0;
    assert(fl26_swiss_auf_c_acessos(year_test,promovidos,2)==2);
    uint32_t handles[32];
    uint8_t played[32];
    assert(fl26_swiss_auf_table(AUF_C_INICIAL,year_test,handles,played,32)==28);
    for(int k=0;k<2;k++)assert(handles[k]>>14==promovidos[k]);
    for(int k=0;k<28;k++)assert(played[k]>=8 && played[k]<=9);
    unsigned c_total=total;
    const unsigned old_teams[14]={73588,73589,73590,73591,73592,73593,73594,73595,73596,73597,73598,73599,73600,73601};
    for(unsigned i=0;i<14;i++)for(unsigned j=0;j<14;j++)if(i!=j) {
        unsigned id=jogo(345,old_teams[i]<<14,old_teams[j]<<14,i<j,i>j,301);
        partidas[id][7]|=0x40;
    }
    assert(fl26_swiss_auf_table(345,year_test,handles,played,32)==14);
    assert(played[0]==26);
    auf_season_row_t history[14]={0};
    assert(auf_season_store(year_test,history,0));
    for(int i=0;i<14;i++){
        assert(history[i].id==old_teams[i] && history[i].games==26 && history[i].points==6*(13-i));
    }
    if(modo==1){assert(handles[12]>>14==73600 && handles[13]>>14==73601);}
    partidas[total][7]&=~0x40;
    assert(fl26_swiss_auf_table(345,year_test,handles,played,32)==0);
    partidas[total][7]|=0x40;
    history[0].points--;
    assert(auf_season_store(year_test,history,1));
    assert(!auf_season_store(year_test,history,0)); /* divergent branch */
    total=c_total;
    printf("AUF C %d, %u jogos, %u clubes na segunda fase, acessos %u/%u\n",
           year_test,total,publicado,promovidos[0],promovidos[1]);
#ifdef AUF_CAMPOS_VARIAVEIS
    for(unsigned k=1;k<=4;k++) {
        unsigned ngd=12-k,ngc=28+k;
        assert(registrar(fl26_swiss_brgrid)==ngd*(ngd-1)/2);
        assert(registrar(fl26_swiss_brgrid)>117);
        rec_clubs(registros[0])[ngc-1]=(90000u+k)<<14;
        *(uint32_t*)(registros[0]+0x308)=ngc<<16;
        brreg_t cfg=*principal;
        assert(auf_dc_config(&cfg) && cfg.ngroups==3);
        const brgrid_t* grid=brreg_grid(AUF_C_INICIAL,ngc);
        unsigned slots[32];uint8_t seen[32][32]={0};
        assert(grid && brgrid_slots(grid,rec_clubs(registros[0]),slots));
        unsigned valid[3]={0};
        for(unsigned j=0;j<grid->count;j++){
            unsigned a=grid->pairs[j].home,b=grid->pairs[j].away;
            assert(!seen[a][b] && !seen[b][a] && a!=b);
            seen[a][b]=1;
            for(int g=0;g<3;g++){
                int ins=0;
                for(unsigned t=0;t<cfg.group_sizes[g];t++)ins+=(grid->ids[a]==cfg.ids[g][t] || grid->ids[b]==cfg.ids[g][t]);
                if(ins==2)valid[g]++;
            }
        }
        for(int g=0;g<3;g++){unsigned n=cfg.group_sizes[g];assert(valid[g]==n*(n-1)/2);}
        assert(grid->count==cfg.games);
        br_row_t groups[BRREG_GROUPS][BRREG_GROUP_SIZE],all[BRREG_GROUP_SIZE];
        assert(brreg_tables(&cfg,year_test,groups,all)==ngc);
        for(unsigned j=0;j<ngc;j++)assert((all[j].club>>14)<0x3ff00);
    }
#endif
    free(block_test);return 0;
}
