"""Estende o pool da candidata à tabela final de 18 da Primera C."""
from pathlib import Path
import shutil


def aplicar_fontes(fonte):
    fonte=Path(fonte)
    p=fonte/'brasil_regional.h'
    s=p.read_text('utf8')
    def trocar(antes,depois):
        nonlocal s
        if s.count(antes)!=1: raise ValueError('Fonte da C incompatível: '+antes[:85])
        s=s.replace(antes,depois)
    if '#include "equador.h"' not in s or '#define AUF_DIV_D' not in s:
        raise ValueError('A C requer as extensões da LigaPro e da D no fonte de integração')
    trocar('uint16_t seeds[6];','uint16_t seeds[BRREG_GROUP_SIZE];')
    inicio='static uint32_t brreg_seed(unsigned code,'
    trocar(inicio,'#include "primera_c.h"\n\n'+inicio)
    antigo='  unsigned rank = (code & 0xffu) - 1;\n  switch (code & 0xff00u) {'
    trocar(antigo,'''  if ((config->league==AUF_C_FINAL && code==0x1001u) ||
      (config->league==AUF_C_INICIAL && ((code&0xff00u)==BRREG_GROUP_LEADERS ||
                                        (code&0xff00u)==BRREG_GROUP_CHALLENGERS)))
    return auf_c_seed(code,config,groups);
'''+antigo)
    trocar('if (!v || (n != 9 && n != 11) || !v[0] || v[0] > 1022 || v[1] == v[0] ||',
           'int auf = auf_c_pool(v,n);\n  if (!v || (!auf && n!=9 && n!=11) || !v[0] || '
           '(!auf && v[0]>1022) || v[1]==v[0] ||')
    trocar('(v[1] > 1022 && (!ec_fonte(v[1]) || ec_fonte(v[1]) != v[0]))',
           '(!auf && v[1] > 1022 && (!ec_fonte(v[1]) || ec_fonte(v[1]) != v[0]))')
    for antes,depois in [('br_row_t rows[6];','br_row_t rows[BRREG_GROUP_SIZE];'),
                         ('uint32_t clubs[6];','uint32_t clubs[BRREG_GROUP_SIZE];')]:
        trocar(antes,depois)
    trocar('} else if (!ec) br_sort(groups[g], count);',
           '} else if (config->league==AUF_C_INICIAL || config->league==AUF_C_FINAL) auf_c_sort(groups[g],count,0);\n'
           '    else if (!ec) br_sort(groups[g], count);')
    trocar('  br_sort(overall, n);\n  if (config->ngroups == 1',
           '  if (config->league==AUF_C_INICIAL || config->league==AUF_C_FINAL) auf_c_sort(overall,n,0);\n'
           '  else br_sort(overall,n);\n  if (config->ngroups == 1')
    trocar('      br_sort(rows, pool->count);','      if(pool->reg==AUF_C_FINAL) auf_c_sort(rows,pool->count,0);\n'
           '      else br_sort(rows, pool->count);')
    # The final pool's 18 entrants come from regular group positions, never from
    # the six-entry knockout/reseeding path used by other federations.
    trocar('if (!ec_fonte(pool->reg) && (knockout || config->active == BRREG_TABLE)) {',
           'if (pool->reg!=AUF_C_FINAL && !ec_fonte(pool->reg) && (knockout || config->active == BRREG_TABLE)) {')
    local='static int auf_d_promoted(uint16_t year, uint32_t* winner)\n{'
    trocar(local,'''static uint32_t auf_c_inicial_winner(uint16_t year)
{
  for (int i=0;i<brreg_count;i++) {
    brreg_t c=brreg[i];
    uint32_t winner=0;
    if (c.league!=AUF_C_INICIAL || c.cup!=AUF_C_CHAVE || !brreg_in_year(&c,year)) continue;
    c.year=year;
    if (brreg_results(&c,1,&winner,0)) return winner;
  }
  return 0;
}

'''+local)
    local='  /* AUF 2026. When both stages have the same winner, the promotion final'
    trocar(local,'''  if (config->league==AUF_C_FINAL && config->cup==AUF_C_ACESSO && index==0) {
    uint32_t initial=auf_c_inicial_winner(config->year);
    br_row_t groups[BRREG_GROUPS][BRREG_GROUP_SIZE], ranked[BRREG_GROUP_SIZE];
    if (!initial || brreg_tables(config,config->year,groups,ranked)!=18) return 0;
    for (int i=0;i<18;i++) if(ranked[i].played!=17) return 0;
    if(same_club(initial,ranked[0].club) || same_club(initial,ranked[1].club)) {
      if(winners) winners[0]=ranked[1].club;
      if(losers) losers[0]=ranked[2].club;
      return 1;
    }
  }
'''+local)
    local='/* -1: another format; 0: an incomplete edition; positive: complete, with real team handles. */'
    trocar(local,'''/* Two earned places in Segunda; one participant can win both parts. */
__declspec(dllexport) int fl26_swiss_auf_c_acessos(uint32_t year, uint32_t* out, int capacity)
{
  if (!out || capacity<2 || year<2026 || year>2999) return 0;
  uint32_t ranked[18];
  if (fl26_swiss_brstate_pool_order(AUF_C_FINAL,year,ranked,18)!=18) return 0;
  for (int i=0;i<brreg_count;i++) {
    brreg_t c=brreg[i];
    uint32_t second=0;
    if (c.league!=AUF_C_FINAL || c.cup!=AUF_C_ACESSO || !brreg_in_year(&c,year)) continue;
    c.year=(uint16_t)year;
    if (!brreg_results(&c,0,&second,0) || ranked[0]==(second>>14)) return 0;
    out[0]=ranked[0];out[1]=second>>14;
    return 2;
  }
  return 0;
}

'''+local)
    p.write_text(s,'utf8')
    shutil.copyfile(Path(__file__).with_name('primera_c.h'),fonte/'primera_c.h')
