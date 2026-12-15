#define EC27_PERMANENCIA 1248u
#define EC27_CHAVE 2272u

static int ec27_ativo(int ano)
{
    const unsigned char* r=get_rec(EC27_CHAVE);
    return ano>=2027 && r && *(const uint32_t*)(r+0x80)==227;
}

static unsigned ec27_dia(uint16_t rid,int ano,unsigned rod,unsigned nominal)
{
    if (rid!=224 || rod>=30 || !ec27_ativo(ano)) return nominal;
    static const uint16_t dias[]={28,31,37,44,51,58,65,72,79,86,93,100,107,114,121,
                                  184,191,198,205,212,219,226,233,240,247,254,261,268,275,282};
    return dias[rod];
}

static int ec27_tabela(int ano,br_row_t* linhas)
{
    unsigned char* r=get_rec(224);
    int jogados=0;
    if (!r || rec_count(r)!=16 || br_reg_matches(224,ano,&jogados)!=240 || jogados!=240) return 0;
    for (unsigned i=0;i<16;i++) linhas[i]=(br_row_t){.club=rec_clubs(r)[i],.pos=i};
    return ec_ordem(linhas,16,224,0,ano)==16;
}

static int ec27_ordem(int ano,uint32_t* out,uint8_t* played,int cap)
{
    if (!out || !played || cap<16) return 0;
    br_row_t rows[16];
    uint32_t permanencia[4];
    if (!ec27_tabela(ano,rows) || fl26_swiss_brstate_pool_order(EC27_PERMANENCIA,ano,permanencia,4)!=4) return 0;
    for (unsigned i=0;i<16;i++) {
        if (i<12) out[i]=rows[i].club;
        else {
            unsigned j=12;
            while (j<16 && rows[j].club>>14!=permanencia[i-12]) j++;
            if (j==16) return 0;
            out[i]=rows[j].club;
        }
        played[i]=30;
    }
    return 16;
}

static unsigned ec27_seed(const br_row_t* tab,uint32_t t)
{
    unsigned i=0;while (i<16 && !same_club(tab[i].club,t)) i++;
    return i;
}

static int ec27_vantagem(int ano,unsigned fase,unsigned n,const br_row_t* tab,uint32_t* vencedores)
{
    unsigned char* r=ko_round(EC27_CHAVE,51+fase);
    if (!orc_fresh(EC27_CHAVE,r,ano) || ko_slots(r)!=(int)n) return 0;
    unsigned usados=0;
    for (unsigned i=0;i<n;i++) {
        const uint32_t* t=ko_slot(r,i);
        unsigned p=(t[3]>>22)&31;
        if (p>=n || (usados&(1u<<p))) return 0;
        usados|=1u<<p;
        const uint16_t* ids=(const uint16_t*)(t+2);
        const unsigned char* a=ko_slot_match(r,i,0),*b=fase?ko_slot_match(r,i,1):NULL;
        if (!a || !(a[7]&0x40) || (fase && (!b || !(b[7]&0x40)))) return 0;
        int dif=a[0x1c]-a[0x1f]+(b?b[0x1f]-b[0x1c]:0);
        unsigned pos=ec27_seed(tab,t[0]),op=ec27_seed(tab,t[1]);
        if (pos>=12 || op>=12) return 0;
        uint32_t campo;
        if (!dif && brreg_em_campo(b?b:a) && brreg_score_winner(t,&campo)) {
            vencedores[p]=same_club(campo,t[0])?t[0]:t[1];
            continue;
        }
        vencedores[p]=dif>0 || (!dif && pos<op)?t[0]:t[1];
    }
    return 1;
}

static int ec27_rodada(int ano,int hoje,unsigned f,const br_row_t* tab,uint32_t* campo,
                       uint32_t* w,uint32_t* l)
{
    static const uint16_t dias[][2]={{292,0},{299,306},{313,320},{327,334}};
    unsigned n=f<=1?4:4u>>(f-1);
    uint16_t d[4][2];
    for (unsigned i=0;i<n;i++) {
        d[i][0]=dias[f][0];d[i][1]=dias[f][1];
        if (f && ec27_seed(tab,campo[2*i])<ec27_seed(tab,campo[2*i+1])) {
            uint32_t t=campo[2*i];campo[2*i]=campo[2*i+1];campo[2*i+1]=t;
        }
    }
    chcup_agendar(EC27_CHAVE,51+f,ano,hoje,campo,n,d,d[0][0],(d[0][1]?d[0][1]:d[0][0])+6);
    if (f<=1) return ec27_vantagem(ano,f,n,tab,w);
    return chcup_edicao(EC27_CHAVE,51+f,ano,n,1,w,l);
}

static void ec27_tick(int ano,int hoje)
{
    if (hoje<289 || !ec27_ativo(ano)) return;
    br_row_t tab[16];
    if (!ec27_tabela(ano,tab)) return;
    uint32_t duplas[8],gap[4],ganha[4],perde[2];
    for (unsigned i=0;i<4;i++) {duplas[2*i]=tab[i+4].club;duplas[2*i+1]=tab[11-i].club;}
    if (!ec27_rodada(ano,hoje,0,tab,duplas,gap,NULL)) return;
    for (unsigned i=0;i<4;i++) {duplas[2*i]=tab[i].club;duplas[2*i+1]=gap[3-i];}
    if (!ec27_rodada(ano,hoje,1,tab,duplas,ganha,NULL)) return;
    duplas[0]=ganha[0];duplas[1]=ganha[3];duplas[2]=ganha[1];duplas[3]=ganha[2];
    if (!ec27_rodada(ano,hoje,2,tab,duplas,gap,perde) ||
        !ec27_rodada(ano,hoje,3,tab,gap,ganha,perde)) return;
    uint32_t fecho[18]={ganha[0]>>14,perde[0]>>14};
    for (unsigned i=0;i<16;i++) fecho[i+2]=tab[i].club>>14;
    chsc_reter(EC27_CHAVE,fecho,18);
}

static uint32_t ec27_campeao(int ano)
{
    uint32_t t;return chcup_edicao(EC27_CHAVE,54,ano,1,1,&t,NULL)?t:0;
}

__declspec(dllexport) int fl26_swiss_ec27_fechamento(int ano,uint32_t* out,int cap)
{
    if (!ec27_ativo(ano) || !out || cap<18 || orc_cal_year()!=ano+1) return 0;
    return fl26_swiss_kept_table(EC27_CHAVE,120,out,18)==18?18:0;
}
