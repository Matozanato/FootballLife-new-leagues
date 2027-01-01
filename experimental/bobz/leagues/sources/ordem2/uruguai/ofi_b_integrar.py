"""Compõe a Divisional B da OFI sobre o módulo Brasil da candidata."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from ofi_b import OFI,configurar
from ofi_b_banco import montar,table_dir
from test_nativo import PROJECT,ZIG
from brasil.adesao_paulista import gravar
from equador import conferir

DIR=Path(__file__).resolve().parent
# Centros departamentais aproximados, em décimos de grau.
LOCAIS={'Artigas':(-304,-565),'Canelones':(-345,-563),'Cerro Largo':(-324,-542),
        'Colonia':(-344,-578),'Durazno':(-334,-565),'Flores':(-335,-569),'Florida':(-341,-562),
        'Lavalleja':(-344,-552),'Maldonado':(-349,-549),'Paysandú':(-323,-580),'Rivera':(-309,-555),
        'Rocha':(-345,-543),'Río Negro':(-331,-583),'Salto':(-314,-580),'San José':(-343,-567),
        'Soriano':(-333,-581),'Tacuarembó':(-317,-560),'Treinta y Tres':(-332,-544)}


def cabecalho():
    c=configurar()
    def nums(seq):
        return '{'+','.join(map(str,seq))+'}'
    linhas=['static const uint32_t ofib_abertura[52]='+nums(t for _,g in c['cortes'] for t in g)+';',
            'static const uint8_t ofib_series[40]='+nums(t for g in c['grupos'] for t in g)+';',
            'static const uint8_t ofib_grade[2][60][3]={']
    for g in c['grades']:
        linhas.append('  {'+','.join(nums(j) for j in g)+'},')
    linhas.extend(('};','static const int16_t ofib_geo[85][2]={'))
    for c in OFI['clubes']:
        linhas.append(f'  [{c["id"]-78800}]='+nums(LOCAIS[c['departamento_competitivo']])+',')
    return '\n'.join((*linhas,'};',''))


def compor(anterior,fonte):
    shutil.copytree(anterior,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    for nome in ('ofi_b_runtime.h','ofi_b_menu.h'):
        shutil.copy2(DIR/nome,fonte/nome)
    (fonte/'ofi_b_edicao.h').write_text(cabecalho(),'utf8')
    mudancas={
        'brasil_regional.h': [
            ('#include "ofi_a.h"', '#include "ofi_a.h"\n#include "ofi_b_runtime.h"'),
            ('  ven_elite_tick(year,day);', '  ven_elite_tick(year,day);\n  ofib_tick(year,day);'),
        ],
        'fl26swiss.c': [
            ('#include "simon_tabelas.h"', '#include "simon_tabelas.h"\n#include "ofi_b_menu.h"'),
            ('  if (trfa_field(comp)) return &trfa_menu;',
             '  if (trfa_field(comp)) return &trfa_menu;\n'
             '  if (comp==827 && ofib_ativo() && br_reg_matches(OFIB_GR1,orc_cal_year(),NULL)) return &ofib_menu;'),
            ('  if (cfg==&trfa_menu) return trfa_tables();',
             '  if (cfg==&trfa_menu) return trfa_tables();\n  if (cfg==&ofib_menu) return ofib_tabelas();'),
            ('snprintf(group_label,sizeof group_label,"Grupo %c",\'A\'+pg_grp[g]);',
             'snprintf(group_label,sizeof group_label,br_group_config==&ofib_menu?"Serie %c":"Grupo %c",\'A\'+pg_grp[g]);'),
            ('  if (cfg && cfg!=&trfa_menu) br_stats_menu(menu, cfg->league);',
             '  if (cfg && cfg!=&trfa_menu && cfg!=&ofib_menu) br_stats_menu(menu, cfg->league);'),
            ('  if (ven_elite_reg((uint16_t)reg) && reg!=ven_elite_registrando) return 0;',
             '  if (ven_elite_reg((uint16_t)reg) && reg!=ven_elite_registrando) return 0;\n'
             '  if (ofib_proprio((uint16_t)reg) && reg!=ofib_registrando) return 0;'),
        ],
    }
    for nome,trocas in mudancas.items():
        p=fonte/nome
        s=p.read_text('utf8')
        for a,b in trocas:
            if s.count(a)!=1:raise ValueError('Ponto de composição da OFI B divergente em '+a)
            s=s.replace(a,b)
        p.write_text(s,'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


def publicar(candidata,origem,fonte,join):
    if candidata.parent!=PROJECT/'entregas' or not candidata.name.startswith('Ordem 2'):
        raise ValueError('Selecione a candidata da Ordem 2')
    sider=candidata/'SiderAddons'
    mundo=sider/'livecpk/_FL26Brasil'
    receitas=[sider/'modules/fl26world.txt',mundo/'fl26world.txt']
    if receitas[0].read_bytes()!=receitas[1].read_bytes():
        raise ValueError('Receitas da candidata divergem')
    dll='fl26brasil.dll'
    fontes=(sider/'modules'/dll,candidata/'FL26 Mod Studio/pack/modules'/dll)
    antes=(origem/dll).read_bytes()
    if any(p.read_bytes()!=antes for p in fontes):
        raise ValueError('DLL anterior à OFI B diverge')
    dados=dict.fromkeys(fontes,(fonte/dll).read_bytes())
    with TemporaryDirectory(dir=fonte.parent) as tmp:
        etapa=Path(tmp)/'banco'
        montar(candidata,etapa,join)
        receit=(etapa/'fl26world.txt').read_bytes()
        dados.update(dict.fromkeys(receitas,receit))
        conferir(fonte/dll,receit)
        for n in ('Competition','CompetitionRegulation','CompetitionEntry'):
            p=table_dir(mundo)/(n+'.bin')
            dados[p]=(table_dir(etapa)/p.name).read_bytes()
        rel=json.loads((etapa/'ofi-b-inscricao.json').read_bytes())
        replay=subprocess.run([sys.executable,'-X','utf8','-B',DIR/'test_ofi_b.py',fonte],check=True,capture_output=True,
                              text=True,encoding='utf8',errors='replace').stdout.strip()
    rel['replay']=replay.splitlines()
    rel['fontes']={'regulamento':OFI['regulamentos']['B'],'projecao_a':OFI['circular_2027'],
                   'calendario_2027':'https://www.ofi.com.uy/news/images/circulares/2824_Calendario_de_Competencias_OFI_2027.pdf'}
    rel['limites']=['Campo e grades projetados até o sorteio da OFI','Centros departamentais para a aproximação geográfica',
                    'Fair play COMET e decisões administrativas externas','Ligação anual B–A a partir dos quatro acessos apurados']
    rel['sha256']={'receita':sha256(receit).hexdigest(),'dll':sha256(dados[fontes[0]]).hexdigest()}
    p=candidata/'Conferencia/ordem2/ofi-b.json'
    dados[p]=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados})


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('anterior','fonte'):
        p.add_argument(k,type=Path)
    p.add_argument('--publicar',nargs=2,type=Path,metavar=('CANDIDATA','JOIN'))
    a=p.parse_args()
    if a.publicar:
        c,j=(p.resolve(strict=True) for p in a.publicar)
        print([p.name for p in publicar(c,a.anterior.resolve(strict=True),a.fonte.resolve(strict=True),j)])
    else:
        compor(a.anterior.resolve(strict=True),a.fonte.resolve())
