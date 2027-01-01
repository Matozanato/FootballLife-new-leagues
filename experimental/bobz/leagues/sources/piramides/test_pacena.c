/* Replay da edição boliviana sobre os leitores esportivos da candidata. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#ifdef NDEBUG
#error O replay precisa de assercoes ativas
#endif
static unsigned char* bancada_reg(uint16_t);
static unsigned char* bancada_rodada(uint16_t,uint32_t);
static unsigned char* bancada_partida(uint16_t);
static unsigned char* bancada_partidas(uint32_t*);
static int calendario_bancada(uint16_t,uint8_t,uint32_t*,unsigned,int,int);
static unsigned char* bloco_bancada;
static int dia_bancada, datas[79];
#include "fl26swiss.c"

static unsigned char partidas[79][MATCH_STRIDE], rodadas[3][0x210], registro[0x314], reg_final[0x314];
static unsigned etapa[79];
static unsigned agendadas;
static unsigned char* bancada_reg(uint16_t r) { return r==538 ? registro : r==4096 ? reg_final : NULL; }
static unsigned char* bancada_rodada(uint16_t r,uint32_t kind) {
    return r==4096 && kind>=0x33 && kind<=0x35 ? rodadas[kind-0x33] : NULL;
}
static unsigned char* bancada_partida(uint16_t id) {return id>=1 && id<=78 ? partidas[id] : NULL;}
static unsigned char* bancada_partidas(uint32_t* size) {*size=78;return partidas[1];}
static uint32_t ler(void) {unsigned x;assert(scanf("%u",&x)==1);return x;}
static void ler_vetor(uint32_t* v,unsigned n){for(unsigned i=0;i<n;i++)v[i]=ler();}

/* Recebe o campo e os mandos calculados pelo tick da temporada. O calendário
   de bancada vincula os 14 jogos às súmulas correspondentes para a releitura. */
static int calendario_bancada(uint16_t reg,uint8_t kind,uint32_t* campo,unsigned pares,int ida,int volta)
{
    assert(reg==4096 && kind==0x33+agendadas && agendadas<3 && dia_bancada==ida && volta>ida);
    unsigned f=agendadas++;
    unsigned char* rd=rodadas[f];
    rd[0x204]=pares;
    for(unsigned t=0;t<pares;t++) {
        uint32_t a=campo[2*t], b=campo[2*t+1];
        uint32_t* slot=ko_slot(rd,t);slot[0]=a;slot[1]=b;slot[2]=UINT32_MAX;slot[3]=t<<22;
        uint16_t* pernas=(uint16_t*)(slot+2);
        for(unsigned i=65;i<=78;i++) {
            const unsigned char* m=partidas[i];
            uint32_t home=*(const uint32_t*)(m+0x14), away=*(const uint32_t*)(m+0x18);
            if(etapa[i]==9+f*2 && home==a && away==b)pernas[0]=i;
            if(etapa[i]==10+f*2 && home==b && away==a)pernas[1]=i;
        }
        assert(pernas[0]!=0xffff && pernas[1]!=0xffff);
    }
    return 1;
}

int main(void) {
    uint32_t grade[196],chave[51],ordem[16],vencem[8]={0};
    ler_vetor(grade,196);ler_vetor(chave,51);
    assert(fl26_swiss_brgrid(grade,196)==64);
    assert(fl26_swiss_brregional(chave,51)==3);
    assert(fl26_swiss_brregional_blocks_legacy(4096,2026));
    brreg_t* regra=&brreg[0];
    *(uint16_t*)registro=538;
    *(uint32_t*)(registro+0x308)=16u<<16;
    for(unsigned i=0;i<16;i++)rec_clubs(registro)[15-i]=regra->ids[i/4][i%4]<<14;
    for(unsigned i=1;i<=78;i++) {
        etapa[i]=ler();datas[i]=ler();
        unsigned char* m=partidas[i];
        *(uint32_t*)m=i;
        *(uint16_t*)(m+4)=i<=64?538:4096;
        *(uint16_t*)(m+8)=2026;
        *(uint32_t*)(m+0x14)=ler()<<14; *(uint32_t*)(m+0x18)=ler()<<14;
        m[0x1c]=ler(); m[0x1f]=ler();
        if(i<=64)m[7]|=0x40;
    }
    br_row_t grupos[BRREG_GROUPS][BRREG_GROUP_SIZE], geral[BRREG_GROUP_SIZE];
    assert(brreg_tables(regra,2026,grupos,geral)==16);
    for(unsigned g=0;g<4;g++) for(unsigned j=0;j<4;j++)assert(grupos[g][j].played==8);
    bloco_bancada=calloc((size_t)TODAY_OFF+16,1);assert(bloco_bancada);
    *(uint16_t*)(bloco_bancada+TODAY_OFF+8)=2026;g_base=1;g_tramp_setcl=(unsigned char*)1;
    for(unsigned f=0;f<3;f++) {
        brreg_phase_t* fase=&regra->phases[f];
        dia_bancada=fase->first;
        if (!f) {
            partidas[64][7]&=~0x40;
            brreg_tick();assert(!agendadas);
            partidas[64][7]|=0x40;
        }
        brreg_tick();
        if(agendadas!=f+1) {
            int jogados;
            int num=br_reg_matches(regra->league,2026,&jogados);
            fprintf(stderr,"Fase %u, data %d/%d, ano %d, partida %d/%d, ativos %u, quadro %d, origin %u, seed %u\n",
                f,dia_bancada,regra->first,orc_cal_year(),jogados,num,regra->active,brreg_tables(regra,2026,grupos,geral),
                regra->league,brreg_seed(fase->ref[0][0],regra,grupos,geral,NULL,vencem,NULL));
            return 2;
        }
        assert(!brreg_results(regra,f,vencem,NULL));
        for(unsigned i=65;i<=78;i++)if(etapa[i]==9+2*f || etapa[i]==10+2*f)partidas[i][7]|=0x40;
        assert(brreg_results(regra,f,vencem,NULL));
    }
    assert(fl26_swiss_brstate_order(538,2026,ordem,16)==16 && ordem[0]==73387 && ordem[1]==73395);
    dia_bancada=datas[78];
    assert(fl26_swiss_cup_winner(538)>>14==73387 && fl26_swiss_cup_winner(4096)>>14==73387);
    partidas[78][0x1c]=5;
    assert(fl26_swiss_cup_winner(538)>>14==73395);
    assert(fl26_swiss_brstate_order(538,2026,ordem,16)==16 && ordem[0]==73395 && ordem[1]==73387);
    partidas[78][7]&=~0x40;
    assert(!fl26_swiss_brstate_order(538,2026,ordem,16));
    assert(!fl26_swiss_cup_winner(538));
    unsigned slots[16];uint32_t* lista=rec_clubs(registro);
    uint32_t saiu=lista[0];lista[0]=75088u<<14;
    assert(brgrid_slots(&brgrid[0],lista,slots));
    unsigned novos=0, antigos=0;
    for(unsigned k=0;k<16;k++){novos+=(lista[slots[k]]>>14)==75088;antigos+=lista[slots[k]]==saiu;}
    assert(novos==1 && antigos==0);
    free(bloco_bancada);
    puts("78 partidas, quartas, semis, final, vencedor alternativo e encaixe de um promovido.");
    return 0;
}

