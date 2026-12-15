#define SRU_CID 879
#define SRU_ABERTURA 64091
#define SRU_CHAVE 64092
#define SRU_ESTADO 65427
#define SRU_SEMIS 65428
#define SRU_ANO 2026
#define SRU_IDA 325
#define SRU_FECHAMENTO 332

static uint32_t sru_complementares[2];
static const sro_fase sru_pontos_abertura={.kind=50,.n=16,.so_pontos=1};
static const sro_fase sru_pontos_dezoito={.kind=51,.n=9,.so_pontos=1};
static const sro_fase sru_pontos_semifinal={.kind=52,.n=2,.so_pontos=1};

__declspec(dllexport) int fl26_swiss_sr_ufi(const uint32_t* v,int n)
{
  if (!v || n!=4 || v[0]!=SRU_ANO || v[1]!=1 || v[2]==v[3] ||
      !sr_mesma_federacao(v[2],SRU_CID) || !sr_mesma_federacao(v[3],SRU_CID)) return 0;
  sru_complementares[0]=v[2];
  sru_complementares[1]=v[3];
  return n;
}

static int sru_abertura_ativa(void)
{
  return sr_fases[1].ativo || sru_complementares[0];
}

static const sro_fase* sru_fase_projetada(uint16_t rid,unsigned tipo,int ano)
{
  if (ano==SRU_ANO && rid==SRU_ABERTURA && tipo==50)
    return sru_abertura_ativa()?&sru_pontos_abertura:NULL;
  if (!sru_complementares[0]) return NULL;
  if (ano==SRU_ANO && rid==SRU_CHAVE && tipo==51) return &sru_pontos_dezoito;
  if (ano==SRU_ANO+1 && rid==SRU_CHAVE && tipo==52) return &sru_pontos_semifinal;
  return NULL;
}

static int sru_duelos(uint16_t rid,const sro_fase* f,int ano,uint32_t* vence,uint32_t* perde)
{
  uint32_t pernas[2];
  if (!br_round_legs(rid,f->kind,ano,f->n,pernas) || !br_all_legs(pernas,f->n,1)) return 0;
  unsigned char* round=ko_round(rid,f->kind);
  if (ko_slots(round)!=f->n) return 0;
  for (unsigned i=0;i<f->n;i++) {
    const uint32_t* slot=ko_slot(round,i);
    unsigned ordem=(slot[3]>>22)&31;
    const uint16_t* ids=(const uint16_t*)(slot+2);
    const unsigned char *a=ko_slot_match(round,i,0),*b=ko_slot_match(round,i,1);
    if (!a || !b || ordem>=f->n || !(a[7]&0x40) || !(b[7]&0x40) ||
        !same_club(*(const uint32_t*)(a+0x14),slot[0]) || !same_club(*(const uint32_t*)(a+0x18),slot[1]) ||
        !same_club(*(const uint32_t*)(b+0x14),slot[1]) || !same_club(*(const uint32_t*)(b+0x18),slot[0]) ||
        !sr_mesma_federacao(slot[0]>>14,SRU_CID) || !sr_mesma_federacao(slot[1]>>14,SRU_CID)) return 0;
    br_row_t fora;
    if (!sro_resultado(f,a,b,vence+ordem,&fora)) return 0;
    if (perde) perde[ordem]=fora.club;
  }
  return 1;
}

static int sru_validar_campo(const uint32_t* campo,unsigned n)
{
  for (unsigned i=0;i<n;i++)
    if (!sr_mesma_federacao(campo[i]>>14,SRU_CID) || has_club(campo,i,campo[i])) return 0;
  return 1;
}

static int sru_ler_estado(uint16_t id,uint32_t* campo,unsigned n)
{
  final_t* f=final_of(id);
  if (!f || f->n!=n+3 || f->club[0]!=SRU_ANO || f->club[1]!=sru_complementares[0] ||
      f->club[2]!=sru_complementares[1]) return 0;
  for (unsigned i=0;i<n;i++) campo[i]=canon_club(f->club[i+3]<<14);
  return sru_validar_campo(campo,n);
}

static void sru_reter_estado(uint16_t id,const uint32_t* campo,unsigned n)
{
  uint32_t valores[3+18]={SRU_ANO,sru_complementares[0],sru_complementares[1]};
  for (unsigned i=0;i<n;i++) valores[i+3]=campo[i]>>14;
  chsc_reter(id,valores,n+3);
}

static int sru_dezoito(uint32_t* campo)
{
  if (!sru_complementares[0]) return 0;
  if (sru_ler_estado(SRU_ESTADO,campo,18)) return 1;
  uint32_t fora[16];
  if (!sru_duelos(SRU_ABERTURA,&sru_pontos_abertura,SRU_ANO,campo,fora)) return 0;
  for (unsigned i=0;i<2;i++) {
    campo[16+i]=canon_club(sru_complementares[i]<<14);
    if (!has_club(fora,16,campo[16+i])) return 0;
  }
  if (!sru_validar_campo(campo,18)) return 0;
  sru_reter_estado(SRU_ESTADO,campo,18);
  return 1;
}

static int sru_proprio(uint16_t rid,int ano)
{
  if (rid==SRU_ABERTURA && ano==SRU_ANO) return sru_abertura_ativa();
  return sru_complementares[0] && rid==SRU_CHAVE && (ano==SRU_ANO || ano==SRU_ANO+1);
}

static const unsigned char* sru_final_unica(const unsigned char* m,int ano)
{
  if (!sru_complementares[0] || ano!=SRU_ANO+1 || !m || *(const uint16_t*)(m+8)!=ano) return NULL;
  uint32_t regra=*(const uint32_t*)(m+4);
  if ((regra&0x3fffffff)!=(SRU_CHAVE|(54u<<16)|(2u<<28))) return NULL;
  unsigned char* rodada=ko_round(SRU_CHAVE,54);
  if (ko_slots(rodada)!=1) return NULL;
  const uint32_t* slot=ko_slot(rodada,0);
  const uint16_t* ids=(const uint16_t*)(slot+2);
  if (ko_slot_match(rodada,0,0)!=m || ids[1]!=0xffff || !sru_validar_campo(slot,2) ||
      !same_club(*(const uint32_t*)(m+0x14),slot[0]) || !same_club(*(const uint32_t*)(m+0x18),slot[1])) return NULL;
  return m;
}

static uint32_t sru_campea(int ano)
{
  if (!sru_complementares[0] || ano!=SRU_ANO+1) return 0;
  unsigned char* rodada=ko_round(SRU_CHAVE,54);
  if (ko_slots(rodada)!=1) return 0;
  const uint32_t* slot=ko_slot(rodada,0);
  const unsigned char* m=sru_final_unica(ko_slot_match(rodada,0,0),ano);
  if (!m || !(m[7]&0x40)) return 0;
  int dif=m[0x1c]-m[0x1f];
  if (!dif) dif=m[0x1e]-m[0x21];
  return dif?canon_club(slot[dif<0]):0;
}

static int sru_final_em_jogo(uint16_t id)
{
  if (!sru_complementares[0] || !id || id==0xffff) return 0;
  const unsigned char* m=sru_final_unica(ko_match(id),orc_cal_year());
  return m && !(m[7]&0x40);
}

static void sru_agendar(uint8_t tipo,int ano,int hoje,uint32_t* clubes,unsigned n,uint16_t ida,uint16_t volta)
{
  uint16_t datas[9][2];
  for (unsigned i=0;i<n;i++) { datas[i][0]=ida; datas[i][1]=volta; }
  chcup_agendar(SRU_CHAVE,tipo,ano,hoje,clubes,n,datas,ida,volta?volta:ida);
}

static int sru_melhor(const br_row_t* a,const br_row_t* b)
{
  if (a->pts!=b->pts) return a->pts>b->pts;
  if (a->gd!=b->gd) return a->gd>b->gd;
  return a->gf>b->gf;
}

static int sru_triangulares(int ano,int hoje,const uint32_t* nove)
{
  const uint8_t tipos[]={33,34,35};
  const uint16_t datas[]={353,356,360};
  const uint8_t indices[][2]={{0,1},{0,2},{1,2}};
  for (unsigned i=0;i<3;i++) {
    uint32_t pares[6];
    for (unsigned g=0;g<3;g++) {
      pares[2*g]=nove[g+3*indices[i][0]];
      pares[2*g+1]=nove[g+3*indices[i][1]];
    }
    sru_agendar(tipos[i],ano,hoje,pares,3,datas[i],0);
  }
  if (hoje<datas[2]) return 0;
  const uint16_t rid=SRU_CHAVE;
  uint32_t semis[4];
  br_row_t melhor_vice={0};
  for (unsigned g=0;g<3;g++) {
    br_row_t t[3]={{.club=nove[g]},{.club=nove[g+3]},{.club=nove[g+6]}};
    br_count(t,3,&rid,1,ano,rid,tipos,3,1);
    for (unsigned i=0;i<3;i++) if (t[i].played!=2) return 0;
    for (unsigned i=1;i<3;i++) for (unsigned j=i;j && sru_melhor(t+j,t+j-1);j--) {
      br_row_t tmp=t[j]; t[j]=t[j-1]; t[j-1]=tmp;
    }
    semis[g]=t[0].club;
    if (!g || sru_melhor(t+1,&melhor_vice)) melhor_vice=t[1];
  }
  semis[3]=melhor_vice.club;
  if (!sru_validar_campo(semis,4)) return 0;
  sru_reter_estado(SRU_SEMIS,semis,4);
  return 1;
}

static void sru_tick(void* bloco,int ano,int hoje)
{
  if (!sru_complementares[0] || hoje<0 || (ano!=SRU_ANO && ano!=SRU_ANO+1) ||
      (ano==SRU_ANO && hoje<SRU_IDA-3) || (ano==SRU_ANO+1 && hoje>16)) return;
  const sr_fase* abertura=sr_fases+1;
  unsigned char* reg=get_rec(SRU_ABERTURA),*chave=get_rec(SRU_CHAVE);
  uint32_t times[32];
  if (!reg || !chave || *(const uint32_t*)(reg+0x80)!=SRU_CID || *(const uint32_t*)(chave+0x80)!=SRU_CID ||
      abertura->n!=16 || !sr_convocacoes(bloco,abertura->mandos,32,SRU_ANO,ano==SRU_ANO && hoje<=SRU_IDA,times)) return;
  if (ano==SRU_ANO+1) {
    uint32_t ch[4],final[2];
    if (!sru_ler_estado(SRU_SEMIS,ch,4)) return;
    uint32_t semis[]={ch[0],ch[3],ch[1],ch[2]};
    sru_agendar(52,ano,hoje,semis,2,2,9);
    if (sru_duelos(SRU_CHAVE,&sru_pontos_semifinal,ano,final,NULL)) sru_agendar(54,ano,hoje,final,1,16,0);
    return;
  }
  if (!abertura->ativo)
    chcup_agendar(SRU_ABERTURA,50,ano,hoje,times,16,abertura->datas,SRU_IDA,SRU_FECHAMENTO);
  if (hoje<SRU_FECHAMENTO) return;
  uint32_t campo[18],pares[18],nove[9];
  if (!sru_dezoito(campo)) return;
  for (unsigned i=0;i<9;i++) {
    pares[2*i]=campo[i];
    pares[2*i+1]=campo[17-i];
  }
  sru_agendar(51,ano,hoje,pares,9,339,346);
  if (sru_duelos(SRU_CHAVE,&sru_pontos_dezoito,ano,nove,NULL)) sru_triangulares(ano,hoje,nove);
}
