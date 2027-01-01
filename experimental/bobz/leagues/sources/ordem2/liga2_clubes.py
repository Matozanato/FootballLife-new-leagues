"""Cadastros para a edição de referência da Liga2: dois clubes históricos e a filial."""
import argparse
from html import unescape
import json
from pathlib import Path
import re

from abertura import check
from cadastros_piramides import montar_cadastros, publicar_cadastros

CLUBES=(
    (78700,'Fútbol Club San Marcos','San Marcos, Huari','san-marcos'),
    (78701,'Deportivo Binacional','Juliaca','deportivo-binacional'),
    (78702,'Sport Huancayo II','Huancayo','sport-huancayo'),
)


def fontes(pasta):
    n='Fabián García|Juan Miguel Calle|Piero Carhuas|Mijailov Cabanillas|José López|Robiño Bringas|Javier Rodríguez|César Guzmán|Dorian Moyano|Mohacyr Reynaga|Braian Guevara'
    url='https://www.zerozero.pe/noticias/academia-cantolao-vs-fc-san-marcos-prediccion-noticias-de-equipos-y-alineaciones/1086008'
    dados={78700:{'atletas':[{'nome':v,'fonte':url,**({'posicao':0} if i==0 else {})}
                              for i,v in enumerate(n.split('|'))]}}
    posicoes={'Arquero':0,'Defensa':1,'Volante':5,'Delantero':12}
    for tid,_,_,slug in CLUBES[1:]:
        s=(pasta/(slug+'.html')).read_text('utf8')
        atletas=[]
        for card in re.findall(r'<article class="jugador-card">.*?</article>',s,re.S):
            nome=re.search(r'class="jugador-card__name">([^<]+)',card)
            pos=re.search(r'Posición:\s+([^<]+)',card)
            if nome:
                atletas.append({'nome':unescape(nome[1]).strip(),'fonte':f'https://liga2.pe/club/{slug}/',
                               'posicao':posicoes.get(pos[1] if pos else None)})
        check(len(atletas)>=23,'Plantel publicado incompleto em '+slug)
        dados[tid]={'atletas':atletas}
    return dados


def montar(candidata,pasta,saida):
    clubes=[{'id':tid,'nome':n,'cidade':c} for tid,n,c,_ in CLUBES]
    bases={c['id']:(222000+(c['id']-78700)*25,)*2 for c in clubes}
    indices={c['id']:1470+(c['id']-78700) for c in clubes}
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    rel=montar_cadastros(mundo,candidata/'FL26 Mod Studio/FL26ModStudio.exe',saida,clubes,fontes(pasta),
                        pais=151,modelo=73564,bases_atletas=bases,indices_cadastro=indices,
                        federacao='FPF',rotulo='clubes-liga2')
    check(rel['reais']+rel['procedurais']==69,'Plantéis históricos incompletos')
    return {k:rel[k] for k in ('cadastrados','reais','procedurais')}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for n in ('candidata','fontes','saida'):
        parser.add_argument(n,type=Path)
    parser.add_argument('--publicar',action='store_true')
    a=parser.parse_args()
    candidata=a.candidata.resolve(strict=True)
    print(publicar_cadastros(candidata,a.saida) if a.publicar else json.dumps(montar(candidata,a.fontes,a.saida),ensure_ascii=False))
