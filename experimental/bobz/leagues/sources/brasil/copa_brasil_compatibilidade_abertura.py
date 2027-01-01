import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from expandir import check
from copa_brasil_pre_lib_2027 import ZIG, trocar


def compor(origem,fonte,receita):
    shutil.copytree(origem,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.exe','*.pdb'))
    linhas=receita.read_text('utf8').splitlines()
    vetores=[]
    for termo,sufixo in (('seed','inscritos'),('rnc','ranking')):
        [l]=[l.split()[3:] for l in linhas if l.startswith(f'xline fl26_swiss_brcup_{termo} 2027 ')]
        check(len(set(l))==len(l)==128,'Abertura anterior divergente')
        vetores.append(f'static const uint32_t brcup_{sufixo}_anterior[128]={{{",".join(l)}}};')
    (fonte/'copa_brasil_campo_anterior.h').write_text('\n'.join(vetores)+'\n','utf8')
    a=fonte/'brasil_copa.h'
    trocar(a,'#define BRCUP_MAX_FIELD 84','#define BRCUP_MAX_FIELD 84\n#include "copa_brasil_campo_anterior.h"')
    trocar(a,'int ready, takeover, registering, opened, finished;',
           'int ready, takeover, registering, opened, finished, campo_anterior;')
    trocar(a,'  return brcup.season <= brcup.first_season ? brcup.ids : brcup_earned.ids;',
           '  if (brcup.season>brcup.first_season) return brcup_earned.ids;\n'
           '  return brcup.campo_anterior?brcup_inscritos_anterior:brcup.ids;')
    trocar(a,'const uint32_t* ranking = brcup.season <= brcup.first_season ? brcup.ranking : brcup_earned.ranks;',
           'const uint32_t* ranking = brcup.season>brcup.first_season?brcup_earned.ranks:\n'
           '                                brcup.campo_anterior?brcup_ranking_anterior:brcup.ranking;')
    trecho='''static int brcup_abertura_anterior(uint32_t ano)
{
  if (ano!=brcup.first_season) return 0;
  uint32_t campo[36];
  if (brcup_saved_opening(campo)) {
    for (unsigned i=0;i<36;i++) if (!brcup_has(brcup_inscritos_anterior,36,campo[i])) return 0;
    return 1;
  }
  /* Uma abertura interrompida conserva a receita antiga se já escreveu um dos seus pares. */
  uint32_t cap=0;
  const unsigned char* partidas=br_matches(&cap);
  for (uint32_t i=0;partidas && i<cap;i++) {
    const unsigned char* m=partidas+(size_t)i*MATCH_STRIDE;
    if (*(const uint16_t*)m==0xffff || *(const uint16_t*)(m+8)!=ano ||
        *(const uint16_t*)(m+4)!=brcup.reg ||
        (m[6]!=brcup_kinds[0][0] && m[6]!=brcup_kinds[0][1])) continue;
    const uint32_t a=*(const uint32_t*)(m+0x14)>>14,b=*(const uint32_t*)(m+0x18)>>14;
    int anterior=0,atual=0;
    for (unsigned j=0;j<36;j+=2) {
      if (a==brcup_inscritos_anterior[j] && b==brcup_inscritos_anterior[j+1]) anterior=1;
      if (a==brcup.ids[j] && b==brcup.ids[j+1]) atual=1;
    }
    if (anterior && !atual) return 1;
  }
  return 0;
}

'''
    trocar(a,'static void brcup_tick(void)\n{',trecho+'static void brcup_tick(void)\n{')
    trocar(a,'  const uint32_t* ids = brcup_ids();',
           '  brcup.campo_anterior=brcup_abertura_anterior((uint32_t)year);\n  const uint32_t* ids = brcup_ids();')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s',
                    '-o','fl26brasil.dll','fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description='Mantém o sorteio que já foi gravado em saves da referência anterior')
    for n in ('origem','fonte','receita'):p.add_argument(n,type=Path)
    a=p.parse_args()
    compor(a.origem.resolve(strict=True),a.fonte.resolve(),a.receita.resolve(strict=True))
