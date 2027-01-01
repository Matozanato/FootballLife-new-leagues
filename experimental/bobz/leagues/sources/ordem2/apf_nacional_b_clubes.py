"""Publica vínculos de elenco da Nacional B sem duplicar os clubes metropolitanos."""
import argparse
import json
from pathlib import Path

from abertura import check
from cadastros_piramides import montar_cadastros, publicar_cadastros

DIR=Path(__file__).resolve().parent
EDICAO=json.loads((DIR/'apf_nacional_b_2026.json').read_bytes())
NOVOS={n:79600+i for i,n in enumerate(n for n in EDICAO['clubes'] if n!='Quinceno FC')}
IDS={**NOVOS,'Quinceno FC':77724}
NOMES={'3 de Febrero':'3 de Febrero de Ciudad del Este','12 de Junio':'12 de Junio de Caacupé',
       '13 de Junio':'13 de Junio de Ciudad del Este','Guarani (Minga Guazú)':'Guaraní de Minga Guazú',
       'Guaraní (Fram)':'Guaraní de Fram','R.I. 3 Corrales':'RI 3 Corrales',
       '1º de Setiembre':'1º de Setiembre de Benjamín Aceval','Deportivo Unión':'Deportivo Unión de Pilar'}
FINAL='https://www.apf.org.py/noticias/15-de-mayo-de-itape-sera-parte-de-la-division-intermedia-2027'
ARQUIVO=EDICAO['fontes'][-1]
ATLETAS={
  'R.I. 3 Corrales':(FINAL,[(0,'Gustavo Serdán'),(1,'Lucas Burgos'),(1,'José Cañete'),(1,'Ángel Santacruz'),
                    (1,'Luca Mendieta'),(5,'Walter Mañotti'),(5,'Alejandro Melgarejo'),(5,'Fernando Domínguez'),
                    (5,'Juan Cabrera'),(12,'José Duarte'),(12,'Alam Garcete'),(1,'Jorge Sarubbi'),(1,'Alexis Vargas'),
                    (5,'Álvaro Rotela'),(5,'Javier Garcete'),(12,'Jhonatan Feltes')]),
  'Pastoreo':(ARQUIVO,[(None,'Juan González'),(None,'Jhon Mario')]),
  'Deportivo Unión':(ARQUIVO,[(None,'Eider Rojas')]),
  'Guaraní (Fram)':(ARQUIVO,[(None,'Juan Roa'),(None,'Martin Aranda'),(None,'Julio Cañete'),
                            (None,'Juan Duarte'),(None,'Nelson Sanabria')]),
  'Ciudad Nueva':(ARQUIVO,[(None,'Jorge Duarte'),(None,'Hector Martínez')]),
  '3 de Febrero':(ARQUIVO,[(None,'Ernesto Álvarez')]),
}


def montar(candidata,saida):
    check(len(NOVOS)==13 and len(IDS)==14 and set(IDS)=={t for g in EDICAO['grupos'] for t in g['campo']},'Inscritos da UFI divergentes')
    clubes=[{'id':tid,'nome':NOMES.get(t,t),'nome_pes':NOMES.get(t,t),'cidade':EDICAO['clubes'][t]} for t,tid in NOVOS.items()]
    fontes={tid:{'atletas':[{'nome':n,'posicao':p,'fonte':u} for p,n in atletas]}
            for t,tid in NOVOS.items() for u,atletas in [ATLETAS.get(t,('',[]))]}
    fontes[NOVOS['R.I. 3 Corrales']]['tecnico']={'nome':'Lorenzo Cabañas','fonte':FINAL}
    s=candidata/'SiderAddons/livecpk/_FL26Brasil';e=candidata/'FL26 Mod Studio/FL26ModStudio.exe'
    rel=montar_cadastros(s,e,saida,clubes,fontes,pais=150,modelo=77724,
              bases_atletas={t:(232000+32*i,232000+32*i) for i,t in enumerate(NOVOS.values())},
              indices_cadastro={t:2300+i for i,t in enumerate(NOVOS.values())},federacao='APF / UFI',rotulo='clubes-nacional-b')
    return {k:rel[k] for k in ('cadastrados','reais','procedurais')}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('candidata','saida'):p.add_argument(n,type=Path)
    p.add_argument('--publicar',action='store_true')
    a=p.parse_args();c=a.candidata.resolve(strict=True);s=a.saida.resolve()
    print(publicar_cadastros(c,s) if a.publicar else montar(c,s))
