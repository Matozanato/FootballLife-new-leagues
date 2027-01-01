"""Prepara o campo departamental e os cruzamentos da Copa Perú."""
import json
import shutil
import struct
import sys

from abertura import PROJECT, check, cid, index, table_dir, u32, validate
from caliente_integrar import dia
from copa_peru import EDICAO, apurar
from copa_peru_clubes import IDS

sys.path.insert(0,str(PROJECT/'expansao/piramides'))
from pacena import empacotar
from test_campos_seriados import testar

CID=833
RIDS=tuple(range(62984,62990))
CHAVE=64008


def faixas():
    jogos={(a,b):(r,d) for r,d,a,b,*_ in EDICAO['cruces']}
    dados=[]
    for r in (1,2,3):
        pares=[(a,b,d) for rd,d,a,b,*_ in EDICAO['cruces'] if rd==r]
        for campo in (pares[:13],pares[13:]):
            dados.append([(IDS[a],IDS[b],dia(d),dia(jogos[b,a][1])) for a,b,d in campo])
    check(all(len(b)==(13 if i%2==0 else 12) and max(j[2] for j in b)<min(j[3] for j in b)
              for i,b in enumerate(dados)), 'Cortes de jogos desordenados')
    return dados


def receita(raw,cortes):
    linhas=raw.decode('utf8').splitlines()
    calendario,=[i for i,l in enumerate(linhas) if l.startswith('xline fl26_swiss_br_dates ')]
    partidas,=[i for i,l in enumerate(linhas) if l.startswith('xline fl26_swiss_br_fixture_days 2026 ')]
    for rid,jogos in zip(RIDS,faixas(),strict=True):
        ida,volta=(min(j[i] for j in jogos) for i in (2,3))
        linhas[calendario]+=' '+' '.join(map(str,(rid,2,ida,volta)))
        for a,b,x,y in jogos:
            for h,v,nominal,exato in ((a,b,ida,x),(b,a,volta,y)):
                if nominal!=exato:
                    linhas[partidas]+=' '+' '.join(map(str,(rid,h,v,nominal,exato)))
    linhas.append(f'league {RIDS[0]} cid={CID} region=96 country=151 conf=4 slot=206 tier=4 '
                  'promote=0 demote=0 clubs=26 legs=2 cal=1 kickoff=254 name=Copa Perú')
    linhas.extend('fieldblock '+' '.join(map(str,v)) for v in cortes)
    linhas.extend((f'lphase {RIDS[0]} {CHAVE} 2',f'lpname {CHAVE} Etapa Nacional · Eliminatorias'))
    sep='\r\n' if b'\r\n' in raw else '\n'
    return (sep.join(linhas)+sep).encode()


def montar(candidata,palco,join,cadastros):
    base=candidata/'SiderAddons'
    mundo=base/'livecpk/_FL26Brasil'
    pasta=table_dir(mundo)
    cadastro=table_dir(cadastros)
    nomes=('Competition','CompetitionRegulation','CompetitionEntry')
    paths=[pasta/(n+'.bin') for n in nomes]
    comps,regs,entradas=[index(p,n) for p,n in zip(paths,nomes,strict=True)]
    todos=(*RIDS,CHAVE)
    check(CID not in comps and not set(todos)&regs.keys(),'Faixa da Copa Perú ocupada')
    blocos=[[t for a,b,*_ in j for t in (a,b)] for j in faixas()[:2]]
    ids=[t for g in blocos for t in g]
    check(len(set(ids))==50 and set(ids)<=index(cadastro/'Team.bin','Team').keys(),'Clubes da Copa Perú ausentes')
    ct=bytearray(comps[441])
    ct[5],ct[7]=CID&255,CID>>8
    ct[8:]=b'PERU_COPA_NACIONAL'.ljust(len(ct)-8,b'\0')
    comps[CID]=bytes(ct)
    for rid,n in zip(todos,(26,24,26,24,26,24,32),strict=True):
        row=bytearray(regs[543 if rid==CHAVE else 344])
        row[8],row[2320]=CID&255,CID>>8
        row[:8]=struct.pack('<4H',0,rid,0,0)
        row[11]=(row[11]&192)|n
        row[20:135]='Copa Perú'.encode().ljust(115,b'\0')
        regs[rid]=bytes(row)
    plantilla=next(r for r in entradas.values() if cid(r,8,11)==441)
    base_id=max(entradas)
    for i,tid in enumerate(ids,1):
        row=bytearray(plantilla)
        row[8],row[9],row[11]=CID&255,i,CID>>8
        struct.pack_into('<II',row,0,tid,base_id+i)
        entradas[base_id+i]=bytes(row)
    cortes=[[CID,2026,RIDS[0],1,26,50],[CID,2026,RIDS[1],27,24,50]]
    destino=table_dir(palco)
    destino.mkdir(parents=True)
    for p,t in zip(paths,(comps,regs,entradas),strict=True):
        (destino/p.name).write_bytes(empacotar(p,[t[k] for k in sorted(t)]))
    for p in pasta.glob('*.bin'):
        if p not in paths:
            novo=cadastro/p.name
            shutil.copy2(novo if novo.is_file() else p,destino/p.name)
    (palco/'fl26world.txt').write_bytes(receita((cadastros/'fl26world.txt').read_bytes(),cortes))
    validate(palco)
    campos=testar(join,palco,cortes,base/'modules/brasil_config.lua')
    check([v[6:] for v in campos]==blocos,'Leitura da Copa Perú divergente')
    rel={'cid':CID,'clubes':ids,'blocos':cortes,'rids':todos,'historico':apurar(),'fontes':EDICAO['fontes']}
    (palco/'copa-peru.json').write_text(json.dumps(rel,ensure_ascii=False,indent=2)+'\n','utf8')
    return rel
