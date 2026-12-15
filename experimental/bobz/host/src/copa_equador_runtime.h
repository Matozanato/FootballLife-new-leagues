#include "copa_equador_dados.h"

#define CE_COPA 539u

#define EC26_CAMPEOES 65455u
#define CE_SUPER 540u
#define CE_CLASSIFICATORIA 1563u
#define CE_PREVIA 2587u
#define CE_SERIE_A 3611u

static int ce_ativa(void)
{
    const unsigned char* r=get_rec(CE_SERIE_A);
    return r && *(const uint32_t*)(r+0x80)==437;
}

static int ce_propria(uint16_t r)
{
    return (r==CE_COPA || r==CE_SUPER || r==CE_CLASSIFICATORIA || r==CE_PREVIA || r==CE_SERIE_A) && ce_ativa();
}

static int ce_existe(const uint32_t* campo,unsigned n,uint32_t t)
{
    for (unsigned i=0;i<n;i++) if ((campo[i]>>14)==(t>>14)) return 1;
    return 0;
}

static int ce_serie(uint16_t rid,const uint32_t* origem,unsigned n,uint32_t* copa)
{
    unsigned char* r=get_rec(rid);
    if (!r || rec_count(r)!=n) return 0;
    const uint32_t* t=rec_clubs(r);
    unsigned usados=0;
    for (unsigned i=0;i<n;i++) {
        unsigned j=0;
        while (j<n && t[j]>>14!=origem[i]) j++;
        copa[i]=j<n?canon_club(t[j]):0;
        if (j<n) usados|=1u<<j;
    }
    for (unsigned i=0;i<n;i++) if (!copa[i]) {
        unsigned j=n;
        for (unsigned k=0;k<n;k++) if (!(usados&(1u<<k)) && (j==n || t[k]<t[j])) j=k;
        if (j==n || !(t[j]>>14)) return 0;
        copa[i]=canon_club(t[j]);usados|=1u<<j;
    }
    for (unsigned i=0;i<n;i++) if (!copa[i] || has_club(copa,i,copa[i])) return 0;
    return 1;
}

static uint32_t ce_caiu(const uint32_t* elite,const uint32_t* a,unsigned na,const uint32_t* b,unsigned nb)
{
    for (unsigned i=0;i<28;i++) {
        uint32_t id=canon_club((i<16?ce_elite[i]:ce_b[i-16])<<14);
        if (id>>14 && !ce_existe(elite,16,id) && !ce_existe(a,na,id) && !ce_existe(b,nb,id)) return id;
    }
    return 0;
}

static int ce_campo(int ano,uint32_t* elite,uint32_t* previa)
{
    unsigned b=0;
    uint32_t serie_b[12];
    if (ano==2026) {
        for (unsigned i=0;i<16;i++) elite[i]=canon_club(ce_elite[i]<<14);
        for (unsigned i=0;i<12;i++) serie_b[i]=canon_club(ce_b[i]<<14);
    } else if (!ce_serie(224,ce_elite,16,elite) || !ce_serie(341,ce_b,12,serie_b)) return 0;
    for (unsigned i=0;i<32;i++) {
        if (ce_previos[i]==0) previa[i]=0;
        else if (b<12 && ce_previos[i]==ce_b[b]) previa[i]=serie_b[b++];
        else {
            previa[i]=canon_club(ce_previos[i]<<14);
            if (ce_existe(elite,16,previa[i]) || ce_existe(serie_b,12,previa[i]))
                previa[i]=ce_caiu(elite,serie_b,12,previa,i);
            if (!previa[i]) return 0;
        }
        if (previa[i] && (ce_existe(elite,16,previa[i]) || ce_existe(previa,i,previa[i]))) return 0;
    }
    return b==12;
}

static int ce_fase(uint16_t rid,uint8_t f,int ano,int hoje,uint32_t* campo,unsigned n,
                   const uint16_t d[][2],uint32_t* vence,uint32_t* perde)
{
    unsigned ini=d[0][0],fim=0;
    for (unsigned i=0;i<n;i++) {
        if (d[i][0]<ini) ini=d[i][0];
        unsigned ultima=d[i][1]?d[i][1]:d[i][0];
        if (ultima>fim) fim=ultima;
    }
    chcup_agendar(rid,f,ano,hoje,campo,n,d,ini,fim+8);
    return chcup_edicao(rid,f,ano,n,d[0][1]!=0,vence,perde);
}

static void ce_copa(int ano,int hoje)
{
    if (hoje<82) return;
    uint32_t elite[16],entrada[32],pre[4],v[16],aux[32],fecho[4];
    if (!ce_campo(ano,elite,entrada)) return;
    for (unsigned i=0;i<4;i++) {
        pre[i]=canon_club(ce_pre[i]<<14);
        if (ce_existe(elite,16,pre[i]) || ce_existe(entrada,32,pre[i])) pre[i]=ce_caiu(elite,entrada,32,pre,i);
        if (!pre[i]) return;
    }
    if (!ce_fase(CE_CLASSIFICATORIA,50,ano,hoje,pre,2,ce_d0,v,NULL)) return;
    pre[0]=v[1];pre[1]=v[0];
    if (!ce_fase(CE_CLASSIFICATORIA,51,ano,hoje,pre,1,ce_d1,v,NULL)) return;
    entrada[ce_vaga]=v[0];
    if (!ce_fase(CE_PREVIA,50,ano,hoje,entrada,16,ce_d2,aux+16,NULL)) return;
    memcpy(aux,elite,sizeof elite);
    for (unsigned i=0;i<32;i++) entrada[i]=aux[ce_cruzamentos[i]];
    const uint16_t (*datas[])[2]={ce_d3,ce_d4,ce_d5,ce_d6,ce_d7};
    uint32_t vice,semis[2];
    for(unsigned f=0,j=32;f<5;f++) {
        unsigned n=16u>>f;
        if (!ce_fase(CE_COPA,50+f,ano,hoje,entrada,n,datas[f],v,f==4?&vice:f==3?semis:NULL)) return;
        if (f<4) for (unsigned i=0;i<n;i++) entrada[i]=v[ce_cruzamentos[j++]];
    }
    fecho[0]=v[0]>>14;fecho[1]=vice>>14;
    fecho[2]=semis[0]>>14;fecho[3]=semis[1]>>14;
    chsc_reter(CE_COPA,fecho,4);
}

static int ce_super_campo(int ano,uint32_t* times)
{
    if (ano==2026) {times[0]=140381u<<14;times[1]=141295u<<14;return 1;}
    uint32_t campeao[2],copa[4];
    uint16_t liga=ano==2027?EC26_CAMPEOES:EC27_CHAVE;
    if (fl26_swiss_kept_table(liga,215,campeao,2)==2 && fl26_swiss_kept_table(CE_COPA,215,copa,4)==4) {
        times[0]=copa[0]<<14;
        times[1]=campeao[0]<<14;
        if (same_club(times[0],times[1])) times[0]=copa[1]<<14;
        return times[0]!=0 && times[1]!=0 && !same_club(times[0],times[1]);
    }
    if (ano!=2027) {

        static int dito=-1;
        if (dito!=ano) logf("fl26swiss: Supercopa Ecuador %d -- sem %s de %d retida (campo da Supercopa): edição não criada",
                            ano,fl26_swiss_kept_table(liga,215,campeao,2)==2?"a Copa Ecuador (539)":"o campeão da LigaPro",ano-1);
        dito=ano;
        return 0;
    }
    times[0]=140381u<<14;times[1]=141295u<<14;
    return 1;
}

static uint32_t ce_campeao(uint16_t rid,int ano)
{
    uint32_t t;return chcup_edicao(rid,54,ano,1,0,&t,NULL)?t:0;
}

static void ce_tick(int ano,int hoje)
{
    if (ano<2026 || !ce_ativa()) return;
    if (ano==2026 && hoje>=337) {
        uint32_t tabela[16];uint8_t jogos[16];
        if (fl26_swiss_ec_table(224,ano,tabela,jogos,16)==16) {
            const uint32_t top[]={tabela[0]>>14,tabela[1]>>14};
            chsc_reter(EC26_CAMPEOES,top,2);
        }
    }
    ce_copa(ano,hoje);
    uint32_t t[2],w,l;
    const uint16_t d[][2]={{132,0}};
    if (hoje>=129 && ce_super_campo(ano,t)) {

        t[0]=canon_club(t[0]);t[1]=canon_club(t[1]);
        if (ce_fase(CE_SUPER,54,ano,hoje,t,1,d,&w,&l)) {
            uint32_t final[]={w>>14,l>>14};
            chsc_reter(CE_SUPER,final,2);
        }
    }
}

__declspec(dllexport) int fl26_swiss_copa_ecuador_fechamento(int ano,uint32_t* out,int cap)
{
    if (!ce_ativa() || !out || cap<4 || orc_cal_year()!=ano+1) return 0;
    return fl26_swiss_kept_table(CE_COPA,120,out,4)==4?4:0;
}
