enum { CO_DIMAYOR_ENSAIO=1 };
typedef struct {
    unsigned fonte, ato, ano, origem, casa, fora, rid, fase, mes, dia, prorroga_penaltis;
} co_ato_t;
#include "carga.h"

static unsigned co_jogo_desempate(const co_ato_t* a,unsigned origem,int ano,
                                 unsigned primeiro,unsigned segundo,const unsigned char* ms,unsigned cap)
{
    static const unsigned dias[]={31,28,31,30,31,30,31,31,30,31,30,31};
    if (!a || !ms || a->fonte!=CO_DIMAYOR_ENSAIO || !a->ato || a->origem!=origem ||
        a->ano!=(unsigned)ano || !primeiro || !segundo || primeiro==segundo ||
        !((a->casa==primeiro && a->fora==segundo) || (a->casa==segundo && a->fora==primeiro)) ||
        !a->rid || a->rid>=UINT16_MAX || a->rid==COL_I || a->rid==COL_II ||
        !a->fase || a->fase>UINT8_MAX || !a->mes || a->mes>12 || !a->dia ||
        a->dia>dias[a->mes-1]+(a->mes==2 && ano%4==0 && (ano%100!=0 || ano%400==0)) ||
        a->prorroga_penaltis>1) return 0;
    const unsigned char* jogo=NULL;
    for (unsigned i=0;i<cap;i++) {
        const unsigned char* m=ms+(size_t)i*MATCH_STRIDE;
        if (*(const uint16_t*)m==UINT16_MAX || *(const uint16_t*)(m+4)!=a->rid ||
            m[6]!=a->fase || *(const uint16_t*)(m+8)!=a->ano) continue;
        if (jogo || !(m[7]&0x40) || m[10]!=a->mes || m[11]!=a->dia ||
            (*(const uint32_t*)(m+0x14)>>14)!=a->casa || (*(const uint32_t*)(m+0x18)>>14)!=a->fora)
            return 0;
        jogo=m;
    }
    if (!jogo) return 0;
    int margem=a->prorroga_penaltis ? ko_goals(jogo,0)-ko_goals(jogo,1) : jogo[0x1c]-jogo[0x1f];
    if (!margem && a->prorroga_penaltis) margem=jogo[0x1e]-jogo[0x21];
    return margem>0?a->casa:margem<0?a->fora:0;
}
