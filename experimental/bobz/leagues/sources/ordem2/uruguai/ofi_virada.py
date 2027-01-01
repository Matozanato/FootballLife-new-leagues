"""Reinscreve a OFI usando permanências, acessos e projeções departamentais."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys

from ofi import OFI
from torneios_ofi import campo_a
from test_nativo import DIR, PROJECT, ZIG

sys.path.insert(0,str(PROJECT/'expansao'))
from brasil.adesao_paulista import gravar

DLL='fl26brasil.dll'


def compor(origem,destino):
    shutil.copytree(origem,destino,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    shutil.copy2(DIR/'ofi_virada.h',destino)
    a=[t for g in campo_a(True).values() for t in g]
    dept={t['id']:t['departamento_competitivo'] for t in OFI['clubes']}
    d=OFI['vagas_departamentais_projetadas_2027']
    numero={dept[t]:i for i,t in enumerate(d,1)}
    arr=lambda a:'{'+','.join(map(str,a))+'};\n'
    (destino/'ofi_virada_dados.h').write_text(
        'static const uint32_t ofia_abertura[32]='+arr(a)+
        'static const uint32_t ofi_departamentais[18]='+arr(d)+
        'static const uint8_t ofi_deptos[85]='+arr(numero[dept[t]] for t in range(78800,78885)),
        'utf8')
    for nome,antigo,novo in (
        ('brasil_regional.h','#include "supercopa_ofi_runtime.h"',
         '#include "supercopa_ofi_runtime.h"\n#include "ofi_virada.h"'),
        ('brasil_regional.h','  ofib_tick(year,day);','  ofi_virada_tick(year,day);\n  ofib_tick(year,day);'),
        ('ofi_b_runtime.h','static void ofib_tick(int ano,int hoje)',
         'static int ofi_b_abertura(int ano,uint32_t b[52]);\n\nstatic void ofib_tick(int ano,int hoje)'),
        ('ofi_b_runtime.h','  uint32_t selecao[66],campo[26];',
         '  uint32_t selecao[66],campo[26],abertura[52];\n  if (!ofi_b_abertura(ano,abertura)) return;'),
        ('ofi_b_runtime.h','canon_club(ofib_abertura[i]<<14)','canon_club(abertura[i]<<14)'),
        ('ofi_b_runtime.h','ofib_selecao(ano,ofib_abertura,selecao)','ofib_selecao(ano,abertura,selecao)'),
        ('ofi_b_menu.h','  uint32_t selecao[66];\n  if (!ofib_selecao(ano,ofib_abertura,selecao)) return 0;',
         '  uint32_t selecao[66],abertura[52];\n'
         '  if (!ofi_b_abertura(ano,abertura) || !ofib_selecao(ano,abertura,selecao)) return 0;'),
        ('fl26swiss.c','  if (ofib_proprio((uint16_t)reg)',
         '  if (reg==OFI_A && ofi_a_geracao_propria(orc_cal_year())) return 0;\n  if (ofib_proprio((uint16_t)reg)'),
        ('fl26swiss.c','  return ((rid>=65500 && rid<=65505)',
         '  if (rid==65518 || rid==65519) return 550;\n  return ((rid>=65500 && rid<=65505)'),
    ):
        p=destino/nome;s=p.read_text('utf8')
        if s.count(antigo)!=1:
            raise ValueError('Ponto de composição OFI divergente: '+antigo)
        p.write_text(s.replace(antigo,novo),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o',DLL,
                    'fl26swiss.c','-lkernel32'],cwd=destino,check=True)


def publicar(candidata,origem,fonte):
    if candidata.parent!=PROJECT/'entregas' or not candidata.name.startswith('Ordem 2'):
        raise ValueError('Use a candidata de desenvolvimento')
    bases=(candidata/'SiderAddons/modules',candidata/'FL26 Mod Studio/pack/modules')
    anteriores={b/DLL:(b/DLL).read_bytes() for b in bases}
    if any(v!=(origem/DLL).read_bytes() for v in anteriores.values()):
        raise ValueError('A composição anterior diverge')
    replay=subprocess.check_output([sys.executable,'-X','utf8','-B',DIR/'test_ofi_virada.py',fonte],
                                   text=True,encoding='utf8')
    dll=(fonte/DLL).read_bytes()
    dados=dict.fromkeys(anteriores,dll)
    rel={'fonte':OFI['circular_2027'],'retidos':10,'promovidos':4,'departamentais':18,
         'preliminar_b':26,'diretos_b':26,'replay':replay.splitlines(),'sha256_dll':sha256(dll).hexdigest(),
         'hipoteses':['A projeção mantém o universo de 84 clubes inscritos em 2027. As habilitações anuais ainda dependem da OFI.',
                      'As vagas departamentais projetam a lista conhecida, seguida da alternativa do mesmo departamento. A ordem projetada entre eliminados nas quartas da B usa a campanha nessa fase.',
                      'Sem uma inscrição completa, o leitor aguarda os dados. Sem histórico de uma carreira, preserva o campo de abertura.']}
    conf=candidata/'Conferencia/ordem2/ofi-virada.json'
    if conf.exists():
        raise ValueError('Virada OFI já publicada')
    dados[conf]=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(dados,{**anteriores,conf:None}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('destino',type=Path)
    p.add_argument('origem',type=Path)
    p.add_argument('--publicar',type=Path)
    a=p.parse_args()
    origem=a.origem.resolve(strict=True)
    if a.publicar:
        print(publicar(a.destino.resolve(strict=True),origem,a.publicar.resolve(strict=True)))
    else:
        compor(origem,a.destino.resolve())
