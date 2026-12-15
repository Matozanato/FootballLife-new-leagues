enum { PAIS_INVALIDO=-1, PAIS_PENDENTE=0, PAIS_CASA=1, PAIS_FORA=2 };

static int pais_dono(uint16_t rid,uint16_t cid)
{
  const unsigned char* rec=get_rec(rid);
  return rec && *(const uint32_t*)(rec+0x80)==cid;
}

static int pais_serie(const unsigned char* ida,const unsigned char* volta,int duas,int so_pontos)
{
  if (!ida || !(ida[7]&0x40) || (duas && (!volta || !(volta[7]&0x40)))) return PAIS_PENDENTE;
  int a=ida[0x1c]-ida[0x1f];
  int b=duas ? volta[0x1f]-volta[0x1c] : 0;
  int pontos=((a>0)-(a<0))+((b>0)-(b<0));
  int saldo=so_pontos?0:a+b;
  const unsigned char* fim=duas?volta:ida;
  if (duas && (ida[0x1e] || ida[0x21])) return PAIS_INVALIDO;
  int penal=fim[0x1e]-fim[0x21];
  if (pontos || saldo) {
    if (fim[0x1e] || fim[0x21]) return PAIS_INVALIDO;
    return (pontos?pontos:saldo)>0?PAIS_CASA:PAIS_FORA;
  }

  if (!penal) penal=fim[0x1d]-fim[0x20];
  if (!penal) return PAIS_PENDENTE;
  return (duas?-penal:penal)>0?PAIS_CASA:PAIS_FORA;
}

typedef struct {int pts,sg,gf,fora;} pais_linha;

static unsigned pais_melhores(pais_linha tabela[3],unsigned mask,int pontos,int demais)
{
  unsigned melhores=0; int maior[4]={0};
  for (unsigned i=0;i<3;i++) if (mask&(1u<<i)) {
    pais_linha x=tabela[i];
    int v[4]={pontos?x.pts:0,demais?x.sg:0,demais?x.gf:0,demais?x.fora:0};
    int sinal=0;
    for (unsigned j=0;j<4 && !sinal;j++) sinal=(v[j]>maior[j])-(v[j]<maior[j]);
    if (sinal>0 || !melhores) {memcpy(maior,v,sizeof maior); melhores=1u<<i;}
    else if (!sinal) melhores|=1u<<i;
  }
  return melhores;
}

static void pais_somar(pais_linha out[3],int placares[3][3][2],unsigned mask)
{
  for (int a=0;a<3;a++) for (int b=0;b<3;b++) {
    if (a==b || !(mask&(1u<<a)) || !(mask&(1u<<b))) continue;
    int x=placares[a][b][0],y=placares[a][b][1];
    out[a].pts+=x>y?3:x==y; out[b].pts+=y>x?3:y==x;
    out[a].sg+=x-y; out[b].sg+=y-x;
    out[a].gf+=x; out[b].gf+=y; out[b].fora+=y;
  }
}

static uint32_t pais_grupo(uint16_t rid,uint16_t cid,int ano,const uint32_t campo[3])
{
  if (ano!=orc_cal_year() || !pais_dono(rid,cid)) return 0;
  uint32_t cap=0;
  const unsigned char* base=br_matches(&cap);
  int placares[3][3][2]={0};
  unsigned vistos=0;
  for (uint32_t i=0;base && i<cap;i++) {
    const unsigned char* m=base+i*MATCH_STRIDE;
    if (*(const uint16_t*)m==0xffff || *(const uint16_t*)(m+4)!=rid || *(const uint16_t*)(m+8)!=ano) continue;
    if (!(m[7]&0x40)) return 0;
    unsigned pos[2]={3,3};
    for (unsigned c=0;c<3;c++) for (unsigned l=0;l<2;l++) {
      if (same_club(campo[c],*(const uint32_t*)(m+0x14+4*l))) pos[l]=c;
    }
    unsigned a=pos[0],b=pos[1];
    if (a>=3 || b>=3 || a==b || vistos&(1u<<(3*a+b))) return 0;
    vistos|=1u<<(3*a+b);
    placares[a][b][0]=m[0x1c]; placares[a][b][1]=m[0x1f];
  }
  if (vistos!=0xee) return 0;
  pais_linha geral[3]={0};
  pais_somar(geral,placares,7);
  unsigned mask=pais_melhores(geral,7,1,0);
  while (mask&(mask-1)) {
    pais_linha direto[3]={0};
    pais_somar(direto,placares,mask);
    unsigned reduz=pais_melhores(direto,mask,1,1);
    if (reduz==mask) {mask=pais_melhores(geral,mask,0,1); break;}
    mask=reduz;
  }
  if (!mask || mask&(mask-1)) return 0;
  return campo[mask==1?0:mask==2?1:2];
}

typedef struct {
  uint16_t dia[2];
  uint8_t kind,duas,so_pontos;
} pais_fase;

static uint32_t pais_etapa(uint16_t rid,uint16_t cid,int ano,int hoje,const pais_fase* f,uint32_t casa,uint32_t fora)
{
  if (ano!=orc_cal_year() || !pais_dono(rid,cid) || !casa || !fora || same_club(casa,fora) ||
      !f->dia[0] || f->dia[0]>=365 || f->duas>1 || f->so_pontos>1 || f->kind<33 || f->kind>54 ||
      (f->duas && (f->dia[1]<=f->dia[0] || f->dia[1]>=365)) || (!f->duas && f->dia[1]) ||
      hoje<f->dia[0]-3) return 0;
  uint32_t campo[2]={casa,fora};
  uint32_t pernas[2];
  br_new_edition(rid,&f->kind,1,ano,"Copa País");
  if (!br_round_legs(rid,f->kind,ano,1,pernas)) return 0;
  unsigned char* rnd=ko_round(rid,f->kind);
  const uint32_t* slot=ko_slots(rnd)==1?ko_slot(rnd,0):NULL;
  const uint16_t* ids=slot?(const uint16_t*)(slot+2):NULL;
  const unsigned char* m[2]={NULL,NULL};
  for (unsigned i=0;i<2;i++) if (pernas[i]) {
    if (!ids || (i && !f->duas)) return 0;
    m[i]=ko_slot_match(rnd,0,i);
    if (!m[i] || !same_club(*(const uint32_t*)(m[i]+0x14),campo[i]) ||
        !same_club(*(const uint32_t*)(m[i]+0x18),campo[1-i])) return 0;
  }
  if (!br_all_legs(pernas,1,f->duas)) {
    unsigned limite=f->dia[f->duas]+6;
    if ((unsigned)hoje>limite) return 0;
    orc_list(rid,campo,2);
    brreg_schedule_dates(rid,f->kind,campo,1,ano,hoje,f->dia[0],f->dia[1],
                         (int)limite,"Copa País",NULL);
    return 0;
  }
  int status=pais_serie(m[0],m[1],f->duas,f->so_pontos);
  return status>0?campo[status-1]:0;
}
