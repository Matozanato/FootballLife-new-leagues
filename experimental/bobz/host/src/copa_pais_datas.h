static int pais_datas(uint64_t reg,vec_t* dates,uint64_t* result)
{
  uint16_t rid=(uint16_t)reg;
  if (!pais_reservado(rid)) return 0;
  int grupo=pais_grupo_indice(rid),ano=orc_cal_year();
  *result=0;
  if (grupo<0 || !pais_ano_ativo(ano) ||
      (rid!=pais_registrando && br_reg_matches(rid,ano,NULL)!=6)) {
    dates->e=dates->b;
    return 1;
  }
  uint64_t status=((date_fn)(uintptr_t)g_tramp_date)((reg&~(uint64_t)0xffff)|MID_CAL_REG,dates);
  size_t have=dates->b && dates->e>=dates->b?(size_t)(dates->e-dates->b)/sizeof(date_t):0;
  if (have<6) {dates->e=dates->b;return 1;}
  date_t* rows=(date_t*)dates->b;
  for (unsigned i=0;i<6;i++) rows[i]=(date_t){pais_dias[grupo][i],i,FL26_DATE_KIND_LEAGUE};
  dates->e=dates->b+6*sizeof(date_t);
  note_first_round(rid,rows,6);
  *result=status;
  return 1;
}
