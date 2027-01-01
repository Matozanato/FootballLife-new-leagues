/* Transporte de calendário e de inscrições aplicado ao motor de partidas da candidata. */
#include <assert.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
static unsigned char* reg(uint16_t);
static unsigned char* rodada(uint16_t,uint32_t);
static unsigned char* partida(uint16_t);
static unsigned char* partidas(uint32_t*);
static int agendar(uint16_t,uint8_t,uint32_t*,unsigned,int,int);
static void lista(uint16_t,const uint32_t*,unsigned);
static char iniciar(uint16_t);
static void registrar(uint16_t);
static unsigned char* bloco;
static int dia,datas[550];
#include "fl26swiss.c"
static unsigned char registros[3][0x314],jogos[550][MATCH_STRIDE],fases[2][0x210];
static unsigned n,abertas,agendadas,etapas[550];
static unsigned char* reg(uint16_t r){return r==67?registros[0]:r==CH_COPA_GRUPO?registros[1]:r==CH_COPA_FINAL?registros[2]:NULL;}
static unsigned char* rodada(uint16_t r,uint32_t k){return r==CH_COPA_FINAL && k>=0x34 && k<=0x35?fases[k-0x34]:NULL;}
static unsigned char* partida(uint16_t id){return id && id<=n?jogos[id-1]:NULL;}
static unsigned char* partidas(uint32_t* cap){*cap=n;return jogos[0];}
static unsigned ler(void){unsigned i;assert(scanf("%u",&i)==1);return i;}
static void lista(uint16_t r,const uint32_t* v,unsigned count){
    if(r!=CH_COPA_GRUPO && r!=67)return;
    assert(count==16);unsigned char* cr=reg(r);*(uint16_t*)cr=r;*(uint32_t*)(cr+0x308)=count<<16;
    for(unsigned i=0;i<count;i++)rec_clubs(cr)[count-i-1]=v[i];
}
static char iniciar(uint16_t r){assert(r==CH_COPA_GRUPO && !brreg_defer_grid(r));return 1;}
static void registrar(uint16_t r){assert(r==CH_COPA_GRUPO && !brreg_defer_grid(r));abertas++;}
static unsigned char* adicionar(unsigned rid,int ano,unsigned a,unsigned b,unsigned x,unsigned y,int played){
    assert(n<550);unsigned char* m=jogos[n++];memset(m,0,MATCH_STRIDE);
    *(uint32_t*)m=n;*(uint16_t*)(m+4)=rid;*(uint16_t*)(m+8)=ano;
    *(uint32_t*)(m+0x14)=a<<14;*(uint32_t*)(m+0x18)=b<<14;m[0x1c]=x;m[0x1f]=y;m[7]=played?0x40:0;
    return m;
}
static int agendar(uint16_t r,uint8_t k,uint32_t* field,unsigned ties,int first,int second){
    assert(r==CH_COPA_FINAL && k==0x34+agendadas && ties==(agendadas?1:2) && dia==first);
    unsigned f=agendadas++;unsigned char* rd=fases[f];rd[0x204]=ties;
    for(unsigned t=0;t<ties;t++){
        uint32_t* slot=ko_slot(rd,t);slot[0]=field[2*t];slot[1]=field[2*t+1];slot[2]=UINT32_MAX;slot[3]=t<<22;
        uint16_t* ids=(uint16_t*)(slot+2);
        for(unsigned i=49;i<=53;i++){
            unsigned char* m=partida(i);unsigned h=*(uint32_t*)(m+0x14),a=*(uint32_t*)(m+0x18);
            if(etapas[i]==7+2*f && h==slot[0] && a==slot[1])ids[0]=i;
            if(second && etapas[i]==8 && a==slot[0] && h==slot[1])ids[1]=i;
        }
        assert(ids[0]!=0xffff && (!second||ids[1]!=0xffff));
    }
    return 1;
}
int main(void){
    uint32_t v[512],seeds[16],handles[16];unsigned len=ler();
    for(unsigned i=0;i<len;i++)v[i]=ler();assert(fl26_swiss_brgrid(v,len)==48);
    len=ler();for(unsigned i=0;i<len;i++)v[i]=ler();assert(fl26_swiss_brregional(v,len)==2);
    for(unsigned i=0;i<16;i++){seeds[i]=ler();handles[i]=seeds[i]<<14;}
    lista(67,handles,16);*(uint16_t*)reg(CH_COPA_FINAL)=CH_COPA_FINAL;
    bloco=calloc((size_t)TODAY_OFF+16,1);assert(bloco);*(uint16_t*)(bloco+TODAY_OFF+8)=2026;g_base=1;g_tramp_setcl=(unsigned char*)1;
    dia=brreg[0].first;brreg_tick();assert(abertas==1 && rec_count(reg(CH_COPA_GRUPO))==16);
    for(unsigned i=1;i<=53;i++){
        etapas[i]=ler();datas[i]=ler();unsigned a=ler(),b=ler(),x=ler(),y=ler();
        unsigned char* m=adicionar(i<=48?CH_COPA_GRUPO:CH_COPA_FINAL,2026,a,b,x,y,i<=48);
        m[0x1e]=ler();m[0x21]=ler();
    }
    dia=brreg[0].phases[0].first;jogos[47][7]=0;brreg_tick();assert(!agendadas);
    jogos[47][7]=0x40;brreg_tick();assert(agendadas==1);
    for(unsigned i=48;i<52;i++)jogos[i][7]=0x40;
    dia=brreg[0].phases[1].first;brreg_tick();assert(agendadas==2);
    assert(!fl26_swiss_cup_winner(CH_COPA_GRUPO));jogos[52][7]=0x40;
    assert(fl26_swiss_cup_winner(CH_COPA_GRUPO)>>14==2707);
    jogos[52][0x1c]=0;jogos[52][0x1f]=2;assert(fl26_swiss_cup_winner(CH_COPA_GRUPO)>>14==2541);
    /* Reordena a elite anterior e promove dois clubes da própria segunda divisão. */
    n=0;uint32_t old[16],low[16],newfield[16];
    for(int i=0;i<16;i++){old[i]=seeds[15-i];low[i]=74000+i;}
    for(int i=0;i<16;i++)for(int j=0;j<16;j++)if(i!=j){
        adicionar(67,2026,old[i],old[j],i<j?2:0,i<j?0:2,1);
        adicionar(338,2026,low[i],low[j],i<j?2:0,i<j?0:2,1);
    }
    for(int i=0;i<14;i++)newfield[i]=old[i]<<14;
    newfield[14]=low[0]<<14;newfield[15]=low[4]<<14;lista(67,newfield,16);
    *(uint16_t*)(bloco+TODAY_OFF+8)=2027;dia=brreg[0].first;
    jogos[0][7]=0;brreg_tick();assert(abertas==1);
    jogos[0][7]=0x40;brreg_tick();assert(abertas==2);
    for(unsigned g=0;g<4;g++)for(unsigned j=0;j<4;j++)assert(brreg[0].ids[g][j]==newfield[ch_pos[g][j]]>>14);
    g_timeline++;brreg_tick();assert(abertas==3);
#ifdef CH_TITULO
    for(unsigned i=0;i<n;i++)if(*(uint16_t*)(jogos[i]+4)==338 &&
       (*(uint32_t*)(jogos[i]+0x14)>>14)==low[1] && (*(uint32_t*)(jogos[i]+0x18)>>14)==low[0]){
        jogos[i][0x1c]=2;jogos[i][0x1f]=0;
    }
    newfield[14]=low[1]<<14;newfield[15]=low[0]<<14;lista(67,newfield,16);
    g_timeline++;brreg_tick();assert(abertas==3);
    unsigned char* decisao=adicionar(CH_TITULO,2026,low[0],low[1],0,0,1);decisao[0x1e]=4;decisao[0x21]=5;
    brreg_tick();assert(abertas==4);
    for(unsigned g=0;g<4;g++)for(unsigned j=0;j<4;j++)assert(brreg[0].ids[g][j]==newfield[ch_pos[g][j]]>>14);
#endif
    free(bloco);puts("Copa de la Liga: 53 jogos, duas semis nos penaltis, Coquimbo 3-0, vencedor alternativo e nova edicao com dois promovidos.");
}
