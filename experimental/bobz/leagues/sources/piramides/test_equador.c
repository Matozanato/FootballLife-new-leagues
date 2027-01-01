/* Resultados das duas ligas passam pelo tick que fornece clubes às fases finais. */
#include <assert.h>
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
static unsigned char* registro_ec(uint16_t);
static unsigned char* partidas_ec(uint32_t*);
static void lista_ec(uint16_t,const uint32_t*,unsigned);
void ec_reabrir(const uint32_t*,const uint32_t*);
void ec_fechar(unsigned,unsigned);
#include "fl26swiss.c"

static uint16_t regs[]={224,341,7168,9216,11264,13312,15360};
static unsigned char registros[7][0x314], registros_partida[512][MATCH_STRIDE];
static uint32_t total;
static int aberturas;
static unsigned char* registro_ec(uint16_t r){
    for(int i=0;i<7;i++) if(regs[i]==r) return registros[i];
    return NULL;
}
static unsigned char* partidas_ec(uint32_t* n){*n=total;return registros_partida[0];}
static void lista_ec(uint16_t r,const uint32_t* campo,unsigned n){
    unsigned char* p=registro_ec(r);assert(p&&n<=16);
    *(uint32_t*)(p+0x308)=n<<16; memcpy(rec_clubs(p),campo,n*sizeof *campo);
    if(ec_fonte(r)) aberturas++;
}
static unsigned ler(void){unsigned x;assert(scanf("%u",&x)==1);return x;}

int main(void){
    unsigned vetor[1600],campo[16], esperado[16], final[16];
    for(unsigned k=0;k<7;k++)*(uint16_t*)registros[k]=regs[k];
    for(unsigned k=0,lim=ler();k<lim;k++){
        unsigned tipo=ler(),n=ler(); assert(n<=1600);
        for(unsigned j=0;j<n;j++) vetor[j]=ler();
        if(tipo==1)assert(fl26_swiss_brgrid(vetor,n)==vetor[3]);
        if(tipo==2)assert(fl26_swiss_brregional(vetor,n)==1);
        if(tipo==3)assert(fl26_swiss_brstate_pool(vetor,n)==1);
    }
    for(unsigned k=0;k<2;k++){
        unsigned n=ler();
        for(unsigned j=0;j<n;j++)campo[j]=ler()<<14;
        lista_ec(regs[k],campo,n);
    }
    unsigned limite=ler(),todos=ler();
    assert(limite==486 && todos==504);
    for(unsigned k=0;k<todos;k++){
        unsigned reg=ler(),a=ler(),b=ler(),h=ler(),v=ler();
        unsigned char* m=registros_partida[k];
        *(uint16_t*)m=k;*(uint16_t*)(m+4)=reg;*(uint16_t*)(m+8)=2026;
        *(uint32_t*)(m+0x14)=a<<14;*(uint32_t*)(m+0x18)=b<<14;
        m[0x1c]=h;m[0x1f]=v;m[7]=k<limite?0x40:0;
    }
    total=372;registros_partida[239][7]=0;
    /* Os dois últimos blocos da lista são os 132 jogos da B e as fases finais. */
    for(int d=0;d<365;d++)br_state_pool_tick(2026,d);
    assert(aberturas>=2 && !rec_count(registro_ec(7168)));
    aberturas=0;registros_partida[239][7]=0x40;
    for(unsigned p=0;p<br_state_pool_count;p++) {
        const br_state_pool_t* pool=&br_state_pools[p];
        br_state_pool_tick(2026,pool->first);
    }
    for(unsigned k=2;k<7;k++){
        unsigned n=ler();uint32_t* cl=rec_clubs(registros[k]);
        assert(rec_count(registros[k])==n);
        for(unsigned j=0;j<n;j++) {esperado[j]=ler();assert((cl[j]>>14)==esperado[j]);}
    }
    total=limite;
    for(unsigned k=2;k<7;k++){
        unsigned n=ler();
        if (!n) {assert(!fl26_swiss_brstate_pool_order(regs[k],2026,final,16));continue;}
        assert(fl26_swiss_brstate_pool_order(regs[k],2026,final,16)==n);
        for(unsigned j=0;j<n;j++) {esperado[j]=ler();assert(final[j]==esperado[j]);}
    }
    uint8_t jogados[16];
    assert(fl26_swiss_ec_table(224,2026,final,jogados,16)==0);
    assert(fl26_swiss_ec_table(341,2026,final,jogados,16)==12);
    assert((final[0]>>14)==73501 && (final[1]>>14)==73500 && jogados[0]==32);
    ec_reabrir(rec_clubs(registros[0]),rec_clubs(registros[1]));
    ec_fechar(0,0);
    total=todos;
    for(unsigned k=limite;k<todos;k++) registros_partida[k][7]=0x40;
    assert(fl26_swiss_ec_table(224,2026,final,jogados,16)==16);
    assert(jogados[0]==40 && jogados[6]==36 && jogados[15]==40);
    ec_fechar(73501,73500);
    /* As duas filiais venceriam os profissionais até ficarem acima de ambos.
       Também neste cenário só os dois elegíveis mais bem colocados sobem. */
    for(unsigned k=372;k<todos;k++) {
        unsigned char* m=registros_partida[k];
        if (*(uint16_t*)(m+4)!=13312) continue;
        unsigned h=*(uint32_t*)(m+0x14)>>14, a=*(uint32_t*)(m+0x18)>>14;
        int hf=h==73497||h==73499, af=a==73497||a==73499;
        if (hf||af) {m[0x1c]=hf?9:0;m[0x1f]=af?9:0;}
    }
    assert(fl26_swiss_ec_table(341,2026,final,jogados,16)==12);
    unsigned prom[2],np=0,nf=0;
    for(unsigned i=0;i<6 && np<2;i++){
        unsigned id=final[i]>>14;
        if(id==73497||id==73499)nf++;
        else prom[np++]=id;
    }
    assert(np==2 && nf>=1);
    ec_reabrir(rec_clubs(registros[0]),rec_clubs(registros[1]));ec_fechar(prom[0],prom[1]);
    /* Uma campanha alternativa leva o Libertad do quadrangular ao hexagonal principal. */
    total=372;
    for(unsigned i=0;i<240;i++) {
        unsigned char* m=registros_partida[i];
        if ((*(uint32_t*)(m+0x14)>>14)==73484) {m[0x1c]=6;m[0x1f]=0;}
        if ((*(uint32_t*)(m+0x18)>>14)==73484) {m[0x1c]=0;m[0x1f]=6;}
    }
    for(unsigned p=0;p<br_state_pool_count;p++) br_state_pool_tick(2026,br_state_pools[p].first);
    assert((rec_clubs(registro_ec(7168))[0]>>14)==73484);
    for(unsigned p=0;p<4;p++)assert((rec_clubs(registro_ec(9216))[p]>>14)!=73484);
    /* Nova temporada. A elite adotará novo formato, a B volta a apurar duas chaves. */
    for(unsigned i=0;i<372;i++)*(uint16_t*)(registros_partida[i]+8)=2027;
    total=372;aberturas=0;
    for(unsigned p=0;p<br_state_pool_count;p++){
        if (p && br_state_pools[p-1].first==br_state_pools[p].first)continue;
        br_state_pool_tick(2027,br_state_pools[p].first);
    }
    assert(aberturas>=2);
    assert(!ec_ativo(224,2027) && ec_ativo(341,2027));
    puts("LigaPro: 486 placares reais, 18 projetados, cinco fases, virada A/B no join, filiais e nova abertura da B.");
}
