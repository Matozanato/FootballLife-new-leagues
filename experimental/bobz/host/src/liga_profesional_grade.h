#include "liga_profesional_dados.h"

static int lpf_campo_ativo(void);
static int lpf_edicao(void);

static int lpf_grade(uint16_t rid)
{
  if (rid!=30 || !lpf_campo_ativo()) return 0;
  int ano=lpf_edicao(), modo=ano==2026?0:1+(ano>=2028 && !(ano&1));
  static int ativo=-1;
  if (ativo==modo) return 1;
  const uint32_t* grade=modo==0?lpf_grade_2026:modo==1?lpf_grade_2027:lpf_grade_2028;
  int count=modo?450:480;
  if (fl26_swiss_brgrid(grade,4+3*count)!=count) return 0;
  ativo=modo;
  return 1;
}
