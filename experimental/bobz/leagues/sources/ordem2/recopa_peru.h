#define PE1_RECOPA 64014u

static int recopa_peru_ativa(void)
{
  unsigned char* r=get_rec(PE1_RECOPA);
  return r && *(const uint32_t*)(r+0x80)==834;
}

static int recopa_peru_duelo(int ano,uint32_t campo[2])
{
  uint32_t copa[2];
  if (!fl26_swiss_caliente_premios(ano-1,copa,2)) return 0;
  uint32_t liga=fl26_swiss_kept_winner(PE1_LIGA,120);
  if (!liga) return 0;
  uint32_t adversario=canon_club(copa[(liga>>14)==copa[0]]<<14);
  if (!adversario || same_club(liga,adversario)) return 0;
  campo[0]=liga;campo[1]=adversario;
  return 1;
}

static void recopa_peru_tick(int ano,int hoje)
{
  if (ano<2027 || hoje<20 || hoje>28 || !recopa_peru_ativa()) return;
  const uint8_t etapa=54;
  uint32_t campo[2],flags[2];
  if (!recopa_peru_duelo(ano,campo)) return;
  br_new_edition(PE1_RECOPA,&etapa,1,ano,"Recopa de la Liga");
  if (!br_round_legs(PE1_RECOPA,etapa,ano,1,flags) || br_all_legs(flags,1,0)) return;
  orc_list(PE1_RECOPA,campo,2);
  /* shortcut: 24 de janeiro é uma janela de desenvolvimento até sair a programação da LFPP. */
  brreg_schedule_dates(PE1_RECOPA,etapa,campo,1,ano,hoje,23,0,28,"Recopa de la Liga",NULL);
}
