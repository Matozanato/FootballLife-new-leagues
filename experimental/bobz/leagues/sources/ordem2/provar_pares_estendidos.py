"""Exercita dois pares fora dos múltiplos de 1024 em uma cópia de bancada."""
import argparse
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

from abertura import PROJECT,check,cid,index,table_dir,u32
from expandir import validate

DIR=Path(__file__).resolve().parent
for path in (PROJECT/'expansao/capacidade',PROJECT/'expansao/piramides'):
    sys.path.insert(0,str(path))
from pacena import ZIG,empacotar
from equador import conferir
from test_busca_regulamentos import ensaiar
sys.path.insert(0,str(DIR/'uruguai'))
from test_nativo import preparar_fonte

PARES=((62976,64000),(62977,64001))


def montar(candidata,palco):
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    db=table_dir(mundo)
    nomes=('Competition','CompetitionRegulation','CompetitionEntry')
    caminhos=[db/(n+'.bin') for n in nomes]
    comps,regs,entradas=[index(p,n) for p,n in zip(caminhos,nomes,strict=True)]
    nomes_mundo=(mundo/'fl26world.txt').read_text('utf8').splitlines()
    antes={r:bytes(v) for r,v in regs.items()}
    ensaios=[]
    for (r,c),oc,old,novo in zip(PARES,(221,831),(223,62464),(832,833),strict=True):
        check(novo not in comps and not {r,c}&regs.keys(),'IDs da bancada estão ocupados')
        modelo=regs[old]
        dono=cid(modelo,8,2320)
        check(dono==oc,'Liga de referência mudou')
        campo=sorted((e for e in entradas.values() if cid(e,8,11)==dono),key=lambda e:e[9])
        n=len(campo)
        ids=[u32(e,0) for e in campo]
        check(n in (11,16) and len(set(ids))==n,'Elenco de clubes de referência diverge')
        comp=bytearray(comps[dono]);comp[5],comp[7]=novo&255,novo>>8
        comp[8:]=f'OFICINA_PAR_{novo}'.encode().ljust(len(comp)-8,b'\0')
        comps[novo]=bytes(comp)
        for key,t,vagas in ((r,modelo,n),(c,regs[63488],2)):
            row=bytearray(t);row[8],row[2320]=novo&255,novo>>8
            row[11]=(row[11]&192)|vagas
            row[:8]=struct.pack('<4H',0,key,0,0)
            regs[key]=bytes(row)
        start=max(entradas)
        for i,e in enumerate(campo,1):
            row=bytearray(e);row[8],row[11]=novo&255,novo>>8
            struct.pack_into('<I',row,4,start+i)
            entradas[start+i]=bytes(row)
        g,=[l.split()[2:] for l in nomes_mundo if l.startswith(f'xline fl26_swiss_brgrid {old} ')]
        grade=[r,*map(int,g[1:])]
        nome=f'Torneio de bancada {novo}'
        country,region=(145,93) if n==16 else (150,95)
        nomes_mundo.extend((f'league {r} cid={novo} region={region} country={country} conf=4 slot=205 tier=4 '
                            f'promote=0 demote=0 clubs={n} legs=2 cal=1 kickoff=15 name={nome}',
                            'xline fl26_swiss_brgrid '+' '.join(map(str,grade)),
                            'xline fl26_swiss_brregional '+' '.join(map(str,(r,c,2026,2,15,grade[3],1,1,n,*ids,341,348,1,1,2))),
                            f'lphase {r} {c} 2'))
        ensaios.append((r,c,novo,ids,grade))
    alvo=table_dir(palco)
    alvo.mkdir(parents=True)
    for p,t in zip(caminhos,(comps,regs,entradas),strict=True):
        (alvo/p.name).write_bytes(empacotar(p,[t[r] for r in sorted(t)]))
    for p in db.glob('*.bin'):
        if p not in caminhos:
            shutil.copy2(p,alvo/p.name)
    (palco/'fl26world.txt').write_text('\n'.join(nomes_mundo)+'\n','utf8')
    validate(palco)
    novos=index(alvo/caminhos[1].name,'CompetitionRegulation')
    check(all(novos[r]==v for r,v in antes.items()),'A bancada alterou um regulamento da candidata')
    return ensaios,list(novos)


def comprovar(candidata,exe,brasil,join,saida):
    provas,regs=montar(candidata,saida/'mundo')
    ensaiar(exe,candidata,regs)
    for modelo,arq in ((brasil,'fl26swiss.c'),(join,'fl26join.c')):
        origem=saida/modelo.name
        shutil.copytree(modelo,origem,ignore=shutil.ignore_patterns('*.dll','*.o','*.lib'))
        shutil.copy2(DIR/'pares_estendidos.h',origem/'regulamentos.h')
        nome='fl26brasil.dll' if arq=='fl26swiss.c' else 'fl26join.dll'
        subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o',nome,arq,'-lkernel32'],
                       cwd=origem,check=True)
        if arq=='fl26swiss.c':
            conferir(origem/nome,(saida/'mundo/fl26world.txt').read_bytes())
            with TemporaryDirectory(dir=saida) as tmp:
                escritor=Path(tmp)/'grade.exe'
                subprocess.run([ZIG,'cc','-O2','-I',origem,DIR/'prova_peru.c','-o',escritor],check=True)
                for r,_,_,_,g in provas:
                    subprocess.run([escritor,str(r)],input=' '.join(map(str,g)),text=True,check=True)
    rel={'regulamentos_nativos':len(regs),'pares':[
        {'liga':r,'mata_mata':c,'cid':cid,'clubes':ids,'jogos':grade[3]} for r,c,cid,ids,grade in provas],
        'complementos':encerramentos(saida,saida/brasil.name,saida/join.name,candidata/'SiderAddons/modules'),
        'pendente':['Menu e montagem do campo completo no executável','Aplicação dos acessos no calendário ativo do jogo']}
    (saida/'capacidade-pares-estendidos.json').write_text(json.dumps(rel,indent=2,ensure_ascii=False)+'\n','utf8')
    return rel


def encerramentos(saida,brasil,join,modulos):
    with TemporaryDirectory(dir=saida) as tmp:
        etapa=Path(tmp)
        fonte=etapa/'brasil'
        preparar_fonte(brasil,fonte)
        teste=etapa/'pares.exe'
        subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined','-I',fonte,
                        '-I',join,DIR/'test_pares_estendidos.c','-o',teste,'-lkernel32'],check=True)
        linhas=(saida/'mundo/fl26world.txt').read_text('utf8').splitlines()
        entrada=[]
        for rid,_ in PARES:
            for fun in ('fl26_swiss_brgrid','fl26_swiss_brregional'):
                n,=[l.split()[2:] for l in linhas if l.startswith(f'xline {fun} {rid} ')]
                entrada.extend((len(n),*n))
        campeonatos=subprocess.run([teste],input=' '.join(map(str,entrada)),text=True,check=True,capture_output=True,
                                   encoding='utf8',errors='replace').stdout.splitlines()
        perf=PROJECT/'.work/exp-capacidade-rid/edicao-pares/perf_match'
        src=etapa/'perf'
        shutil.copytree(perf,src,ignore=shutil.ignore_patterns('*.dll','*.exe','*.o','*.lib'))
        shutil.copy2(DIR/'pares_estendidos.h',src/'regulamentos.h')
        runner=src/'test_perf_041.c'
        s=runner.read_text('utf8')
        a='4096,62464,63488};'
        b='i==1 || i==3 || i==5 ? 2u : 1u;'
        check(s.count(a)==s.count(b)==1,'Caso de regressão de desempenho divergente')
        runner.write_text(s.replace(a,'4096,62464,63488,62976,64000,62977,64001};').replace(
            b,'i==1 || i==3 || i==5 || i==7 || i==9 ? 2u : 1u;'),'utf8')
        exe=src/'perf.exe'
        subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-mavx2','-fno-sanitize=undefined',
                        runner,'-o',exe,'-lkernel32'],cwd=src,check=True)
        result=subprocess.run([exe,modulos/'fl26match.dll',modulos/'fl26swiss.dll'],text=True,check=False,
                              capture_output=True,encoding='utf8',errors='replace',cwd=src)
        check(result.returncode==0,'O contador isolado falhou. '+result.stderr.strip())
    return {'viradas':campeonatos,'contador':result.stdout.strip()}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('candidata','executavel','brasil','join','saida'):
        p.add_argument(k,type=Path)
    a=p.parse_args()
    print(comprovar(*(p.resolve() for p in vars(a).values())))
