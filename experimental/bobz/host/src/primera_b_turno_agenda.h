#ifndef BR_KIND_KO
#define BR_KIND_KO 46u
#endif
#define PB_TURNO_AGENDA
static uint16_t pb_turno_registrando;
#ifdef FL26_PB_TURNO_BANCADA
static int pb_turno_plano(void);
#endif

__declspec(dllexport) int fl26_swiss_pb_turno(const uint32_t* v,int n)
{
  if (!v || n<10 || v[0]!=1 || v[1]<2026 || v[1]>2999 || v[2]!=PB_TURNO_RID ||
      !v[3] || v[3]>=65533 || !v[4] || v[4]>=365 || v[5]<2 || v[5]>=365 ||
      v[6]<3 || v[6]>METRO_MAX || n!=7+(int)v[6] ||
      v[4]+v[5]*(v[6]-2+v[6]%2)>=365) return 0;
  pb_turno_contexto_t a={0};
  a.ano=v[1];a.estadio=v[3];a.inicio=v[4];a.passo=v[5];a.n=v[6];a.simulado=1;
  for (unsigned i=0;i<a.n;i++) {
    if (!v[7+i] || v[7+i]>=0x3ffffu) return 0;
    for (unsigned j=0;j<i;j++) if (a.ordem[j]==v[7+i]) return 0;
    a.ordem[i]=v[7+i];
  }
  if (pb_turno_bancada.ano) {
    const pb_turno_contexto_t* b=&pb_turno_bancada;
    return a.ano==b->ano && a.estadio==b->estadio && a.inicio==b->inicio && a.passo==b->passo &&
           a.n==b->n && !memcmp(a.ordem,b->ordem,a.n*sizeof *a.ordem)?n:0;
  }
  pb_turno_bancada=a;
#ifdef FL26_PB_TURNO_BANCADA
  if (!pb_turno_plano()) { pb_turno_bancada=(pb_turno_contexto_t){0};return 0; }
#endif
  return n;
}

#ifdef FL26_PB_TURNO_BANCADA
static int pb_turno_disponivel(const unsigned char* ms,uint32_t cap,int ano)
{
  const pb_turno_contexto_t* a=&pb_turno_bancada;
  const brgrid_t* grade=NULL;
  for (int i=0;i<brgrid_count;i++) if (brgrid[i].reg==PB_TURNO_RID && brgrid[i].clubs==a->n) grade=brgrid+i;
  if (!grade) return 0;
  uint8_t reservado[METRO_MAX][365]={0};
  for (unsigned i=0;i<grade->count;i++) {
    brgrid_pair_t p=grade->pairs[i];
    unsigned dia=a->inicio+a->passo*p.md;
    for (unsigned d=dia-1;d<=dia+1 && d<365;d++)
      reservado[p.home][d]=reservado[p.away][d]=1;
  }
  for (uint32_t i=0;i<cap;i++) {
    const unsigned char* m=ms+(size_t)i*MATCH_STRIDE;
    if (*(const uint16_t*)m==UINT16_MAX || *(const uint16_t*)(m+8)!=ano) continue;
    unsigned h=*(const uint32_t*)(m+0x14)>>14,v=*(const uint32_t*)(m+0x18)>>14;
    for (unsigned j=0;j<grade->clubs;j++) if (grade->ids[j]==h || grade->ids[j]==v) {
      int dia=pb_descenso_dia(m);
      if (dia<0 || reservado[j][dia]) return 0;
    }
  }
  return 1;
}

static int pb_turno_plano(void)
{
  const pb_turno_contexto_t* a=&pb_turno_bancada;
  unsigned times=a->n+a->n%2;
  uint32_t ordem[METRO_MAX]={0}, grade[4+3*METRO_MAX*(METRO_MAX-1)/2]={
    PB_TURNO_RID,a->n|(a->n%2?BRGRID_TRAILING_BYE:0),times-1,0
  };
  memcpy(ordem,a->ordem,a->n*sizeof *ordem);
  for (unsigned r=1;r<times;r++) {
    for (unsigned j=0;j<times/2;j++) {
      uint32_t h=ordem[j],v=ordem[times-1-j];
      if (!h || !v) continue;
      unsigned i=4+3*grade[3]++;
      grade[i]=r;grade[i+1]=(r+j)&1?h:v;grade[i+2]=(r+j)&1?v:h;
    }
    unsigned ultimo=ordem[times-1];
    memmove(ordem+2,ordem+1,(times-2)*sizeof *ordem);ordem[1]=ultimo;
  }
  return fl26_swiss_brgrid(grade,4+3*grade[3])==(int)grade[3];
}
#endif

static void pb_turno_agendar(int ano,int hoje,int ultima,const br_row_t* grupo,unsigned n,
                              const unsigned char* ms,uint32_t cap)
{
#ifdef FL26_PB_TURNO_BANCADA
  const pb_turno_contexto_t* a=&pb_turno_bancada;
  if (a->simulado!=1 || !a->estadio || a->ano!=(unsigned)ano || a->n!=n ||
      hoje<ultima || hoje>=(int)a->inicio || ultima+2>(int)a->inicio) return;
  uint16_t rid=PB_TURNO_RID;
  unsigned char* rec=get_rec(rid);
  if (!rec || *(const uint16_t*)rec!=rid || *(const uint32_t*)(rec+0x80)!=220 ||
      br_reg_matches(rid,ano,NULL)) return;
  uint32_t assentos[METRO_MAX];
  for (unsigned i=0;i<n;i++) {
    unsigned j=pb_turno_pos(grupo,n,a->ordem[i]);
    if (j==n) return;
    assentos[i]=grupo[j].club;
  }
  if (!pb_turno_plano() || !pb_turno_disponivel(ms,cap,ano)) return;
  *(uint32_t*)(rec+0x30c)=(*(uint32_t*)(rec+0x30c)&~0x7fu)|n;
  *(uint32_t*)(rec+0x308)=(*(uint32_t*)(rec+0x308)&0x1fffffffu)|(1u<<29);
  pb_turno_registrando=rid;
  orc_list(rid,assentos,n);
  br_rodadas_nova_edicao(rid,orc_cal_year(),"primera_b_turno_agenda");
  if (start_stage(0,rid)) {
    struct {uint16_t *b,*e,*c;} args={&rid,&rid+1,&rid+1};
    ((regall_fn)(uintptr_t)(g_base+REGALL_RVA))(0,&args);
    run_flush();
  }
  pb_turno_registrando=0;
#endif
}

__declspec(dllexport) int fl26_swiss_pb_turno_sede(uint32_t id,uint32_t h,uint32_t v)
{
#ifdef FL26_PB_TURNO_BANCADA
  const pb_turno_contexto_t* a=&pb_turno_bancada;
  if (!g_base || !id || (uint16_t)id==UINT16_MAX || !h || !v || h==v || !a->estadio ||
      a->simulado!=1 || a->ano!=(unsigned)orc_cal_year()) return 0;
  const unsigned char* rec=get_rec(PB_TURNO_RID);
  if (!rec || *(const uint16_t*)rec!=PB_TURNO_RID || *(const uint32_t*)(rec+0x80)!=220) return 0;
  uint32_t cap=0;
  const unsigned char* ms=br_matches(&cap);
  for (uint32_t i=0;ms && i<cap;i++) {
    const unsigned char* m=ms+(size_t)i*MATCH_STRIDE;
    if (*(const uint32_t*)m!=id || *(const uint16_t*)(m+4)!=PB_TURNO_RID ||
        *(const uint16_t*)(m+8)!=a->ano || m[6]>=BR_KIND_KO || (m[7]&0x40) ||
        (*(const uint32_t*)(m+0x14)>>14)!=h || (*(const uint32_t*)(m+0x18)>>14)!=v) continue;
    for (int j=0;j<brgrid_count;j++) {
      const brgrid_t* g=brgrid+j;
      if (g->reg!=PB_TURNO_RID || g->clubs!=a->n) continue;
      for (unsigned k=0;k<g->count;k++) {
        brgrid_pair_t p=g->pairs[k];
        if (g->ids[p.home]==h && g->ids[p.away]==v &&
            pb_descenso_dia(m)==(int)(a->inicio+a->passo*p.md)) return (int)a->estadio;
      }
    }
  }
#endif
  return 0;
}
