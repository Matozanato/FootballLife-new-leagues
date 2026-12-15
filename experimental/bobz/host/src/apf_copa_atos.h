typedef struct {
  uint16_t ano,rid,dia;
  uint8_t mandante,visitante;
  uint32_t casa,fora;
} apf_wo_t;
static apf_wo_t apf_wo[24];
static unsigned apf_wo_n;

__declspec(dllexport) int fl26_swiss_apf_copa_wo(const uint32_t* v,int n)
{
  if (!v || n!=7 || v[0]<2026 || v[0]>2999 || (v[1]!=4637 && v[1]!=5661) ||
      !v[2] || v[2]>=0x3ffffu || !v[3] || v[3]>=0x3ffffu || v[2]==v[3] ||
      v[4]>127 || v[5]>127 || abs((int)v[4]-(int)v[5])<3 ||
      v[6]<(v[1]==4637?152u:158u) || v[6]>=365) return 0;
  apf_wo_t a={.ano=v[0],.rid=v[1],.casa=v[2],.fora=v[3],
              .mandante=v[4],.visitante=v[5],.dia=v[6]};
  for (unsigned i=0;i<apf_wo_n;i++) {
    const apf_wo_t* r=apf_wo+i;
    if (r->ano!=a.ano || r->rid!=a.rid) continue;
    if (r->casa==a.fora && r->fora==a.casa) return 0;
    if (r->casa==a.casa && r->fora==a.fora)
      return r->mandante==a.mandante && r->visitante==a.visitante && r->dia==a.dia?n:0;
  }
  if (apf_wo_n==sizeof apf_wo/sizeof *apf_wo) return 0;
  apf_wo[apf_wo_n++]=a;
  return n;
}

static int apf_copa_tri_atos(uint16_t rid,int ano,int dia,br_row_t t[3])
{
  unsigned natos=0;
  for (unsigned i=0;i<apf_wo_n;i++)
    natos+=apf_wo[i].ano==ano && apf_wo[i].rid==rid && apf_wo[i].dia<=dia;
  if (!natos) return -1;
  unsigned char jogos[3][MATCH_STRIDE];
  unsigned cap=0,n=0,pares=0;
  const unsigned char* mt=br_matches(&cap);
  for (unsigned k=0;mt && k<cap;k++) {
    const unsigned char* m=mt+(size_t)k*MATCH_STRIDE;
    if (*(const uint16_t*)m==UINT16_MAX || *(const uint16_t*)(m+4)!=rid ||
        *(const uint16_t*)(m+8)!=ano) continue;
    uint32_t casa=*(const uint32_t*)(m+0x14)>>14,fora=*(const uint32_t*)(m+0x18)>>14;
    unsigned a=0,b=0;
    while (a<3 && t[a].club>>14!=casa) a++;
    while (b<3 && t[b].club>>14!=fora) b++;
    if (n==3 || a==3 || b==3 || a==b) return 0;
    unsigned par=1u<<(a+b);
    if (pares&par) return 0;
    pares|=par;
    memcpy(jogos[n],m,MATCH_STRIDE);
    const apf_wo_t* ato=NULL;
    for (unsigned i=0;i<apf_wo_n;i++)
      if (apf_wo[i].rid==rid && apf_wo[i].ano==ano && apf_wo[i].dia<=dia &&
          apf_wo[i].casa==casa && apf_wo[i].fora==fora) ato=apf_wo+i;
    int jogado=m[7]&0x40;
    if (!ato && !jogado) return 0;
    if (ato) {
      int camp=(int)m[0x1c]-(int)m[0x1f],adm=(int)ato->mandante-(int)ato->visitante;
      if (!jogado || camp*(adm>0?1:-1)<=abs(adm)) {
        jogos[n][0x1c]=ato->mandante;
        jogos[n][0x1f]=ato->visitante;
      }
      jogos[n][7]|=0x40;
    }
    n++;
  }
  if (n!=3) return 0;
  br_count_em(t,3,&rid,1,ano,0,NULL,0,1,jogos[0],3);
  return pe2_ordem_em(t,3,&rid,1,ano,jogos[0],3);
}
