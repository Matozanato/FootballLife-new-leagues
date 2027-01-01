"""Estende a tela de classificação existente para as zonas do mesmo CID."""
from pathlib import Path
import json
import shutil

DIR=Path(__file__).resolve().parent
REGIOES=['Norte','Litoral Norte','Litoral Sur','Centro','Cuyo','Bonaerense Pampeana Norte',
         'Bonaerense Pampeana Sur','Patagónica']


def gravar_edicao(fonte,dados):
    def nums(valores):return ','.join(map(str,valores))
    blocos=dados['blocos']; zonas=dados['zonas']
    assert len(blocos)==8 and len(zonas)==70
    arq=[f'#define TRFA_CID {dados["cid"]}',f'#define TRFA_FIRST_REG {blocos[0]["rid"]}',
         'static const uint16_t trfa_regs[8]={'+nums(b['rid'] for b in blocos)+'};',
         'static const uint8_t trfa_sizes[8]={'+nums(len(b['inscritos']) for b in blocos)+'};',
         'static const trfa_zone_t trfa_zones[70]={']
    for z in zonas:
        bloco=next(b for b in blocos if b['rid']==z['rid'])
        inscritos=list(dict.fromkeys(t for _,c,v in bloco['jogos'] for t in (c,v)))
        arq.append('  {%d,%d,%d,{%s},%s},'%(z['rid'],REGIOES.index(z['regiao']),len(z['inscritos']),nums(inscritos.index(t) for t in z['inscritos']),
                                          json.dumps(z['nome'],ensure_ascii=False)))
    (fonte/'trfa_edicao.h').write_text('\n'.join(arq+['};','']),'utf8')
    shutil.copy2(DIR/'tabelas.h',fonte/'trfa_tabelas.h')


def aplicar(fonte,dados):
    p=fonte/'fl26swiss.c'
    s=p.read_text('utf8')
    def trocar(a,b,vezes=1):
        nonlocal s
        if s.count(a)!=vezes:raise ValueError('Fonte incompatível com a tela de grupos: '+a)
        s=s.replace(a,b)
    gravar_edicao(fonte,dados)
    trocar('br_group_rows[BRREG_GROUPS][BRREG_GROUP_SIZE]','br_group_rows[70][BRREG_GROUP_SIZE]')
    trocar('br_group_view[BRREG_GROUPS][3]','br_group_view[70][3]')
    anchor='static const brreg_t* br_comp_groups(uint32_t comp)\n{'
    trocar(anchor,'#include "trfa_tabelas.h"\n'+anchor+'\n  if (trfa_field(comp)) return &trfa_menu;')
    anchor='static int br_make_group_view(const brreg_t* cfg)\n{'
    trocar(anchor,anchor+'\n  if (cfg==&trfa_menu) return trfa_tables();')
    trocar('if (cfg) br_stats_menu(menu, cfg->league);','if (cfg && cfg!=&trfa_menu) br_stats_menu(menu, cfg->league);')
    # O menu normal continua limitado a 64 páginas. A tela das 70 zonas admite até uma linha por página.
    i=s.index('static unsigned gs_pages(');j=s.index('/* One group longer',i)
    pag=s[i:j]
    if pag.count('pages < 64')!=3:raise ValueError('Laços da página incompatíveis')
    pag=pag.replace('pages < 64','pages < (br_group_config==&trfa_menu ? 245u : 64u)')
    pag=pag.replace('return pages > 64 ? 64 : pages;',
                    'unsigned max_pages=br_group_config==&trfa_menu ? 245u : 64u;\n  return pages>max_pages ? max_pages : pages;')
    pag=pag.replace('[64]','[245]')
    pag=pag.replace('if (br_group_config) {','if (br_group_config==&trfa_menu) nm=trfa_zones[pg_grp[g]].name;\n    else if (br_group_config) {')
    pag=pag.replace('    br_compact_stakes(list,','    if (br_group_config!=&trfa_menu) br_compact_stakes(list,')
    s=s[:i]+pag+s[j:]
    p.write_text(s,'utf8')
