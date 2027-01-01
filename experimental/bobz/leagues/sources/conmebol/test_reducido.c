/* Replay dirigido do apurador e da redistribuição do Boletim AFA 6824. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
static unsigned char* bancada_reg(uint16_t);
static unsigned char* bancada_rodada(uint16_t,uint32_t);
static unsigned char* bancada_partida(uint16_t);
static unsigned char* bancada_partidas(uint32_t*);
#include "fl26swiss.c"
#include "vencedor_chain.h"

enum { TOTAL=566 };
static unsigned char partidas[TOTAL+1][MATCH_STRIDE], registro[0x314], rodadas[3][0x210];
static unsigned char* bancada_reg(uint16_t reg) { return reg==335 ? registro : NULL; }
static unsigned char* bancada_rodada(uint16_t reg,uint32_t kind) {
    return reg==1359 && kind>=0x33 && kind<=0x35 ? rodadas[kind-0x33] : NULL;
}
static unsigned char* bancada_partida(uint16_t id) { return id && id<=TOTAL ? partidas[id] : NULL; }
static unsigned char* bancada_partidas(uint32_t* cap) { *cap=TOTAL; return partidas[1]; }
static unsigned ler(void) { unsigned v; assert(scanf("%u",&v)==1); return v; }
static void partida(unsigned i,unsigned reg,unsigned ano,uint32_t casa,uint32_t fora,unsigned a,unsigned b) {
    unsigned char* m=partidas[i];
    *(uint32_t*)m=i; *(uint16_t*)(m+4)=reg; *(uint16_t*)(m+8)=ano;
    *(uint32_t*)(m+0x14)=casa; *(uint32_t*)(m+0x18)=fora;
    m[7]=0x40; m[0x1c]=a; m[0x1f]=b;
}

int main(void) {
    unsigned n=ler(), spec[100];
    assert(n<=100);
    for (unsigned i=0;i<n;i++) spec[i]=ler();
    assert(fl26_swiss_brregional(spec,n)==3);
    uint32_t inferiores[24], superiores[18];
    for (unsigned i=0;i<18;i++) superiores[i]=ler()<<14;
    unsigned clubes=ler();
    assert(clubes==22 || clubes==24);
    for (unsigned i=0;i<clubes;i++) inferiores[i]=ler()<<14;
    unsigned regular=clubes*(clubes-1);
    *(uint16_t*)registro=335;
    *(uint32_t*)(registro+0x308)=clubes<<16;
    if (clubes==22) {
        brgrid[0]=(brgrid_t){.reg=335,.clubs=21,.rounds=42};
        brgrid_count=1;
        g_br_cal[0]=(br_league_calendar_t){.reg=335,.count=42};
        g_br_cal[1]=(br_league_calendar_t){.reg=335,.count=38};
        g_br_cal_count=2;
        vec_t datas={0};uint64_t result=0;
        assert(!br_grid_dates(335,&datas,&result));
        brgrid_count=0;g_br_cal_count=0;
    }
    for (unsigned ano=2027;ano<2030;ano++) {
        memset(partidas,0,sizeof partidas);
        memset(rodadas,0,sizeof rodadas);
        brreg_t* regra=brreg;
        regra->year=ano;
        for (unsigned i=0;i<clubes;i++) rec_clubs(registro)[(i+ano)%clubes]=inferiores[i];
        unsigned jogo=0;
        for (unsigned a=0;a<clubes;a++) for (unsigned b=0;b<clubes;b++) if (a!=b) {
            partida(++jogo,335,ano,inferiores[a],inferiores[b],a<b,b<a);
        }
        br_row_t grupos[BRREG_GROUPS][BRREG_GROUP_SIZE], ordem[BRREG_GROUP_SIZE];
        assert(jogo==regular);
        assert(!brreg_tables(regra,ano-1,grupos,ordem));
        partidas[regular][7]=0;
        assert(!brreg_tables(regra,ano,grupos,ordem));
        partidas[regular][7]=0x40;
        memcpy(partidas[TOTAL],partidas[regular],MATCH_STRIDE);
        assert(!brreg_tables(regra,ano,grupos,ordem));
        memset(partidas[TOTAL],0,MATCH_STRIDE);
        partidas[1][0x1c]=0; partidas[1][0x1f]=1;  /* empate na liderança, exige desempate */
        assert(!brreg_tables(regra,ano,grupos,ordem));
        partidas[1][0x1c]=1; partidas[1][0x1f]=0;
        assert(brreg_tables(regra,ano,grupos,ordem));
        for (unsigned i=0;i<clubes;i++) assert(ordem[i].club==inferiores[i]);
        uint32_t vencedores[8]={0}, entradas[8];
        for (unsigned i=0;i<8;i++) entradas[i]=ordem[i+1].club;
        const unsigned esperados[3][8]={{2,9,3,8,4,7,5,6},{3,9,5,7},{5,9}};
        for (unsigned fase=0;fase<3;fase++) {
            brreg_phase_t* f=&regra->phases[fase];
            unsigned char* rd=rodadas[fase];
            rd[0x204]=f->count;
            if (fase) assert(metro_reseed(ordem,vencedores,regra->phases[fase-1].count));
            for (unsigned t=0;t<f->count;t++) {
                unsigned a=esperados[fase][2*t], b=esperados[fase][2*t+1];
                uint32_t melhor=brreg_seed(f->ref[t][0],regra,grupos,ordem,NULL,vencedores,NULL);
                uint32_t pior=brreg_seed(f->ref[t][1],regra,grupos,ordem,NULL,vencedores,NULL);
                assert(melhor==ordem[a-1].club && pior==ordem[b-1].club);
                uint32_t* slot=ko_slot(rd,t);
                slot[0]=pior; slot[1]=melhor; slot[2]=UINT32_MAX; slot[3]=t<<22;
                uint16_t* ids=(uint16_t*)(slot+2);
                partida(++jogo,1359,ano,pior,melhor,0,0); ids[0]=jogo;
                int zebra=(fase==0 && (t==0 || t==2)) || (fase==1 && t==0);
                partida(++jogo,1359,ano,melhor,pior,!zebra,zebra); ids[1]=jogo;
                if (fase==2) {
                    partidas[jogo][0x1c]=partidas[jogo][0x1f]=0;
                    assert(!brreg_results(regra,fase,vencedores,NULL));
                    partidas[jogo][0x1e]=4; partidas[jogo][0x21]=5;
                }
            }
            partidas[jogo][7]=0;
            assert(!brreg_results(regra,fase,vencedores,NULL));
            partidas[jogo][7]=0x40;
            assert(brreg_results(regra,fase,vencedores,NULL));
        }
        assert(jogo==regular+14 && vencedores[0]==ordem[8].club);
        char motivo[200];
        assert(poff_decide(partidas[1],jogo,1359,entradas,8,motivo,sizeof motivo)==vencedores[0]);
        partidas[jogo][0x1e]=6; /* mesmo ano/mesmas chaves, final diferente */
        assert(brreg_results(regra,2,vencedores,NULL) && vencedores[0]==ordem[4].club);
        assert(poff_decide(partidas[1],jogo,1359,entradas,8,motivo,sizeof motivo)==vencedores[0]);
        partidas[jogo][0x1e]=4;
        assert(brreg_results(regra,2,vencedores,NULL) && vencedores[0]==ordem[8].club);
        /* Renovação dos participantes do ensaio seguinte, com campeão e vencedor do Reducido. */
        uint32_t primeiro=superiores[16], segundo=superiores[17];
        superiores[16]=inferiores[0]; superiores[17]=vencedores[0];
        inferiores[0]=primeiro; inferiores[8]=segundo;
        for (unsigned i=0;i<clubes;i++) for(int j=0;j<18;j++) assert(!same_club(inferiores[i],superiores[j]));
        printf("%u: %u+14 jogos, semifinais 3x9/5x7, final 5x9, acesso %u/%u\n",
               ano,regular,superiores[16]>>14,superiores[17]>>14);
    }
    return 0;
}
