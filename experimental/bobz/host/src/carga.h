#define CO_DESCENSO_ATO 65530u
#define CO_DES_I 2216u
#define CO_DES_II 2217u
#define CO_DES_BAIXA 3240u
static co_ato_t co_atos[48];
static unsigned co_atos_n;

static const co_ato_t* co_ato_para(unsigned origem,unsigned ano)
{
  for (unsigned i=0;i<co_atos_n;i++)
    if (co_atos[i].origem==origem && co_atos[i].ano==ano) return co_atos+i;
  return NULL;
}

__declspec(dllexport) int fl26_swiss_co_desempate(const uint32_t* v,int n)
{
  static const unsigned dias[]={31,28,31,30,31,30,31,31,30,31,30,31};
  if (!v || n!=11 || v[0]!=CO_DIMAYOR_ENSAIO || !v[1] || v[2]<2026 || v[2]>2999 ||
      !v[4] || v[4]>=0x40000u || !v[5] || v[5]>=0x40000u || v[4]==v[5] ||
      v[7]!=54 || !v[8] || v[8]>12 || !v[9] || v[10]>1) return 0;
  unsigned rid=v[3]==COL_I?CO_DES_I:v[3]==COL_II?CO_DES_II:v[3]==CO_DESCENSO_ATO?CO_DES_BAIXA:0;
  unsigned ano=v[2];
  if (!rid || v[6]!=rid || v[9]>dias[v[8]-1]) return 0;
  const co_ato_t novo={v[0],v[1],ano,v[3],v[4],v[5],rid,v[7],v[8],v[9],v[10]};
  const co_ato_t* antigo=co_ato_para(novo.origem,ano);
  if (antigo) return memcmp(antigo,&novo,sizeof novo)==0?n:0;
  if (co_atos_n==sizeof co_atos/sizeof *co_atos) return 0;
  co_atos[co_atos_n++]=novo;
  return n;
}
