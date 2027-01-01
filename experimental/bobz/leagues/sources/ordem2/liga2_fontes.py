"""Extrai o calendário, os clubes e os resultados do portal oficial da Liga2."""
from collections import Counter
from datetime import date
from html import unescape
import json
from pathlib import Path
import re
import sys

from abertura import check


def extrair(s):
    jogos=[]
    emblemas={}
    for rec in re.findall(r'<section\b[^>]*\bdata-fixture-date="[^"]+"[^>]*>.*?</section>',s,re.S):
        data=re.search(r'\bdata-fixture-date="([^"]+)"',rec)[1]
        n=re.match(r'Jornada (\d+) - ',data)
        rodada=int(n[1]) if n else None
        trecho=re.search(r'(\d{2})/(\d{2})/(\d{4})',data)
        dia=date(*map(int,trecho.groups()[::-1])).isoformat() if trecho else None
        for grupo in re.split(r'<h5 class="fixture-group__title">',rec)[1:]:
            fase=unescape(re.search(r'<span>([^<]+)</span>',grupo)[1])
            for ficha in grupo.split('<div class="fixture-match">')[1:]:
                clubes=re.findall(r'<div class="fixture-club">.*?<img[^>]*src="([^"]+)"[^>]*>\s*<span>([^<]+)</span>',ficha,re.S)
                check(len(clubes)==2,f'Partida incompleta em {data}, {fase}')
                ids=[]
                for arte,nome in clubes:
                    nome=unescape(nome)
                    ids.append(nome)
                    emblemas[nome]=arte
                marcador=re.search(r'<div class="fixture-match__scores"[^>]*>\s*<span>(\d+)</span>\s*<span>(\d+)</span>',ficha,re.S)
                gols=list(map(int,marcador.groups())) if marcador else [None,None]
                jogos.append({'fase':fase,'rodada':rodada,'dia':dia,'clubes':ids,'gols':gols})
    return jogos,emblemas


def montar(pasta):
    jogos,emblemas=extrair((pasta/'partidos.html').read_text('utf8'))
    check(jogos,'A página não contém a programação')
    counts=Counter(j['fase'] for j in jogos)
    check(counts['Grupo 1']>=50 and counts['Grupo 2']>=70 and len(emblemas)==18,
          f'Calendário oficial incompleto: {counts}, {list(emblemas)}')
    descartado=[j for j in jogos if j['fase']=='Grupo Descenso A' and j['gols']==[None,None]]
    check(len(descartado)==1 and descartado[0]['clubes']==['San Marcos','UCV'],
          'Registro duplicado de San Marcos mudou')
    jogos.remove(descartado[0])
    for j in jogos:
        if j['dia'] is None and 'San Marcos' in j['clubes']:
            j.update(rodada=None,retirada=True)
        if j['fase']=='Semifinal vuelta' and j['clubes']==['Carlos A. Mannucci','ADA Jaén']:
            check(j['gols']==[None,None],'O portal preencheu o resultado da semifinal')
            j['gols']=[0,1]
            j['fonte_placar']='https://rpp.pe/futbol/segunda-division/carlos-a-mannucci-vs-ada-jaen-en-vivo-a-que-hora-juegan-y-donde-ver-la-semifinal-vuelta-de-la-liga2-via-bicolor-partidos-de-hoy-noticia-1719052'
    fases={'g1':'Grupo 1','g2':'Grupo 2',
           **{n:'Grupo '+n.replace('-',' ').capitalize()[:-1]+n[-1].upper()
              for n in ('campeonato-a','campeonato-b','campeonato-c','descenso-a','descenso-b')}}
    tabelas={}
    for arquivo,nome in fases.items():
        s=(pasta/(arquivo+'.html')).read_text('utf8')
        corpo=re.search(r'<tbody>(.*?)</tbody>',s,re.S)[1]
        linhas=[]
        for linha in re.findall(r'<tr>(.*?)</tr>',corpo,re.S):
            clube=unescape(re.search(r'class="standings-table__club-name">([^<]+)',linha)[1])
            escores=[int(x) for x in re.findall(r'\bclass="standings-table__stat[^"]*">\s*(-?\d+)\s*</td>',linha)]
            pts=re.search(r'\bclass="standings-table__pts"[^>]*>\s*(-?\d+)(?:\s*<span[^>]*>([+-]\d+)</span>)?',linha)
            check(len(escores)==7 and pts,f'Tabela incompleta em {nome}: {clube}')
            linhas.append([clube,*escores,int(pts[1]),int(pts[2] or 0)])
        tabelas[nome]=linhas
    return {'fontes':{
                'jogos':'https://liga2.pe/partidos/',
                'regulamento':'https://liga2.pe/wp-content/uploads/2026/07/Abrir-Reglamento-Liga2-Caliente-2026.pdf.pdf',
                'grupos_finais':'https://liga2.pe/liga2-caliente-2026-equipos-fechas-formato-y-todo-lo-que-necesitas-saber-sobre-la-lucha-ascenso-y-la-permanencia/',
                'semifinais':'https://liga2.pe/dos-de-ellos-lograran-el-ascenso-se-definieron-los-cuatro-semifinalistas-de-la-liga2-caliente-2026/',
                'finais':'https://liga2.pe/finalistas-confirmados-conoce-cuando-y-como-se-jugaran-las-finales-y-el-repechaje-de-la-liga2-caliente-2026/'},
            'escudos':emblemas,'jogos':jogos,'tabelas':tabelas,
            'colunas_tabela':['clube','jogos','vitorias','empates','derrotas','gols_pro','gols_contra','saldo','pontos','bonus_ou_ajuste']}


if __name__=='__main__':
    pasta,arq=map(Path,sys.argv[1:])
    dados=montar(pasta)
    arq.write_text(json.dumps(dados,ensure_ascii=False,separators=(',',':'))+'\n','utf8')
    print(Counter(j['fase'] for j in dados['jogos']))
