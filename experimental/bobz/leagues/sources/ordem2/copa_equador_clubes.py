"""Concilia os plantéis publicados dos clubes novos da Copa Ecuador."""
import argparse
from collections import defaultdict
from html import unescape
import json
from pathlib import Path
import re

from abertura import check
from cadastros_piramides import montar_cadastros, publicar_cadastros
from copa_equador import EDICAO

DOMINIO='https://www.eltelegrafo.com.ec'
QUITO='https://www.deportivoquito.com/primer-equipo/plantilla'
POS={'arqueros':0,'defensas':1,'mediocampistas':5,'delanteros':12}
QUITO_PLANTEL={
    0:['Darío Lajones','Alexander Muñoz'],
    1:['César Batalla','Davor Montiel','Yandry Mosquera','Deison Méndez','Kelvis Rivera','Geancarlos Zumba',
       'Kevin Flores','Romeo Villa','Edu Arboleda','Eder Arroyo'],
    5:['Enzo Gordón','Leandro Pantoja','Jefferson Quintanilla','Jamilton Carcelén','Joel Ordóñez','Paúl Perlaza','Oscar Valencia'],
    12:['William Ocles','Fricson Borja','Roberto Ordóñez','Joaquín Arellano','Mateo Zambrano'],
}


def fontes(pasta):
    atletas=defaultdict(dict)
    origem=json.loads((pasta/'planteles/teams.json').read_bytes())
    aliases={'Huaquillas FC':'Huaquillas','La Unión de Cotopaxi':'La Unión','UDJ Quinindé':'UDJ de Quinindé'}
    for rotulo,link in origem.items():
        tid=EDICAO['ids'].get(aliases.get(rotulo,rotulo))
        if str(tid) not in EDICAO['cadastros']:
            continue
        s=(pasta/'planteles'/f"{link.rsplit('/',1)[-1]}.html").read_text('utf8')
        for setor,html in re.findall(r'<section id="plantel-([^"]+)"[^>]*>(.*?)</section>',s,re.S):
            if setor not in POS:continue
            for cod,nome in re.findall(r'<a href="[^"]+/team-\d+/(\d+)">\s*<strong>[^<]*</strong>\s*<span>([^<]+)</span>',html):
                nome=unescape(nome).strip()
                if ' ' in nome and not any(n.isnumeric() for n in nome):
                    atletas[tid][cod]={'nome':nome,'posicao':POS[setor],'fonte':DOMINIO+link}
    tid=EDICAO['ids']['Deportivo Quito']
    for pos,lista in QUITO_PLANTEL.items():
        for nome in lista:
            atletas[tid][nome]={'nome':nome,'posicao':pos,'fonte':QUITO}
    return {int(t):{'atletas':list(atletas[int(t)].values())} for t in EDICAO['cadastros']}


def montar(candidata,pasta,saida):
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    editor=candidata/'FL26 Mod Studio/FL26ModStudio.exe'
    clubes=[{'id':int(t),**r,'nome_pes':r['nome']} for t,r in EDICAO['cadastros'].items()]
    for c in clubes:
        if c['id']==EDICAO['ids']['Deportivo Santo Domingo']:
            c['nome_pes']='Deportivo Santo Domingo de los Tsáchilas'
    ids=[c['id'] for c in clubes]
    planteles=fontes(pasta)
    check(len(ids)==23 and len(planteles[EDICAO['ids']['Deportivo Quito']]['atletas'])>=20,'Pesquisa de referência incompleta')
    rel=montar_cadastros(mundo,editor,saida,clubes,planteles,pais=149,modelo=73493,
                    bases_atletas={t:(219000+32*i,219000+32*i) for i,t in enumerate(ids)},
                    indices_cadastro={t:2100+i for i,t in enumerate(ids)},federacao='FEF',rotulo='clubes-copa-ecuador')
    return {k:rel[k] for k in ('cadastrados','reais','procedurais')}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('candidata','origens','saida'):p.add_argument(n,type=Path)
    p.add_argument('--publicar',action='store_true')
    a=p.parse_args()
    print(publicar_cadastros(a.candidata.resolve(strict=True),a.saida.resolve(strict=True)) if a.publicar else
          montar(a.candidata.resolve(strict=True),a.origens,a.saida))
