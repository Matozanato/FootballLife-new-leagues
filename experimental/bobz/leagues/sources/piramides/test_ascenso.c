/* Histórico oficial do Ascenso, com transporte de agenda e súmulas em memória. */
#include <assert.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
static unsigned char* reg(uint16_t),*rodada(uint16_t,uint32_t),*partida(uint16_t),*partidas(uint32_t*);
static int agendar(uint16_t,uint8_t,uint32_t*,unsigned,int,int);
static void lista(uint16_t,const uint32_t*,unsigned),registrar(uint16_t);
static char iniciar(uint16_t);
static unsigned char* bloco;
static int dia,datas[300];
#include "fl26swiss.c"
static unsigned char registros[4][0x320],rounds[4][3][0x210],games[300][MATCH_STRIDE];
static unsigned count,year=2026;
static unsigned ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static int pos(unsigned rid){return rid==CH_B?0:rid==CH_LIGUILLA?1:rid==CH_TITULO?2:rid==CH_PERMANENCIA?3:-1;}
static unsigned char* reg(uint16_t rid){int p=pos(rid);return p<0?NULL:registros[p];}
static unsigned char* rodada(uint16_t rid,uint32_t kind){int p=pos(rid);return p<0||kind<0x33||kind>0x35?NULL:rounds[p][kind-0x33];}
static unsigned char* partida(uint16_t id){return id && id<=count?games[id-1]:NULL;}
static unsigned char* partidas(uint32_t* cap){*cap=count;return games[0];}
static void lista(uint16_t r,const uint32_t* v,unsigned n){(void)r;(void)v;(void)n;}
static char iniciar(uint16_t r){(void)r;return 1;}
static void registrar(uint16_t r){(void)r;}
static unsigned adicionar(unsigned rid,unsigned kind,unsigned a,unsigned b,int x,int y){
    unsigned char* m=games[count++];assert(count<300);memset(m,0,MATCH_STRIDE);
    *(uint32_t*)m=count;*(uint16_t*)(m+4)=rid;*(uint16_t*)(m+8)=year;m[6]=kind;
    *(uint32_t*)(m+0x14)=a<<14;*(uint32_t*)(m+0x18)=b<<14;
    if(x>=0){m[0x1c]=x;m[0x1f]=y;m[7]=0x40;}
    return count;
}
static int agendar(uint16_t r,uint8_t k,uint32_t* field,unsigned ties,int first,int second){
    unsigned char* rd=rodada(r,k);assert(rd && dia<=first);
    if(ko_slots(rd))return 1;
    rd[0x204]=ties;
    for(unsigned j=0;j<ties;j++){
        uint32_t* slot=ko_slot(rd,j);slot[0]=field[2*j];slot[1]=field[2*j+1];slot[2]=UINT32_MAX;slot[3]=j<<22;
        uint16_t* ids=(uint16_t*)(slot+2);
        unsigned a=slot[0]>>14,b=slot[1]>>14;
        ids[0]=adicionar(r,k,a,b,-1,-1);datas[ids[0]]=first;
        if(second){ids[1]=adicionar(r,k,b,a,-1,-1);datas[ids[1]]=second;}
    }
    return 1;
}
static void placar(unsigned id,unsigned x,unsigned y,unsigned px,unsigned py){
    unsigned char* m=partida(id);assert(m);
    m[7]=0x40;m[0x1c]=x;m[0x1f]=y;m[0x1e]=px;m[0x21]=py;
}
static uint16_t* par(unsigned rid,unsigned kind,unsigned posi,unsigned casa,unsigned fora){
    uint32_t* v=ko_slot(rodada(rid,kind),posi);assert(v[0]>>14==casa && v[1]>>14==fora);
    return (uint16_t*)(v+2);
}
int main(void){
    uint32_t v[200],order[16],clubes[16];
    for(unsigned f=0;f<3;f++){
        unsigned n=ler();for(unsigned i=0;i<n;i++)v[i]=ler();
        if(!f)memcpy(clubes,v+9,sizeof clubes);
        assert(fl26_swiss_brregional(v,n)==(f?1:3));
    }
    bloco=calloc((size_t)TODAY_OFF+16,1);assert(bloco);*(uint16_t*)(bloco+TODAY_OFF+8)=year;
    g_base=1;g_tramp_setcl=(unsigned char*)1;
    for(unsigned i=0;i<4;i++)*(uint16_t*)registros[i]=(uint16_t[]){CH_B,CH_LIGUILLA,CH_TITULO,CH_PERMANENCIA}[i];
    *(uint32_t*)(registros[0]+0x308)=16<<16;
    for(int i=0;i<16;i++)rec_clubs(registros[0])[i]=clubes[15-i]<<14;
    for(unsigned i=0;i<240;i++){unsigned a=ler(),b=ler(),x=ler(),y=ler();adicionar(CH_B,0,a,b,x,y);}
    dia=brreg[0].phases[0].first;games[239][7]=0;
    brreg_tick();assert(count==240);
    games[239][7]=0x40;brreg_tick();
    assert(count==247 && !fl26_swiss_ch_ascenso_order(year,order,16));
    uint16_t* q1=par(CH_LIGUILLA,0x33,0,73439,73438);
    uint16_t* q2=par(CH_LIGUILLA,0x33,1,73441,73448);
    uint16_t* q3=par(CH_LIGUILLA,0x33,2,73447,73440);
    uint16_t* title=par(CH_TITULO,0x35,0,73437,73446);
    assert(!ko_slots(rodada(CH_PERMANENCIA,0x35)));
    placar(q1[0],1,1,0,0);placar(q1[1],1,0,0,0);
    placar(q2[0],3,1,0,0);placar(q2[1],2,4,0,0);
    placar(q3[0],2,0,0,0);placar(q3[1],1,1,0,0);
    dia=brreg[0].phases[1].first;brreg_tick();assert(!ko_slots(rodada(CH_LIGUILLA,0x34)));
    placar(title[0],0,0,5,4);
    assert(fl26_swiss_ch_ascenso_order(year,order,16)==16 && order[0]==73437 && order[1]==73446);
    brreg_tick();
    uint16_t* s1=par(CH_LIGUILLA,0x34,0,73441,73446);
    uint16_t* s2=par(CH_LIGUILLA,0x34,1,73447,73438);
    placar(s1[0],2,0,0,0);placar(s1[1],1,0,0,0);placar(s2[0],0,0,0,0);placar(s2[1],2,1,0,0);
    dia=brreg[0].phases[2].first;brreg_tick();
    uint16_t* f=par(CH_LIGUILLA,0x35,0,73441,73438);
    placar(f[0],1,0,0,0);assert(!fl26_swiss_ch_liguilla_winner(year));placar(f[1],1,0,5,3);
    assert(count==253 && fl26_swiss_ch_liguilla_winner(year)==73438);
    placar(f[1],1,0,3,5);assert(fl26_swiss_ch_liguilla_winner(year)==73441);
    placar(title[0],0,0,4,5);assert(fl26_swiss_ch_ascenso_order(year,order,16)==16 && order[0]==73446);
    games[0][7]=0;assert(!fl26_swiss_ch_ascenso_order(year,order,16));games[0][7]=0x40;
    assert(fl26_swiss_ch_ascenso_order(year+1,order,16)==0);
    count=0;year=2027;memset(rounds,0,sizeof rounds);*(uint16_t*)(bloco+TODAY_OFF+8)=year;
    for(unsigned a=0;a<16;a++)for(unsigned b=0;b<16;b++)if(a!=b){
        unsigned h=a<b?2:0,v=b<a?2:0;
        if(a>=14 && b>=14){h=a==14?1:2;v=0;}
        adicionar(CH_B,0,clubes[a],clubes[b],h,v);
    }
    dia=brreg[0].phases[0].first;brreg_tick();
    assert(!ko_slots(rodada(CH_TITULO,0x35)) && !fl26_swiss_ch_ascenso_order(year,order,16));
    uint16_t* desempate=par(CH_PERMANENCIA,0x35,0,clubes[15],clubes[14]);
    placar(desempate[0],1,2,0,0);
    assert(fl26_swiss_ch_ascenso_order(year,order,16)==16 && order[15]==clubes[15]);
    placar(desempate[0],1,1,6,5);
    assert(fl26_swiss_ch_ascenso_order(year,order,16)==16 && order[15]==clubes[14]);
    printf("Ascenso 2026: 240 jogos, desempate 5-4, sete apurados, seis chaves de ida e volta; dois campeoes alternativos.\n");
    free(bloco);return 0;
}
