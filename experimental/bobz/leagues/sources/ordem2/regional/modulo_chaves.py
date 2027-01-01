"""Acrescenta as eliminatórias transitórias do Regional de 2026 à fonte composta."""
import json
from pathlib import Path
import shutil
import sys

from interface import DIR, REGIOES


def aplicar(fonte):
    arq=fonte/'brasil_regional.h'
    s=arq.read_text('utf8')
    for a,b in (
        ('static void brreg_tick(void)\n{','static void trfa_tick(int ano,int dia);\n\nstatic void brreg_tick(void)\n{'),
        ('  br_state_pool_tick(year, day);','  br_state_pool_tick(year, day);\n  trfa_tick(year,day);'),
    ):
        if s.count(a)!=1:
            raise ValueError('Ponto de integração das chaves divergente: '+a)
        s=s.replace(a,b)
    arq.write_text(s,'utf8')
    arq=fonte/'fl26swiss.c'
    s=arq.read_text('utf8')
    a='#include "trfa_tabelas.h"'
    if s.count(a)!=1:
        raise ValueError('A composição precisa da primeira fase do Regional')
    arq.write_text(s.replace(a,a+'\n#include "trfa_chaves.h"'),'utf8')
    jogos=json.loads((DIR/'eliminatorias_2026.json').read_bytes())
    linhas=['static const uint32_t trfa_chave_2026[5][8][16]={']
    for fase in jogos:
        linhas.append('  {')
        for r in REGIOES:
            pares=[v for p in fase['partidas'][r] if p[0]=='Ida' for v in p[1:3]]
            linhas.append('    {'+','.join(map(str,pares))+'},')
        linhas.append('  },')
    (fonte/'trfa_chave_2026.h').write_text('\n'.join(linhas+['};','']),'utf8')
    shutil.copy2(DIR/'chaves.h',fonte/'trfa_chaves.h')


if __name__=='__main__':
    aplicar(Path(sys.argv[1]))
