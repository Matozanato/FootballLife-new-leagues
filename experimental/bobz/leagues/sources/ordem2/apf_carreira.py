"""Calendário da Primera C paraguaia e abertura por mérito da edição anterior."""
import argparse
from collections import Counter
import ctypes
from _ctypes import FreeLibrary
from datetime import date
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from abertura import PROJECT,check,cid,index,table_dir,u32
from apf_c_clubes import CLUBES
from bezinha.montar import normalizar
from capacidade.piloto_grade_bezinha import adicionar_liga_pareada
from editor_modules import EditorModules
from expandir import KEYS,REC,validate

sys.path.insert(0,str(PROJECT/'expansao/piramides'))
from equador import conferir
from pacena import ZIG
from brasil.adesao_paulista import gravar

DIR=Path(__file__).resolve().parent
EDICAO=json.loads((DIR/'apf_c_2026.json').read_bytes())
CADASTROS={normalizar(n):tid for tid,n,_,extras in CLUBES for n in (n,*extras)}
IDS={n:CADASTROS[normalizar(n)] for n in EDICAO['clubes'] if n not in ('Pilcomayo','Fulgencio Yegros')}
IDS.update({'Pilcomayo':77725,'Fulgencio Yegros':77726})
RID=62464
CID=831
TIE=63488


def apurar():
    ordem=[r[0] for r in EDICAO['tabela']]
    check(len(ordem)==len(set(ordem))==len(IDS)==12,'Participantes da Primera C divergentes')
    coef={n:Fraction(p,j) for n,p,j,p24,p25,p26 in EDICAO['promedios'] if p==p24+p25+p26 and j>0}
    check(set(coef)==set(ordem),'Tabela de coeficientes incompleta')
    suspenso=min(coef,key=coef.get)
    check(ordem[:2]==['Pilcomayo','Fulgencio Yegros'] and suspenso=='General Díaz','Conclusão da edição divergente')
    return {'acessos':ordem[:2],'suspenso':suspenso,'descensos_da_b':{'Silvio Pettirossi':73537,'Sportivo Limpeño':73540},
            'coeficiente_do_suspenso':str(coef[suspenso]),'divergencias':EDICAO['divergencias']}


def calendario(projetar=False):
    ids=IDS.copy()
    fim=apurar()
    if projetar:
        ids.pop(fim['suspenso'])
        ids.update(zip(fim['acessos'],fim['descensos_da_b'].values(),strict=True))
    jogos=[(r,ids[a],ids[b],d) for r,a,b,_,_,d,*_ in EDICAO['partidas'] if a in ids and b in ids]
    n=len(ids)
    check(n==len(set(ids.values())) and Counter((a,b) for _,a,b,_ in jogos)==
          {(a,b):1 for a in ids.values() for b in ids.values() if a!=b},'Pares regulares incompletos')
    primeiro=date(2026,1,1)
    grade=[RID,n|0x300|(0x400 if n%2 else 0),22,len(jogos)]
    cal=[RID,22]
    desvios=[]
    for r in range(1,23):
        rodada=[(a,b,(date.fromisoformat(d)-primeiro).days) for inum,a,b,d in jogos if inum==r]
        check(len({t for a,b,_ in rodada for t in (a,b)})==2*len(rodada)==2*(n//2),'Rodada com clube repetido')
        nominal=min(d for _,_,d in rodada)
        cal.append(nominal)
        for a,b,d in rodada:
            grade.extend((r,a,b))
            if d!=nominal:
                desvios.extend((RID,a,b,nominal,d))
    return list(ids.values()),grade,cal,desvios


def receita(raw):
    _,grade,cal,desvios=calendario(True)
    linhas=raw.decode('utf8').splitlines()
    for prefix,dados in (('xline fl26_swiss_br_dates ',cal),('xline fl26_swiss_br_fixture_days ',desvios)):
        pos,=[i for i,l in enumerate(linhas) if l.startswith(prefix)]
        linhas[pos]+=' '+' '.join(map(str,dados))
    linhas.extend((f'league {RID} cid={CID} region=95 country=150 conf=4 slot=205 tier=4 above=343 '
                   f'promote=0 demote=0 clubs=11 legs=2 cal=1 kickoff={cal[2]} name=Primera C de Paraguay',
                   'xline fl26_swiss_brgrid '+' '.join(map(str,grade)),
                   f'lphase {RID} {TIE} 2', f'lpname {TIE} Partido de desempate'))
    nl='\r\n' if b'\r\n' in raw else '\n'
    return (nl.join(linhas)+nl).encode()


def bancada(candidata,saida):
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    db=table_dir(mundo)
    r=index(db/'CompetitionRegulation.bin','CompetitionRegulation')
    equipes=index(db/'Team.bin','Team')
    competicoes=index(db/'Competition.bin','Competition')
    nomes=('Competition','CompetitionRegulation','CompetitionEntry')
    clubes,*_=calendario(True)
    check(CID not in competicoes and RID not in r and TIE not in r,'A reserva da Primera C está ocupada')
    check(set(clubes)<=equipes.keys() and 78720 not in clubes,'Campo projetado divergente')
    outras={u32(e,0) for e in index(db/'CompetitionEntry.bin','CompetitionEntry').values() if cid(e,8,11) in (229,230,231)}
    check(not outras&set(clubes),'Clube inscrito em mais de uma divisão')
    loader=EditorModules(candidata/'FL26 Mod Studio/FL26ModStudio.exe')
    sys.meta_path.insert(0,loader)
    try:
        import leaguebuilder as lb
        import mkleague as mk
        lb.W.set_cid_wide(True)
        tabelas=[mk.load(db,n+'.bin') for n in nomes]
        modelo=competicoes[231][8:].split(b'\0',1)[0].decode()
        rid,tie=adicionar_liga_pareada(mk,tabelas,set(r)|{52224,54272,58368,60416},CID,95,
                                       'Primera C de Paraguay','PY_PRIMERA_C',clubes,modelo,4,r[13],2)
        check((rid,tie)==(RID,TIE),'O orçamento de RIDs diverge')
        for nome,t in zip(nomes[:2],tabelas[:2],strict=True):
            tam=REC[nome]
            t[:]=b''.join(sorted((t[i:i+tam] for i in range(0,len(t),tam)),key=KEYS[nome]))
        check(not saida.exists(),'Selecione uma bancada nova')
        mk.write_tables(saida,*tabelas)
    finally:
        sys.meta_path.remove(loader)
    for p in db.glob('*.bin'):
        dst=table_dir(saida)/p.name
        if not dst.exists():
            shutil.copy2(p,dst)
    (saida/'fl26world.txt').write_bytes(receita((mundo/'fl26world.txt').read_bytes()))
    for nome in nomes:
        a=index(db/(nome+'.bin'),nome)
        b=index(table_dir(saida)/(nome+'.bin'),nome)
        check(all(b.get(k)==v for k,v in a.items()),'Registro anterior alterado em '+nome)
    regs=index(table_dir(saida)/'CompetitionRegulation.bin','CompetitionRegulation')
    check(all(cid(regs[r],8,2320)==CID for r in (RID,TIE)),'Dono dos RIDs divergente')
    registros=index(table_dir(saida)/'CompetitionEntry.bin','CompetitionEntry')
    check([u32(t,0) for t in registros.values() if cid(t,8,11)==CID]==clubes,'Inscrição não releu os onze clubes')
    dll=ctypes.CDLL(str(candidata/'SiderAddons/modules/fl26brasil.dll'))
    try:
        for projecao in (False,True):
            _,grade,_,_=calendario(projecao)
            vetor=(ctypes.c_uint32*len(grade))(*grade)
            check(dll.fl26_swiss_brgrid(vetor,len(grade))==grade[3],'O módulo rejeitou a grade')
    finally:
        FreeLibrary(dll._handle)
    return {'cid':CID,'rid':RID,'rid_prova':TIE,'clubes':clubes}


def compor(anterior,fonte):
    shutil.copytree(anterior,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    shutil.copy2(DIR/'apf_primera_c.h',fonte/'apf_primera_c.h')
    p=fonte/'brasil_regional.h'
    s=p.read_text('utf8')
    a='#include "apf_copa_runtime.h"'
    check(s.count(a)==1,'Ponto nativo para a Primera C divergente')
    p.write_text(s.replace(a,a+'\n#include "apf_primera_c.h"'),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


def publicar(candidata,anterior,fonte):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),
          'Selecione a candidata portátil de desenvolvimento')
    mod=candidata/'SiderAddons/modules'
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    editor=candidata/'FL26 Mod Studio/pack/modules'
    caminhos=(mod/'fl26world.txt',mundo/'fl26world.txt')
    check(caminhos[0].read_bytes()==caminhos[1].read_bytes(),'Receitas divergentes')
    dll='fl26brasil.dll'
    antes=(anterior/dll).read_bytes()
    check(all((d/dll).read_bytes()==antes for d in (mod,editor)),'Origem da DLL divergente')
    dados=dict.fromkeys((mod/dll,editor/dll),(fonte/dll).read_bytes())
    with TemporaryDirectory(dir=fonte.parent) as tmp:
        etapa=Path(tmp)/'banco'
        rel=bancada(candidata,etapa)
        validate(etapa)
        rec=(etapa/'fl26world.txt').read_bytes()
        conferir(fonte/dll,rec)
        dados.update(dict.fromkeys(caminhos,rec))
        for n in ('Competition','CompetitionRegulation','CompetitionEntry'):
            p=table_dir(mundo)/(n+'.bin')
            dados[p]=(table_dir(etapa)/p.name).read_bytes()
        teste=DIR/'test_apf_c.py'
        replay=subprocess.run([sys.executable,'-X','utf8','-B',teste,fonte],check=True,capture_output=True,text=True,
                              encoding='utf8',errors='replace').stdout.strip()
    rel.update({'apuracao_2026':apurar(),'ensaios':replay.splitlines(),'fontes':EDICAO['fontes'],
                'projecao':'Onze clubes enquanto a admissão de Cristóbal Colón de Ñemby não é confirmada.',
                'pendencias':['Reinscrição B–C, suspensão por promedio e desempate integral'],
                'sha256':{'receita':sha256(dados[caminhos[0]]).hexdigest(),'dll':sha256(dados[mod/dll]).hexdigest()}})
    p=candidata/'Conferencia/ordem2/primera-c-paraguai.json'
    dados[p]=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados})


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bancada',nargs=2,type=Path,metavar=('CANDIDATA','SAIDA'))
    parser.add_argument('--compor',nargs=2,type=Path,metavar=('DLL_ANTERIOR','FONTE'))
    parser.add_argument('--publicar',nargs=3,type=Path,metavar=('CANDIDATA','ANTERIOR','FONTE'))
    args=parser.parse_args()
    if args.bancada:
        print(bancada(*(p.resolve() for p in args.bancada)))
    elif args.compor:
        compor(*(p.resolve() for p in args.compor))
    elif args.publicar:
        print([p.name for p in publicar(*(p.resolve(strict=True) for p in args.publicar))])
    else:
        print(json.dumps(apurar(),indent=2,ensure_ascii=False))
        print([{'clubes':len(t),'partidas':g[3],'rodadas':g[2]} for t,g,_,_ in (calendario(),calendario(True))])
