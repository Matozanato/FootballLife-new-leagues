"""Instala a Copa Caliente no CID original e confere sua abertura no banco."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

from abertura import PROJECT, check, cid, index, table_dir, u32
from caliente import EDICAO, IDS, apurar
from caliente_integrar import CID, RIDS, campos, dia
from equador import conferir
from expandir import validate
from pacena import empacotar
from test_campos_seriados import testar

sys.path.insert(0,str(PROJECT/'expansao/brasil'))
from adesao_paulista import gravar


def bancada(candidata,palco,join):
    base=candidata/'SiderAddons'
    db=table_dir(base/'livecpk/_FL26Brasil')
    r,e=(db/(n+'.bin') for n in ('CompetitionRegulation','CompetitionEntry'))
    regs=index(r,'CompetitionRegulation')
    entradas=index(e,'CompetitionEntry')
    blocos=campos()
    ids=[t for b in blocos for t in b]
    check(len(set(ids))==34 and set(ids)<=index(db/'Team.bin','Team').keys(),'Inscritos da Copa Caliente inválidos')
    check(regs[543][9]==3 and cid(regs[543],8,2320)==CID and not set(RIDS)&regs.keys(),
          'Família de regulamentos da Copa Caliente divergente')
    orig=sorted((x for x in entradas.values() if cid(x,8,11)==CID),key=lambda x:x[9])
    check(len(orig)==32 and [x[9] for x in orig]==list(range(1,33)),'Inscrição anterior divergente')
    for i,tid in enumerate(ids,1):
        chave=u32(orig[i-1],4) if i<=32 else max(entradas)+1
        row=bytearray(orig[0])
        row[9]=i
        struct.pack_into('<II',row,0,tid,chave)
        entradas[chave]=bytes(row)
    cortes=[]
    for i,rid in enumerate(RIDS):
        row=bytearray(regs[226])
        row[8],row[2320]=CID&255,CID>>8
        row[11]=(row[11]&192)|17
        row[:8]=struct.pack('<4H',0,rid,0,0)
        regs[rid]=bytes(row)
        cortes.append([CID,2026,rid,i*17+1,17,34])
    alvo=table_dir(palco)
    alvo.mkdir(parents=True)
    for path,rows in ((r,regs),(e,entradas)):
        (alvo/path.name).write_bytes(empacotar(path,[rows[k] for k in sorted(rows)]))
    v=testar(join,palco,cortes,base/'modules/brasil_config.lua')
    check([x[6:] for x in v]==blocos,'Leitura da inscrição da Copa Caliente divergente')
    return {'cid':CID,'clubes':ids,'blocos':cortes,'abertura':apurar(),'fontes':EDICAO['fontes']}


def receita(raw,cortes):
    linhas=raw.decode('utf8').splitlines()
    i,=[i for i,l in enumerate(linhas) if l.startswith('league 226 ')]
    anterior=' cupall=1 cuptop=226 cuplow=344 cupn=32 '
    check(anterior in linhas[i],'Regra legada da Copa Caliente divergente')
    linhas[i]=linhas[i].replace(anterior,' ')
    i,=[i for i,l in enumerate(linhas) if l.startswith('jline fl26_join_chain_fields ')]
    campos=linhas[i].split()
    campos.remove('543')
    linhas[i]=' '.join(campos)
    i,=[i for i,l in enumerate(linhas) if l.startswith('dates 543 ')]
    del linhas[i]
    calendario,=[i for i,l in enumerate(linhas) if l.startswith('xline fl26_swiss_br_dates ')]
    partidas,=[i for i,l in enumerate(linhas) if l.startswith('xline fl26_swiss_br_fixture_days 2026 ')]
    for rid,letras in zip(RIDS,('ABCDE','FGHIJ'),strict=True):
        jogos=[j for g in letras for j in EDICAO['grupos'][g]['jogos']]
        dias={r:min(dia(j[1]) for j in jogos if j[0]==r) for r in (1,2,3)}
        linhas[calendario]+=' '+' '.join(map(str,(rid,3,*dias.values())))
        for r,d,a,b,*_ in jogos:
            exato=dia(d)
            if exato!=dias[r]:
                linhas[partidas]+=' '+' '.join(map(str,(rid,IDS[a],IDS[b],dias[r],exato)))
    linhas.extend('fieldblock '+' '.join(map(str,v)) for v in cortes)
    linhas.extend(('lphase 543 1567 5','lpname 1567 Fase de grupos · A a E',
                  'lphase 543 2591 5','lpname 2591 Fase de grupos · F a J'))
    nl='\r\n' if b'\r\n' in raw else '\n'
    return (nl.join(linhas)+nl).encode()


def publicar(candidata,fonte,anterior,join):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),
          'Use a candidata portátil de desenvolvimento')
    mod=candidata/'SiderAddons/modules'
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    editor=candidata/'FL26 Mod Studio/pack/modules'
    paths=(mod/'fl26world.txt',mundo/'fl26world.txt')
    raw=paths[0].read_bytes()
    check(raw==paths[1].read_bytes(),'Receitas da candidata divergem')
    dll='fl26brasil.dll'
    antes=(anterior/dll).read_bytes()
    check(all((p/dll).read_bytes()==antes for p in (mod,editor)),'DLL anterior à Copa Caliente divergente')
    dados=dict.fromkeys((mod/dll,editor/dll),(fonte/dll).read_bytes())
    with TemporaryDirectory(dir=fonte.parent) as tmp:
        palco=Path(tmp)/'banco'
        rel=bancada(candidata,palco,join)
        nova=receita(raw,rel['blocos'])
        conferir(fonte/dll,nova)
        for p in table_dir(mundo).glob('*.bin'):
            n=table_dir(palco)/p.name
            if n.is_file():
                dados[p]=n.read_bytes()
            else:
                shutil.copy2(p,n)
        (palco/'fl26world.txt').write_bytes(nova)
        validate(palco)
        replay=subprocess.run([sys.executable,'-X','utf8','-B',Path(__file__).with_name('test_caliente.py'),fonte],
                              check=True,capture_output=True,text=True,encoding='utf8',errors='replace').stdout
    dados.update(dict.fromkeys(paths,nova))
    rel['sha256']={'receita':sha256(nova).hexdigest(),'dll':sha256(dados[mod/dll]).hexdigest()}
    rel['replay']=replay.strip().splitlines()
    rel['projecao']='Inclui a elite e completa pela Liga 2, excluindo a filial. Distribui trocas em grupos com clubes das duas divisões e conserva a matriz de 2026 até a publicação dos potes e do calendário.'
    rel['pendencias']=['Ranking dinâmico e disciplina da LFPP','Sede e prorrogação no jogo',
                       'Crédito dos pontos na tabela anual e abertura da Recopa']
    rec=candidata/'Conferencia/ordem2/copa-caliente.json'
    dados[rec]=(json.dumps(rel,indent=2,ensure_ascii=False)+'\n').encode()
    return gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados})


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('candidata','fonte','anterior','join'):
        p.add_argument(k,type=Path)
    a=p.parse_args()
    print([x.name for x in publicar(*(x.resolve(strict=True) for x in vars(a).values()))])
