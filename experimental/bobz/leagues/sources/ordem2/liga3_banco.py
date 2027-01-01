"""Prepara os cortes físicos e o calendário da Liga3 peruana."""
import json
import shutil
import struct
import sys

from abertura import PROJECT, check, cid, index, table_dir, u32, validate
from caliente_integrar import dia
from liga3 import EDICAO, apurar
from liga3_clubes import IDS

sys.path.insert(0,str(PROJECT/'expansao/piramides'))
from pacena import empacotar
from test_campos_seriados import testar

CID=832
REGIONAIS=tuple(range(62976,62980))
FINAIS=tuple(range(62980,62984))
CHAVE=64000


def grupos():
    return [[IDS[l[0]] for l in t] for t in EDICAO['regional']['tabelas']]


def receita(raw,cortes):
    linhas=raw.decode('utf8').splitlines()
    calendario,=[i for i,l in enumerate(linhas) if l.startswith('xline fl26_swiss_br_dates ')]
    partida,=[i for i,l in enumerate(linhas) if l.startswith('xline fl26_swiss_br_fixture_days 2026 ')]
    for fase,letras,rids,rodadas in (
        ('regional','1234',REGIONAIS,18),('final','ABCD',FINAIS,6)):
        for g,rid in zip(letras,rids,strict=True):
            jogos=[j for j in EDICAO[fase]['partidas'] if j[1]==g]
            dias={r:min(dia(j[2]) for j in jogos if j[0]==r and j[2]) for r in range(1,rodadas+1)}
            linhas[calendario]+=' '+' '.join(map(str,(rid,rodadas,*dias.values())))
            if fase=='regional':
                for r,_,data,a,b,*_ in jogos:
                    if data and dias[r]!=dia(data):
                        linhas[partida]+=' '+' '.join(map(str,(rid,IDS[a],IDS[b],dias[r],dia(data))))
    linhas.append(f'league {REGIONAIS[0]} cid={CID} region=96 country=151 conf=4 slot=206 tier=3 '
                  'promote=0 demote=0 clubs=9 legs=2 cal=1 kickoff=149 above=344 name=Liga3 Perú')
    linhas.extend('fieldblock '+' '.join(map(str,v)) for v in cortes)
    for i,rid in enumerate(REGIONAIS[1:],2):
        linhas.extend((f'lphase {REGIONAIS[0]} {rid} 5',f'lpname {rid} Fase Regional · Grupo {i}'))
    for letra,rid in zip('ABCD',FINAIS,strict=True):
        linhas.extend((f'lphase {REGIONAIS[0]} {rid} 5',f'lpname {rid} Fase Final · Grupo {letra}'))
    linhas.extend((f'lphase {REGIONAIS[0]} {CHAVE} 2',f'lpname {CHAVE} Play-Offs'))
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
    todos=(*REGIONAIS,*FINAIS,CHAVE)
    check(CID not in comps and not set(todos)&regs.keys(),'Faixa da Liga3 ocupada')
    blocos=grupos()
    ids=[t for g in blocos for t in g]
    check(len(set(ids))==37 and set(ids)<=index(cadastro/'Team.bin','Team').keys(),'Clubes da Liga3 ausentes')
    ct=bytearray(comps[233])
    ct[5],ct[7]=CID&255,CID>>8
    ct[8:]=b'PERU_LIGA3'.ljust(len(ct)-8,b'\0')
    comps[CID]=bytes(ct)
    for i,(rid,n) in enumerate(zip(todos,(*map(len,blocos),4,4,4,4,8),strict=True)):
        row=bytearray(regs[6488 if rid==CHAVE else 344])
        row[8],row[2320]=CID&255,CID>>8
        row[:8]=struct.pack('<4H',0,rid,0,0)
        row[11]=(row[11]&192)|n
        rotulo='Liga3 Perú'
        if rid in FINAIS:rotulo+=f' · Fase Final {chr(65+i-4)}'
        elif rid in REGIONAIS[1:]:rotulo+=f' · Grupo {i+1}'
        row[20:135]=rotulo.encode().ljust(115,b'\0')
        regs[rid]=bytes(row)
    plantilla=next(r for r in entradas.values() if cid(r,8,11)==233)
    base_id=max(entradas)
    for i,tid in enumerate(ids,1):
        row=bytearray(plantilla)
        row[8],row[9],row[11]=CID&255,i,CID>>8
        struct.pack_into('<II',row,0,tid,base_id+i)
        entradas[base_id+i]=bytes(row)
    pos=1;cortes=[]
    for rid,lista in zip(REGIONAIS,blocos,strict=True):
        n=len(lista)
        cortes.append([CID,2026,rid,pos,n,37])
        pos+=n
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
    check([v[6:] for v in campos]==blocos,'A leitura da Liga3 diverge do campo')
    rel={'cid':CID,'clubes':ids,'blocos':cortes,'rids':todos,'historico':apurar(),'fontes':EDICAO['fontes']}
    (palco/'liga3.json').write_text(json.dumps(rel,ensure_ascii=False,indent=2)+'\n','utf8')
    return rel
