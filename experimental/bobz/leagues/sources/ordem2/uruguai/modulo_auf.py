"""Aplica à fonte nativa a dispensa da final da Divisional D."""
from pathlib import Path


def aplicar_fontes(pasta):
    arquivo = Path(pasta)/'brasil_regional.h'
    texto = arquivo.read_text('utf8')
    assinatura = 'static int brreg_results(const brreg_t* config, int index, uint32_t* winners, uint32_t* losers)\n{'
    if texto.count(assinatura) != 1 or 'AUF_DIV_D' in texto:
        raise ValueError('Fonte regional incompatível ou já preparada')
    declaracao = '''#define AUF_DIV_D 5120u
#define AUF_PLAYOFF_D 6144u
static int brreg_tables(const brreg_t*, int, br_row_t[BRREG_GROUPS][BRREG_GROUP_SIZE], br_row_t*);

'''
    condicao = '''
  /* AUF 2026. When both stages have the same winner, the promotion final
     is already decided. Re-read the saved regular matches and playoff final. */
  if (config->league == AUF_DIV_D && config->cup == AUF_PLAYOFF_D &&
      config->nphases == 4 && index == 3) {
    uint32_t winner, runner;
    if (!brreg_kind_results(config, brreg_phase_kind(config,2), &config->phases[2], &winner, &runner)) return 0;
    br_row_t groups[BRREG_GROUPS][BRREG_GROUP_SIZE], overall[BRREG_GROUP_SIZE];
    if (brreg_tables(config,config->year,groups,overall) != 12 || overall[0].played != 11) return 0;
    if (same_club(winner,overall[0].club)) {
      if (winners) winners[0] = winner;
      if (losers) losers[0] = runner;
      return 1;
    }
  }'''
    arquivo.write_text(texto.replace(assinatura,declaracao+assinatura+condicao),'utf8')
    def substituir(nome, antigo, novo):
        path=Path(pasta)/nome
        src=path.read_text('utf8')
        if src.count(antigo)!=1:
            raise ValueError('Ponto de integração AUF divergente em '+nome)
        path.write_text(src.replace(antigo,novo),'utf8')
    substituir('brasil_regional.h','  if (reg == 538) for',
               '  if (reg == AUF_DIV_D) for (int i=0; i<brreg_count; i++)\n'
               '    if (brreg[i].league == reg && brreg[i].cup == AUF_PLAYOFF_D) return AUF_PLAYOFF_D;\n'
               '  if (reg == 538) for')
    antigo='  static const uint8_t final_kinds[] = {0x36, 0x35};'
    novo='''  const uint8_t final_kinds[] = {0x36, 0x35, 0x34};'''
    # 0x34 é a final dos playoffs da D e só vale como decisão quando o líder vence.
    substituir('fl26swiss.c',antigo,novo)
    antigo='    unsigned char* round = ko_round(reg, final_kinds[i]);'
    substituir('fl26swiss.c',antigo,'''    if (final_kinds[i] == 0x34 && reg != 6144) continue;
'''+antigo)
    antigo='    if (fl27_new_cup(reg)) {\n      if (!orc_fresh(reg, round, match_year)'
    substituir('fl26swiss.c',antigo,'''    if (reg == 6144) {
      uint32_t promoted = 0;
      if (!auf_d_promoted((uint16_t)match_year, &promoted)) continue;
      if (!brreg_score_winner(slot, &winner) || !same_club(promoted,winner)) continue;
      return canon_club(promoted);
    }
'''+antigo)
    antigo='static uint16_t pacena_final(uint16_t reg);'
    substituir('fl26swiss.c',antigo,'static int auf_d_promoted(uint16_t year, uint32_t* winner);\n'+antigo)
    antigo='static uint16_t pacena_final(uint16_t reg)\n{'
    substituir('brasil_regional.h',antigo,'''static int auf_d_promoted(uint16_t year, uint32_t* winner)
{
  for (int i=0; i<brreg_count; i++) {
    brreg_t config = brreg[i];
    if (config.league != AUF_DIV_D || config.cup != AUF_PLAYOFF_D || !brreg_in_year(&config,year)) continue;
    config.year = year;
    return brreg_results(&config,3,winner,0);
  }
  return 0;
}

'''+antigo)
    antigo='static int br_award_final(uint16_t reg, uint16_t season)\n{'
    substituir('brasil_estatisticas.h',antigo,antigo+'''
  if (reg == AUF_DIV_D || reg == AUF_PLAYOFF_D) {
    uint32_t winner;
    return auf_d_promoted(season,&winner);
  }''')
