enum { PAIS_TROFEU_2026=65453, PAIS_TROFEU_2027=65454, PAIS_TROFEU_IDADE=365000 };
_Static_assert(PAIS_TROFEU_2026>=SR_COPA_PAIS_ESTADO+SR_COPA_PAIS_TIMES,
               "A faixa de troféu deve ficar fora dos registros das listas");

static uint16_t pais_chave_trofeu(int ano)
{

  return ano==2026?PAIS_TROFEU_2026:ano==2027?PAIS_TROFEU_2027:ano>2027?(ano&1?PAIS_TROFEU_2027:PAIS_TROFEU_2026):0;
}

static int pais_chave_estado(uint16_t chave)
{
  return chave==PAIS_TROFEU_2026 || chave==PAIS_TROFEU_2027;
}

static int pais_id(uint32_t tid)
{
  for (unsigned i=0;i<sizeof pais_ids/sizeof *pais_ids;i++) if (tid==pais_ids[i]) return 1;
  return 0;
}

__declspec(dllexport) int fl26_swiss_pais_fechamento(int ano,uint32_t* out,int cap)
{
  uint16_t chave=pais_chave_trofeu(ano);
  uint32_t v[4];
  if (!chave || !out || cap<2 || fl26_swiss_kept_table(chave,PAIS_TROFEU_IDADE,v,4)!=3 ||
      v[0]!=(uint32_t)ano || v[1]==v[2] || !pais_id(v[1]) || !pais_id(v[2])) return 0;
  out[0]=v[1];out[1]=v[2];
  return 2;
}

static uint32_t pais_fechar(int ano,int dia,const pais_fase* f,uint32_t casa,uint32_t fora)
{
  uint16_t chave=pais_chave_trofeu(ano);
  if (!chave || !pais_ano_ativo(ano) || f->duas) return 0;
  uint32_t campeao=pais_etapa(RID_PAIS,CID_PAIS,ano,dia,f,casa,fora);
  if (!campeao) return 0;
  uint32_t vice=same_club(campeao,casa)?fora:casa;
  uint32_t dados[3]={(uint32_t)ano,campeao>>14,vice>>14};
  if (dados[1]==dados[2] || !pais_id(dados[1]) || !pais_id(dados[2])) return 0;
  uint32_t salvo[2];
  if (fl26_swiss_pais_fechamento(ano,salvo,2)==2)
    return salvo[0]==dados[1] && salvo[1]==dados[2]?campeao:0;
  chsc_reter(chave,dados,3);
  return campeao;
}
