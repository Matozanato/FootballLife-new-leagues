#include "virada_argentina.h"

__declspec(dllexport) int fl26_swiss_argentina_fechamento(int ano,ar_fecho* f,int cap)
{
  if(ano!=2026 || !f || cap<AR_FECHO || orc_cal_year()!=2027) return 0;
  ar_fecho v;
  uint32_t nacional[21],metro[5],c[4];
  if(fl26_swiss_lpf_descensos(ano,v.lpf,2)!=2 ||
     fl26_swiss_nacional_fechamento(ano,nacional,21)!=21 ||
     fl26_swiss_kept_table(METRO_REDUCIDO,120,metro,5)!=5 ||
     fl26_swiss_pb_descensos(ano,v.pb+2,2)!=2 ||
     fl26_swiss_kept_table(PC_CHAVE,120,c,4)!=4 ||
     fl26_swiss_federal_movimentos(ano,v.fd,6)!=6 ||
     fl26_swiss_trfa_abertura(ano,v.rg,16)!=16 ||
     fl26_swiss_promocional_fechamento(ano,v.pa,5)!=5) return 0;
  memcpy(v.na,nacional,sizeof v.na);memcpy(v.pb,metro,2*sizeof(uint32_t));memcpy(v.pc,c,sizeof v.pc);
  *f=v;
  return AR_FECHO;
}
