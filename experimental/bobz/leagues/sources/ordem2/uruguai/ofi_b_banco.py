"""Bancada dos 52 clubes da OFI B e releitura pelos leitores da candidata."""
import argparse
import json
from pathlib import Path
import shutil
import struct
import sys

from integrar_d import PROJECT, check, cid, index, table_dir
from ofi_b import B_SERIES_2, configurar
from torneios_ofi import A, B, CIDA, CIDB, CHAVE_A, CHAVE_B
from expandir import u32,validate

sys.path.insert(0,str(PROJECT/'expansao/piramides'))
from pacena import empacotar
from test_campos_seriados import testar


def receita(raw,blocos):
    linhas=raw.decode('utf8').splitlines()
    check(not any(l.startswith(f'league {B} ') for l in linhas),'OFI B já está inscrita')
    p,=[i for i,l in enumerate(linhas) if l.startswith('xline fl26_swiss_br_dates ')]
    for rid in (B,B_SERIES_2):
        linhas[p]+=' '+' '.join(map(str,(rid,6,*(121+7*r for r in range(6)))))
    linhas.extend('fieldblock '+' '.join(map(str,b)) for b in blocos)
    linhas.extend((f'league {B} cid={CIDB} region=97 country=152 conf=4 slot=207 tier=6 '
                   'promote=0 demote=0 clubs=14 legs=2 cal=1 kickoff=121 name=Copa Nacional de Clubes B',
                   f'lphase {B} {CHAVE_B} 2',f'lpname {CHAVE_B} Preliminar y fase de eliminación',
                   f'lphase {B} {B_SERIES_2} 5',f'lpname {B_SERIES_2} Series F a J'))
    sep='\r\n' if b'\r\n' in raw else '\n'
    return (sep.join(linhas)+sep).encode()


def montar(candidata,saida,join):
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    db=table_dir(mundo)
    nomes=('Competition','CompetitionRegulation','CompetitionEntry')
    caminhos=[db/(n+'.bin') for n in nomes]
    comps,regs,inscricoes=[index(p,n) for p,n in zip(caminhos,nomes,strict=True)]
    temporada=configurar()
    novo=temporada['cid']
    cortes=temporada['cortes']
    times=[c for _,g in cortes for c in g]
    check(novo not in comps and not set(r for r,_ in cortes)&regs.keys(), 'Reserva da OFI B ocupada')
    check(set(times)<=index(db/'Team.bin','Team').keys(),'Faltam equipes cadastradas')
    da_a=sorted((e for e in inscricoes.values() if cid(e,8,11)==CIDA),key=lambda e:e[9])
    check(len(da_a)==32 and not set(times)&{u32(e,0) for e in da_a},'Campos de ambas as divisões se sobrepõem')
    comp=bytearray(comps[CIDA]);comp[5],comp[7]=novo&255,novo>>8
    comp[8:]=b'URUGUAI_OFI_B'.ljust(len(comp)-8,b'\0')
    comps[novo]=bytes(comp)
    pos=1;init=max(inscricoes);blocos=[]
    for rid,g in cortes:
        row=bytearray(regs[CHAVE_A if rid==CHAVE_B else A]);row[8],row[2320]=novo&255,novo>>8
        row[:8]=struct.pack('<4H',0,rid,0,0)
        row[11]=(row[11]&192)|len(g)
        rotulo='Copa Nacional de Clubes B'
        row[20:135]=rotulo.encode().ljust(115,b'\0')
        regs[rid]=bytes(row)
        blocos.append([novo,2026,rid,pos,len(g),52])
        for t in g:
            row=bytearray(da_a[0]);row[8],row[11]=novo&255,novo>>8;row[9]=pos
            struct.pack_into('<II',row,0,t,init+pos)
            inscricoes[init+pos]=bytes(row)
            pos+=1
    destino=table_dir(saida)
    destino.mkdir(parents=True,exist_ok=False)
    for p,tab in zip(caminhos,(comps,regs,inscricoes),strict=True):
        (destino/p.name).write_bytes(empacotar(p,[tab[k] for k in sorted(tab)]))
    for p in db.glob('*.bin'):
        if p not in caminhos:
            shutil.copy2(p,destino/p.name)
    (saida/'fl26world.txt').write_bytes(receita((mundo/'fl26world.txt').read_bytes(),blocos))
    validate(saida)
    prova=testar(join,saida,blocos,candidata/'SiderAddons/modules/brasil_config.lua')
    check([v[6:] for v in prova]==[g for _,g in cortes],'Releitura da OFI B divergente')
    rel={**temporada,'blocos':blocos,'controle':'Leituras WESYS e de carreira das três faixas'}
    (saida/'ofi-b-inscricao.json').write_text(json.dumps(rel,ensure_ascii=False,indent=2)+'\n','utf8')
    return blocos


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('candidata','saida','join'):
        p.add_argument(arg,type=Path)
    print(montar(*(x.resolve() for x in vars(p.parse_args()).values())))
