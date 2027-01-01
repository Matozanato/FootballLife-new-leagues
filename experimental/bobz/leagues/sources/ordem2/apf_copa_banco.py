"""Bancada de inscrição da Copa Paraguay sem ampliar o número de CIDs."""
import argparse
import json
from pathlib import Path
import struct
import sys

from abertura import PROJECT,check,cid,index,table_dir,u32
from apf_carreira import IDS as C
from apf_ufi_clubes import CLUBES
from copa_paraguai import EDICAO,TRIANGULARES,apurar
from bezinha.montar import normalizar

sys.path.insert(0,str(PROJECT/'expansao/piramides'))
from pacena import empacotar
from test_campos_seriados import testar

CID=439
RIDS=(1565,2589,4637,5661,3613,541)
IDS={**C,**{a:tid for tid,n,_,extras in CLUBES for a in (n,*extras)}}
IDS.update({
    'Cerro Porteño':1260,'Olimpia':1261,'Libertad':2198,'Recoleta':73502,'Guaraní':73503,
    'Nacional':73504,'Rubio Ñu':73505,'2 de Mayo':73506,'Sportivo Ameliano':73507,
    'Sportivo Luqueño':73508,'San Lorenzo':73509,'Sportivo Trinidense':73510,
    '12 de Junio':73511,'3 de Noviembre':73512,'Atlético Tembetary':73513,'Benjamín Aceval':73514,
    'Deportivo Capiatá':73515,'Deportivo Santaní':73516,'Fernando de la Mora':73517,'General Caballero JLM':73518,
    'Sol de América':73519,'Sportivo Carapeguá':73520,'Encarnación':73521,'Guaireña':73522,'Independiente':73523,
    'Paraguarí':73524,'Resistencia':73525,'Tacuary':73526,'12 de Octubre (Itauguá)':73527,
    '12 de Octubre SD':73528,'24 de Setiembre':73529,'3 de Febrero FBC':73530,'Atlántida':73531,
    '29 de Setiembre':73532,'Atlético Colegiales':73533,'Olimpia (Itá)':73534,'Presidente Hayes':73535,'River Plate':73536,
    'Silvio Pettirossi':73537,'Sport Colombia':73538,'Sportivo Iteño':73539,'Sportivo Limpeño':73540,
    'Cristóbal Colón (JAS)':73541,'Martín Ledesma':73542,'1º de Marzo':73543,'Capitán Figari':78722,
})
NORMAL={normalizar(k):v for k,v in IDS.items()}


def campos():
    fase=EDICAO['partidas']['abertura']
    fase=sorted((j for j in fase if not any(set(j[:2])<=set(t) for t in TRIANGULARES)),key=lambda j:int(j[8].split('.')[1]))
    check(len(fase)==20,'A primeira fase exige vinte chaves e dois triangulares')
    orig=apurar()
    nomes=[*[tuple(n for j in seq for n in j[:2]) for seq in (fase[:10],fase[10:])],*TRIANGULARES,
           orig['suplementares'],orig['entrada_honor']]
    campos=[[NORMAL[normalizar(n)] for n in campo] for campo in nomes]
    check(sum(map(len,campos))==len({t for campo in campos for t in campo})==74,'Clubes da Copa não são distintos')
    return campos


def bancada(candidata,saida,join):
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    db=table_dir(mundo)
    r,e=(db/(n+'.bin') for n in ('CompetitionRegulation','CompetitionEntry'))
    regs=index(r,'CompetitionRegulation')
    entradas=index(e,'CompetitionEntry')
    participantes=campos()
    ids=[t for g in participantes for t in g]
    check(set(ids)<=index(db/'Team.bin','Team').keys(),'Faltam cadastros de equipes')
    check(regs[541][9]==3 and cid(regs[541],8,2320)==CID and not set(RIDS[:-1])&regs.keys(),
          'A família de regulamentos da Copa diverge')
    campo=sorted((x for x in entradas.values() if cid(x,8,11)==CID),key=lambda x:x[9])
    check(len(campo)==44,'Inscrição de origem da Copa diverge')
    for i,tid in enumerate(ids,1):
        chave=u32(campo[i-1],4) if i<=44 else max(entradas)+1
        row=bytearray(campo[0]); row[9]=i
        struct.pack_into('<II',row,0,tid,chave)
        entradas[chave]=bytes(row)
    pos=1;cortes=[]
    for rid,times in zip(RIDS,participantes,strict=True):
        row=bytearray(regs[225 if rid in (3613,4637,5661) else 541]); row[8],row[2320]=CID&255,CID>>8
        row[11]=(row[11]&192)|len(times)
        row[:8]=struct.pack('<4H',0,rid,0,0)
        regs[rid]=bytes(row)
        cortes.append([CID,2026,rid,pos,len(times),74])
        pos+=len(times)
    alvo=table_dir(saida)
    alvo.mkdir(parents=True)
    for p,tabela in ((r,regs),(e,entradas)):
        (alvo/p.name).write_bytes(empacotar(p,[tabela[k] for k in sorted(tabela)]))
    vetores=testar(join,saida,cortes,candidata/'SiderAddons/modules/brasil_config.lua')
    check([v[6:] for v in vetores]==participantes,'A leitura de campo difere dos inscritos')
    rel={'cid':CID,'clubes':ids,'blocos':cortes,'apurar':apurar(),'fontes':EDICAO['fontes']}
    (saida/'inscricao-copa-paraguai.json').write_text(json.dumps(rel,ensure_ascii=False,indent=2)+'\n','utf8')
    return {k:rel[k] for k in ('cid','blocos')}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for nome in ('candidata','saida','join'):
        p.add_argument(nome,type=Path)
    a=p.parse_args()
    print(bancada(a.candidata.resolve(strict=True),a.saida.resolve(),a.join.resolve(strict=True)))
