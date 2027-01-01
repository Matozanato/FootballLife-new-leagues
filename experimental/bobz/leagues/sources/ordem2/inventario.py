"""Lê a candidata para identificar as competições domésticas e suas inscrições de abertura."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from expandir import RECIPE, check, cid, index, read_world, table_dir, u32

PAISES=('Argentina','Bolívia','Brasil','Chile','Colômbia','Equador','Paraguai','Peru','Uruguai','Venezuela')
PREFIXOS=(('ARGENTINA_','ARG_','AR_'),None,('BRAZIL_','BR_'),'CHILE_','COLOMBIA_',
          'ECU_','PY_','PERU_',('AUF_','URUGUAI_','UY_'),None)


def inventario(candidata):
    sider=candidata/'SiderAddons'
    mundo=sider/'livecpk/_FL26Brasil'
    banco=table_dir(mundo)
    _,ligas,linhas=read_world(mundo/RECIPE)
    rec=(mundo/RECIPE).read_bytes()
    check(rec==(sider/'modules'/RECIPE).read_bytes(),'As receitas diferem')
    rids=index(banco/'CompetitionRegulation.bin','CompetitionRegulation')
    comps=index(banco/'Competition.bin','Competition')
    equipes=index(banco/'Team.bin','Team')
    campos=defaultdict(list)
    for row in index(banco/'CompetitionEntry.bin','CompetitionEntry').values():
        campos[cid(row,8,11)].append((row[9],u32(row,0)))
    donos=defaultdict(list)
    for rid,row in rids.items():
        donos[cid(row,8,2320)].append(rid)
    saida={}
    for pais,(nome,prefixo) in enumerate(zip(PAISES,PREFIXOS,strict=True),144):
        locais={d['cid'] for d in ligas.values() if d.get('country')==pais}
        for liga in ligas.values():
            if liga.get('country')==pais:
                locais.update(cid(rids[liga[k]],8,2320) for k in ('cup','scup','lcup') if liga.get(k))
        if prefixo:
            locais.update(c for c,row in comps.items()
                          if row[8:].split(b'\0')[0].decode('ascii').startswith(prefixo))
        if pais==147 and 'lphase 613 613 2' in linhas:
            locais.add(cid(rids[613],8,2320))
        detalhes=[]
        for c in sorted(locais):
            inscritos=sorted(campos[c])
            times=[t for _,t in inscritos]
            check(len(times)==len(set(times)) and set(times)<=equipes.keys(),f'Inscrição inválida no CID {c}')
            regras=[]
            for rid in sorted(donos[c]):
                row=rids[rid]
                regra={'rid':rid,'nome':row[20:135].split(b'\0')[0].decode('utf8'),
                       'times_no_regulamento':row[11]&63}
                if rid in ligas:
                    regra['receita']=ligas[rid]
                regras.append(regra)
            detalhes.append({'cid':c,'codigo':comps[c][8:].split(b'\0')[0].decode('ascii'),
                             'regulamentos':regras,'inscritos':[
                                 [pos,t,equipes[t][0x170:0x1b6].split(b'\0')[0].decode('utf8')] for pos,t in inscritos]})
        saida[nome]=detalhes
    return {'sha256_receita':sha256(rec).hexdigest(),'criterio':'País das ligas, copas ligadas e códigos nacionais do editor. Fases com o mesmo CID compartilham as inscrições. Um campo vazio pode receber os clubes durante a temporada.','paises':saida}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('candidata',type=Path)
    p.add_argument('saida',type=Path)
    args=p.parse_args()
    dados=inventario(args.candidata)
    args.saida.write_text(json.dumps(dados,ensure_ascii=False,indent=1)+'\n','utf8')
    print({k:len(v) for k,v in dados['paises'].items()})
