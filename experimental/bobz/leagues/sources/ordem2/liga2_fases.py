"""Inscreve os grupos finais e os quatro caminhos do playoff peruano."""
import argparse
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
from tempfile import TemporaryDirectory

from abertura import validate
from liga2 import apurar
from liga2_carreira import CID,EDICAO,IDS,PROJECT,RID,check,gravar,index,table_dir
from equador import conferir
from pacena import empacotar

FASES=(1368,2392,3416,4440,5464)
CHAVE=6488
ORIGEM=Path(__file__).resolve().parent
ROTULOS=('Campeonato A','Campeonato B','Campeonato C','Descenso A','Descenso B')
SEMENTES=((1,259,4,262),(257,3,260,6),(2,258,5,261),(7,264,9),(263,8,265))
JANELAS=('2026-09-25','2026-10-07','2026-10-10','2026-10-16','2026-10-23','2026-10-30')


def dia(iso):
    return (date.fromisoformat(iso)-date(2026,1,1)).days


def configurar():
    linhas,datas,desvios=[],[],[]
    for reg,nome,sementes in zip(FASES,ROTULOS,SEMENTES,strict=True):
        n=len(sementes)
        jogos=[dict(j) for j in EDICAO['jogos'] if j['fase']=='Grupo '+nome]
        sem_datas=iter((1,3,5,6))
        for j in jogos:
            if not j['rodada']:
                r=next(sem_datas)
                j.update(rodada=r,dia=JANELAS[r-1])
        cal=[min(dia(j['dia']) for j in jogos if j['rodada']==r) for r in range(1,7)]
        grade=[reg,n|0x300|(0x400 if n==3 else 0),6,n*(n-1)]
        for r in range(1,7):
            rs=[j for j in jogos if j['rodada']==r]
            check(len(rs)==n//2,'Rodada incompleta em '+nome)
            for j in rs:
                a,b=map(IDS.get,j['clubes'])
                d=dia(j['dia'])
                grade.extend((r,a,b))
                if d!=cal[r-1]:
                    desvios.extend((reg,a,b,cal[r-1],d))
        linhas+=['xline fl26_swiss_brgrid '+' '.join(map(str,grade)),
                 'xline fl26_swiss_brstate_pool '+' '.join(map(str,(RID,reg,cal[0],6,2026,*sementes))),
                 f'lphase {RID} {reg} 5',f'lpname {reg} {nome}']
        datas.extend((reg,6,*cal))
    grupos=[tuple(IDS[r[0]] for r in EDICAO['tabelas'][g]) for g in ('Grupo 1','Grupo 2')]
    chave=[RID,CHAVE,2026,2,85,144,2,3,*[v for g in grupos for v in (9,*g)],
           dia('2026-11-14'),dia('2026-11-22'),2,4,1,3,2,
           dia('2026-11-29'),dia('2026-12-06'),2,0x8001,0x8002,0x4001,0x4002,
           dia('2026-12-13'),0,1,0x4001,0x8002]
    linhas+=['xline fl26_swiss_brregional '+' '.join(map(str,chave)),
             f'lphase {RID} {CHAVE} 2',f'lpname {CHAVE} Play-offs de ascenso']
    return linhas,datas,desvios


def compor(anterior,fonte):
    shutil.copytree(anterior,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    alteracoes={
        'brasil_grid.h':{'|| fl27_new_league(value);':'|| fl27_new_league(value) || (value>=1368 && value<=5464 && (value&1023)==344);'},
        'brasil_regional.h':{
            'static void pc_ordena_grupo(br_row_t* g,unsigned n);':
                'static void pc_ordena_grupo(br_row_t* g,unsigned n);\n'
                'static int pe2_pool(uint16_t);\nstatic int pe2_ordem(br_row_t*,int,const uint16_t*,int,int);',
            '|| co || ven || ven2 || metro ||':
                '|| co || ven || ven2 || metro || (v[0]==344 && v[1]==6488 && v[3]==BRREG_STATE && v[5]==144 && v[6]==2 && v[7]==3) ||',
            '  int auf = auf_c_pool(v,n);':'  int auf = auf_c_pool(v,n);\n'
                '  int pe=v && n>=8 && v[0]==344 && pe2_pool(v[1]) && n==(v[1]>=4440?8:9) && v[3]==6;',
            '(!auf && n!=9 && n!=11)':'(!auf && !pe && n!=9 && n!=11)',
            '(!auf && v[1] > 1022':'(!auf && !pe && v[1] > 1022',
            '(v[3] != (unsigned)n - 6 && v[3] != 2 * ((unsigned)n - 6))':
                '(!pe && v[3] != (unsigned)n - 6 && v[3] != 2 * ((unsigned)n - 6))',
            '    else if (!ec) br_sort(groups[g], count);':
                '    else if (config->league==344) {\n'
                '      if (!pe2_ordem(groups[g],count,&config->league,1,year) && groups[g][0].played==16) return 0;\n'
                '    } else if (!ec) br_sort(groups[g], count);',
            'pool->reg!=AUF_C_FINAL && !ec_fonte(pool->reg)':
                'pool->reg!=AUF_C_FINAL && !ec_fonte(pool->reg) && !pe2_pool(pool->reg)',
            '#include "primera_c_native.h"':'#include "primera_c_native.h"\n#include "liga2_finais.h"',
            '      if (pc_config(config)) valid=pc_series(config,r,ranks,previous,pairings);':
                '      if (config->cup==PE2_CHAVE) valid=pe2_chaves(config,r,ranks,previous,eliminated,pairings);\n'
                '      else if (pc_config(config)) valid=pc_series(config,r,ranks,previous,pairings);',
            '              (!pc_config(config) && brreg_results(config, r, &champion, 0))) {':
                '              (!pc_config(config) && brreg_results(config, config->cup==PE2_CHAVE?1:r, primera_c, 0) &&\n'
                '               (champion=primera_c[0]))) {',
            '  for (unsigned t = 0; t < ties; t++) {\n    if (reg != brcup.reg)':
                '  const int inicio=first, volta=second;\n'
                '  for (unsigned t = 0; t < ties; t++) {\n'
                '    first=inicio+(reg==6488 && kind==0x33 && t==1);\n'
                '    second=volta+(reg==6488 && kind==0x34 && t==1 ? 2 : 0);\n'
                '    if (reg != brcup.reg)',
            'field, ties * 2, first, second, dates, label':'field, ties * 2, inicio, volta, dates, label',
        },
    }
    for nome,trechos in alteracoes.items():
        arq=fonte/nome
        s=arq.read_text('utf8')
        for a,b in trechos.items():
            check(s.count(a)==1,'Ponto de composição divergente: '+a)
            s=s.replace(a,b)
        arq.write_text(s,'utf8')
    shutil.copy2(ORIGEM/'liga2_finais.h',fonte/'liga2_finais.h')
    subprocess.run([PROJECT/'.work/zig-0.15.2/ziglang/zig.exe','cc','-shared','-target','x86_64-windows-gnu',
                    '-O2','-s','-o','fl26brasil.dll','fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


def publicar(candidata,anterior,fonte):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),'Use a candidata de desenvolvimento')
    mod=candidata/'SiderAddons/modules'
    editor=candidata/'FL26 Mod Studio/pack/modules'
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    regs_path=table_dir(mundo)/'CompetitionRegulation.bin'
    receitas=(mod/'fl26world.txt',mundo/'fl26world.txt')
    alvos=(mod/'fl26brasil.dll',editor/'fl26brasil.dll')
    check(all(p.read_bytes()==(anterior/p.name).read_bytes() for p in alvos),'Composição anterior divergente')
    raw=receitas[0].read_bytes()
    check(raw==receitas[1].read_bytes(),'Receitas divergentes')
    texto=raw.decode('utf8').splitlines()
    finais,datas,desvios=configurar()
    for prefix,extra in (('xline fl26_swiss_br_dates ',datas),('xline fl26_swiss_br_fixture_days ',desvios)):
        pos,=[i for i,v in enumerate(texto) if v.startswith(prefix)]
        texto[pos]+=' '+' '.join(map(str,extra))
    texto.extend(finais)
    nl='\r\n' if b'\r\n' in raw else '\n'
    receita=(nl.join(texto)+nl).encode()
    dll=fonte/'fl26brasil.dll'
    provas=conferir(dll,receita)
    regs=index(regs_path,'CompetitionRegulation')
    existentes=set((*FASES,CHAVE))&regs.keys()
    check(not existentes,'RIDs da Liga2 ocupados')
    regs=regulamentos(regs)
    dados={regs_path:empacotar(regs_path,[regs[r] for r in sorted(regs)])}
    validar_banco(regs_path,dados[regs_path],receita,fonte.parent)
    dados.update(dict.fromkeys(receitas,receita))
    dados.update(dict.fromkeys(alvos,dll.read_bytes()))
    rel={'grupos':dict(zip(FASES,ROTULOS,strict=True)),'chave':CHAVE,'jogos_de_grupo':48,'jogos_de_chave':9,
         'apuracao':apurar(),'validacao':provas,'sha256':sha256(dll.read_bytes()).hexdigest(),
         'pendencias':'Virada de Liga1 e Liga3, fair play, W.O. automático e inscrições anuais por região.'}
    p=candidata/'Conferencia/ordem2/liga2-fases-finais.json'
    dados[p]=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


def regulamentos(regs):
    for rid,n in zip((*FASES,CHAVE),(4,4,4,3,3,4),strict=True):
        r=bytearray(regs[RID if rid!=CHAVE else 1359]); r[11]=(r[11]&192)|n
        r[:8]=struct.pack('<4H',0,rid,0,0)
        r[8],r[2320]=CID&255,CID>>8
        regs[rid]=bytes(r)
    return regs


def validar_banco(path,dados,receita,bancada):
    with TemporaryDirectory(dir=bancada) as tmp:
        stage=Path(tmp)
        db=table_dir(stage)
        db.mkdir(parents=True)
        for p in path.parent.glob('*.bin'):
            if p!=path:
                shutil.copy2(p,db/p.name)
        (db/path.name).write_bytes(dados)
        (stage/'fl26world.txt').write_bytes(receita)
        validate(stage)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('anterior',type=Path)
    p.add_argument('fonte',type=Path)
    p.add_argument('--publicar',type=Path)
    a=p.parse_args()
    anterior=a.anterior.resolve(strict=True)
    fonte=a.fonte.resolve()
    print(publicar(a.publicar.resolve(strict=True),anterior,fonte) if a.publicar else compor(anterior,fonte))
