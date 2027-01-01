"""Confere a passagem Liga2–Liga3–Copa Perú no campo de referência de 2026."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys

from abertura import PROJECT, check
from caliente_integrar import DIR, ZIG
from caliente_publicar import conferir as conferir_receita, gravar
from copa_peru_clubes import IDS as COPA
from liga2_carreira import IDS as LIGA2, configurar
from liga3 import EDICAO, apurar
from liga3_clubes import IDS as LIGA3
from tradicion_copera_clubes import IDS as TRADICION

FONTES={
    'liga2':'https://fpf.org.pe/wp-content/uploads/2026/06/Reglamento-Liga2-2026-3.pdf',
    'liga3':'https://fpf.org.pe/wp-content/uploads/2026/06/Reglamento-Liga3-2026-VF-4.pdf',
    'copa_peru':'https://fpf.org.pe/wp-content/uploads/2026/06/REGLAMENTO-COPA-PERU-2026.pdf',
    'san_marcos':'https://liga2.pe/liga2-caliente-2026-equipos-fechas-formato-y-todo-lo-que-necesitas-saber-sobre-la-lucha-ascenso-y-la-permanencia/',
}
DLL='fl26brasil.dll'


def movimentar(segunda,terceira,caem2,sobe3,caem3,copa,tradicion):
    """Devolve inscrições e direitos esportivos antes das licenças da edição."""
    todos=[t for g in terceira for t in g]
    check(len(set(segunda))==18 and len(segunda)==18 and [len(g) for g in terceira]==[9,10,9,9]
          and len(set(todos))==37 and not set(todos)&set(segunda),'Inscrições de origem inválidas')
    check(len(caem2)==len(set(caem2))==2 and set(caem2)<=set(segunda),'Descenso da Liga2 inválido')
    check(len(caem3)==len(set(caem3))==8 and set(caem3)<=set(todos) and
          all(len(set(g)&set(caem3))==2 for g in terceira),'Descenso da Liga3 inválido')
    check(sobe3 in todos and sobe3 not in caem3,'O campeão da Liga3 precisa ter direito ao acesso')
    externos=[*copa,*tradicion]
    check(len(externos)==len(set(externos))==4 and not set(externos)&set((*segunda,*todos)),
          'Dupla classificação ou inscrição profissional anterior')
    v=[sobe3,copa[0]]
    serie2=[v[caem2.index(t)] if t in caem2 else t for t in segunda]
    removidos={sobe3,*caem3}
    serie3=[t for t in todos if t not in removidos]+[*caem2,copa[1],tradicion[0]]
    check(len(set(serie3))==32 and len(set(serie2))==18 and not set(serie3)&set(serie2),
          'As fronteiras não conservaram as inscrições')
    return {'liga2':serie2,'liga3':serie3,'etapa_departamental':[*caem3,tradicion[1]],
            'entradas_liga3':[*caem2,copa[1],tradicion[0]]}


def conferir():
    resultados=apurar()
    s=[t for g in configurar()[0] for t in g]
    t=[[LIGA3[linha[0]] for linha in g] for g in EDICAO['regional']['tabelas']]
    down=[LIGA3[n] for n in resultados['descensos']]
    queda=[LIGA2['San Marcos'],LIGA2['Deportivo Binacional']]
    cenarios=[]
    for passou,campeao,vice,tc,tv in (
            ('Deportivo Ucrania','ADA Cajabamba','Viargoca FC','UNMSM','Municipal de Chacos'),
            ('Pacífico FC SMP','Viargoca FC','ADA Cajabamba','Barranco City','Deportivo Maristas')):
        cenarios.append(movimentar(s,t,queda,LIGA3[passou],down,[COPA[campeao],COPA[vice]],
                                  [TRADICION[tc],TRADICION[tv]]))
    check(cenarios[0]!=cenarios[1],'As finais simuladas devem alterar a abertura')
    return {'fontes':FONTES,'descensos_2026_liga3':down,'descensos_2026_liga2':queda,
            'campos_projetados':{'liga2':18,'liga3':32,'etapa_departamental':9},
            'cenarios':cenarios}


def compor(origem,destino):
    shutil.copytree(origem,destino,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    for n in ('peru_inferiores_runtime.h','peru_inferiores_mov.h','peru_liga3_grade.h'):
        shutil.copy2(DIR/n,destino)
    p=destino/'brasil_regional.h';s=p.read_text('utf8')
    if '#include "peru_inferiores_runtime.h"' not in s:
        a='#include "tradicion_runtime.h"';b='  tc_tick(year,day);'
        check(s.count(a)==s.count(b)==1,'Ponto de virada do Peru divergente')
        p.write_text(s.replace(a,a+'\n#include "peru_inferiores_runtime.h"').replace(b,b+'\n  pe_inf_tick(year,day);'),'utf8')
    inscricoes(destino)
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o',DLL,
                    'fl26swiss.c','-lkernel32'],cwd=destino,check=True)


def inscricoes(fonte):
    def trocar(nome, antigo, novo, n=1):
        p=fonte/nome;s=p.read_text('utf8')
        check(s.count(antigo)==n,f'Ponto da inscrição peruana divergente em {nome}')
        p.write_text(s.replace(antigo,novo),'utf8')

    trocar('brasil_regional.h','#include "liga3_runtime.h"',
           'static int pe_inf_publicado(int ano);\nstatic uint32_t pe_inf_copa_time(int ano,unsigned pos);\n'
           'static const uint32_t* pe_inf_liga3_edicao(int ano,unsigned g);\n'
           'static uint32_t pe_inf_tradicion_time(int ano,unsigned g,unsigned pos);\n#include "liga3_runtime.h"')
    trocar('brasil_regional.h','  caliente_tick(year,day);','  pe_inf_abrir(year,day);\n  caliente_tick(year,day);')
    a='static char brazil_layer_gen(void* ctx, uint64_t reg, uint64_t flag)\n{'
    trocar('fl26swiss.c',a,a+'\n  if (reg==344 && !pe_inf_registrando && !pe_inf_publicado(orc_cal_year()) &&\n'
           '      pe_inf_defer(orc_cal_year())) return 0;')
    trocar('fl26swiss.c','width=rid<62980?liga3_larguras[rid-62976]:4;',
           'width=liga3_largura(rid-62976,orc_cal_year());')
    trocar('copa_peru_runtime.h','cperu_ids[cperu_pares[grupo][i][0]],b=cperu_ids[cperu_pares[grupo][i][1]]',
           'pe_inf_copa_time(ano,cperu_pares[grupo][i][0]),b=pe_inf_copa_time(ano,cperu_pares[grupo][i][1])')
    trocar('copa_peru_runtime.h','cperu_ids[i]<<14','pe_inf_copa_time(ano,i)<<14')
    trocar('tradicion_estado.h','tc_clubes[g][tc_mandos[g][j][0]]!=h || tc_clubes[g][tc_mandos[g][j][1]]!=b',
           'pe_inf_tradicion_time(janeiro?ano-1:ano,g,tc_mandos[g][j][0])!=h ||\n'
           '                     pe_inf_tradicion_time(janeiro?ano-1:ano,g,tc_mandos[g][j][1])!=b')
    trocar('tradicion_estado.h','tc_clubes[g][j]<<14','pe_inf_tradicion_time(ano,g,j)<<14')
    trocar('tradicion_runtime.h','tc_clubes[g][tc_mandos[g][j][lado]]',
           'pe_inf_tradicion_time(janeiro?ano-1:ano,g,tc_mandos[g][j][lado])')
    liga='liga3_runtime.h';a='static int liga3_grade(unsigned g,const uint32_t* times)\n{'
    trocar(liga,a,'#include "peru_liga3_grade.h"\n\n'+a+
           '\n  if (g<4 && pe_inf_publicado(orc_cal_year())) return pe_liga3_grade_oito(liga3_regs[g],times);')
    trocar(liga,'  const uint32_t* campo=rec_clubs(r);\n',
           '  const uint32_t* campo=rec_clubs(r);\n'
           '  if (pe_inf_publicado(orc_cal_year())) return pe_liga3_campo_oito(g,r,times);\n')
    trocar(liga,'  liga3_registrando=rid;\n  orc_list(rid,campo,n);',
           '  liga3_registrando=rid;\n'
           '  if (rid<LIGA3_BASE+4 && pe_inf_publicado(orc_cal_year())) {\n'
           '    unsigned char* r=get_rec(rid);\n'
           '    if (r) {uint32_t* meta=(uint32_t*)(r+0x30c);*meta=(*meta & ~0x7fu)|n;}\n'
           '  }\n  orc_list(rid,campo,n);')
    trocar(liga,'  unsigned n=g<4?liga3_larguras[g]:4;', '  unsigned n=liga3_largura(g,ano);')
    trocar(liga,'    unsigned n=liga3_larguras[g];','    unsigned n=liga3_largura(g,ano);',2)
    trocar(liga,'regionais[g],liga3_larguras[g]);','regionais[g],liga3_largura(g,ano));')


def receita_inscricoes(raw):
    ls=raw.decode().splitlines()
    p,=[i for i,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_dates ')]
    valores=list(map(int,ls[p].split()[2:]))
    i=0;adicoes=[]
    while i<len(valores):
        rid,n=valores[i:i+2];dias=valores[i+2:i+2+n];i+=2+n
        if 62976<=rid<=62979 and n==18:
            adicoes.extend([rid,14,*(dias[j*17//13] for j in range(14))])
    check(len(adicoes)==64,'Calendários históricos da Liga3 incompletos')
    ls[p]+=' '+' '.join(map(str,adicoes))
    sep='\r\n' if b'\r\n' in raw else '\n'
    return (sep.join(ls)+sep).encode()


def publicar(candidata,origem,fonte):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),'Selecione a candidata')
    mod=(candidata/'SiderAddons/modules',candidata/'FL26 Mod Studio/pack/modules')
    antes={p/DLL:(p/DLL).read_bytes() for p in mod}
    check(all(v==(origem/DLL).read_bytes() for v in antes.values()),'Composição precedente divergente')
    replay=subprocess.check_output([sys.executable,'-X','utf8','-B',DIR/'test_peru_inferiores.py',fonte],
                                   text=True,encoding='utf8')
    dll=(fonte/DLL).read_bytes()
    sider=candidata/'SiderAddons'
    mundo=sider/'livecpk/_FL26Brasil'
    cfg=(mundo/'fl26world.txt',sider/'modules/fl26world.txt')
    receitas={p:p.read_bytes() for p in cfg}
    check(receitas[cfg[0]]==receitas[cfg[1]],'Receitas anteriores divergentes')
    receita=receita_inscricoes(receitas[cfg[0]])
    controles=conferir_receita(fonte/DLL,receita)
    rel={**conferir(),'sha256_dll':sha256(dll).hexdigest(),'replay':replay.splitlines(),
         'sha256_receita':sha256(receita).hexdigest(),'controles':controles,
         'instalado':'Leitura dos direitos e aplicação conjunta de uma Liga2 de 18 e quatro grupos da Liga3 de oito, com campos autorizados de Copa Perú e Tradición.',
         'configuracao':'xline fl26_swiss_peru_inscritos 2027 <50 Team IDs da Copa Perú> <23 Team IDs da Tradición> em ordem dos potes e grupos.',
         'pendente':'A candidata conserva o campo de referência enquanto a FPF/LINFA não definir os campos e a edição de Liga3. A etapa departamental ainda precisa da integração.'}
    conf=candidata/'Conferencia/ordem2/peru-inscricoes.json'
    check(not conf.exists(),'Registro da virada já publicado')
    dados={**dict.fromkeys(antes,dll),**dict.fromkeys(cfg,receita)}
    dados[conf]=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(dados,{**antes,**receitas,conf:None}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('destino',type=Path,nargs='?')
    p.add_argument('origem',type=Path,nargs='?')
    p.add_argument('--publicar',type=Path)
    a=p.parse_args()
    if a.destino is None and a.origem is None and a.publicar is None:
        print(json.dumps(conferir(),ensure_ascii=False,indent=2))
    elif a.destino is None or a.origem is None:
        p.error('Informe destino e origem para compor ou publicar')
    elif a.publicar:
        print(publicar(a.destino.resolve(strict=True),a.origem.resolve(strict=True),a.publicar.resolve(strict=True)))
    else:
        compor(a.origem.resolve(strict=True),a.destino.resolve())
