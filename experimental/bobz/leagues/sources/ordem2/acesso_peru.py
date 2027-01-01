"""Gera a atualização de acesso da Liga2 quando os cinco jogos decisivos estiverem encerrados."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from abertura import salvar_tabela
from peru import duelo
from expandir import DATABASE, check, cid, load, table_dir, u32

ADA,USMP,UNION,MANNUCCI=73561,73571,73572,73569
CAJAMARCA,UTC=73554,73558


def classificar(placares):
    campeao,finalista=duelo(placares['final'],(ADA,USMP))
    adversario,_=duelo(placares['repescagem'],(UNION,MANNUCCI))
    m,v,g,h=placares['vice']['jogo']
    check((m,v)==(finalista,adversario) and all(type(n) is int and n>=0 for n in (g,h)),
          'A decisão do vice exige o finalista como mandante e o vencedor da repescagem como visitante')
    penal=placares['vice'].get('penaltis')
    if g==h:
        check(isinstance(penal,list) and len(penal)==2 and all(type(n) is int and n>=0 for n in penal)
              and penal[0]!=penal[1],'Pênaltis do jogo decisivo necessários')
        g,h=penal
    else:
        check(penal is None,'Pênaltis indevidos no jogo decisivo')
    return campeao,m if g>h else v


def atualizar(registros,classificados):
    c,v=classificados
    mudancas={232:{CAJAMARCA:c,UTC:v},233:{c:CAJAMARCA,v:UTC}}
    campos={k:[u32(r,0) for r in registros if cid(r,8,11)==k] for k in mudancas}
    check(len(campos[232])==18 and len(campos[233])>=2 and set(campos[232]).isdisjoint(campos[233]),
          'Divisões incompatíveis na abertura')
    atualizada=all(set(t.values())<=set(campos[k]) and not set(t)&set(campos[k]) for k,t in mudancas.items())
    if atualizada:
        return registros
    check(all(set(t)<=set(campos[k]) for k,t in mudancas.items()),'O campo não corresponde à abertura pendente')
    saida=[]
    for row in registros:
        novo=mudancas.get(cid(row,8,11),{}).get(u32(row,0))
        saida.append(novo.to_bytes(4,'little')+row[4:] if novo is not None else row)
    return saida


def camada(candidata,placares,destino):
    origem=table_dir(candidata/'SiderAddons/livecpk/_FL26Brasil')/'CompetitionEntry.bin'
    antes=load(origem)
    promovidos=classificar(placares)
    depois=atualizar(antes,promovidos)
    check(atualizar(depois,promovidos)==depois,'A segunda aplicação diverge')
    check(not destino.exists() and not destino.resolve().is_relative_to(candidata.resolve()),
          'Selecione um destino novo fora da candidata')
    destino.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=destino.parent) as tmp:
        raiz=Path(tmp)/'camada'
        saida=raiz/'SiderAddons/livecpk/_FL26Brasil'/DATABASE/origem.name
        saida.parent.mkdir(parents=True)
        saida.write_bytes(origem.read_bytes()[:8])
        salvar_tabela(saida,depois)
        check(load(saida)==depois,'Releitura da inscrição divergiu')
        (raiz/'acessos.json').write_text(json.dumps({'subiram':promovidos,'cairam':[CAJAMARCA,UTC],
                                                    'decisoes':placares},indent=2)+'\n','utf8')
        raiz.rename(destino)
    return promovidos


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for nome in ('candidata','placares','destino'):
        p.add_argument(nome,type=Path)
    a=p.parse_args()
    print(camada(a.candidata,json.loads(a.placares.read_bytes()),a.destino))
