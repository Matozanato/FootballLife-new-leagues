typedef struct {pais_fase fase;int16_t entrada[2];uint8_t saida;} pais_rota;
#include "copa_pais_edicao.h"

static uint8_t pais_configurado;
static uint32_t pais_trofeu;
static int pais_ano_ativo(int ano)
{

  return ano==2026?(pais_configurado&1):ano>=2027?(pais_configurado&2):0;
}
#include "copa_pais_grupos.h"
#include "copa_pais_trofeu.h"

__declspec(dllexport) int fl26_swiss_pais_ref(const uint32_t* v,int n)
{
  static const uint32_t rids[]={CID_PAIS,RID_CENTRO,RID_CUYO,RID_CADASTRO,RID_PAIS};
  if (!v || (n!=7 && n!=9) || memcmp(v+2,rids,sizeof rids)) return 0;
  int modo=v[0]==2026 && v[1]==1?1:v[0]==2027 && v[1]==2?2:0;
  if (!modo || (n==9 && (modo!=1 || v[7]!=2027 || v[8]!=2))) return 0;
  if (!pais_configurado && !pais_grade_configurar()) return 0;
  pais_configurado|=n==9?3:modo;
  return n;
}

static uint32_t pais_entrada(const uint32_t* times,const uint32_t* vagas,int origem)
{
  return origem<0?vagas[-1-origem]:times[origem];
}

static int pais_campo(void* bloco,uint32_t times[22])
{
  for (unsigned i=0;i<22;i++) {
    const unsigned char* row=sr_ler_time(bloco,pais_ids[i],times+i);
    if (!row || (row[0x41c]&0x7f)!=123) return 0;
    unsigned n=row[0x426]&0x7f;
    if (n<11 || n>18) return 0;
  }
  return 1;
}

static void pais_tick(void)
{
  pais_trofeu=0;
  int ano=orc_cal_year();
  if (!pais_ano_ativo(ano)) return;
  void* bloco=orc_blk();
  uint32_t times[22],vagas[32]={0};
  int dia=today();
  if (!bloco || !pais_dono(RID_CADASTRO,CID_PAIS) ||
      cpl_apurar(bloco,ano,dia)!=22 || !pais_campo(bloco,times)) return;
  const uint16_t rid[2]={RID_CENTRO,RID_CUYO};
  for (unsigned i=0;i<2;i++) {
    const uint8_t* g=pais_grupos[i];
    uint32_t campo[3]={times[g[0]],times[g[1]],times[g[2]]};
    pais_abrir_grupo(rid[i],ano,dia,campo);
    vagas[i]=pais_grupo(rid[i],CID_PAIS,ano,campo);
  }
  vagas[OUT_PATAGONIA]=times[TRE_INDICE];
  for (unsigned i=0;i<sizeof pais_rotas/sizeof *pais_rotas;i++) {
    const pais_rota* r=pais_rotas+i;
    uint32_t casa=pais_entrada(times,vagas,r->entrada[0]),fora=pais_entrada(times,vagas,r->entrada[1]);
    vagas[r->saida]=r->saida==OUT_FINAL?pais_fechar(ano,dia,&r->fase,casa,fora):
                  pais_etapa(RID_PAIS,CID_PAIS,ano,dia,&r->fase,casa,fora);
  }
  pais_trofeu=vagas[OUT_FINAL];
}
