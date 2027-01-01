"""Concilia os clubes da Primera C paraguaia com as súmulas da APF."""
import argparse
from collections import defaultdict
from html import unescape
import json
from pathlib import Path
import re

from abertura import check,table_dir,index
from cadastros_piramides import montar_cadastros,publicar_cadastros
from bezinha.montar import normalizar

FONTE='https://www.apf.org.py/noticias/'
CLUBES=(
    (78720,'General Díaz','Luque',()),
    (78721,'Atlético Juventud','Asunción',()),
    (78722,'Capitán Figari','Lambaré',('Capitán Figarí',)),
    (78723,'Valois Rivarola','Asunción',()),
    (78724,'General Caballero ZC','Asunción',('General Caballero de Zeballos Cué',)),
    (78725,'Humaitá FBC','Mariano Roque Alonso',('Humaitá',)),
    (78726,'Oriental FC','Asunción',('Oriental',)),
    (78727,'Deportivo Pinozá','Asunción',('Deportivo Pinoza',)),
    (78728,'Sport Colonial','Asunción',()),
    (78729,'General Caballero CG','Luque',('General Caballero de Campo Grande',)),
)
ARQUIVOS=(
    'se-bajo-el-telon-de-la-temporada-2026-de-la-primera-c','fulgencio-yegros-es-el-vicecampeon-de-la-primera-c',
    'sport-colonial-cierra-la-temporada-con-victoria','culmina-la-fecha-21-de-la-primera-c',
    'pilcomayo-se-corona-campeon-de-la-primera-c-2026','primera-c-en-marcha-la-temporada-2026',
    'humaita-sumo-tres-puntos-ante-capitan-figari',
    'atletico-juventud-supera-a-general-diaz-en-el-ultimo-choque-de-la-fecha-20',
    'victoria-de-fulgencio-yegros-sobre-general-caballero-zc',
    'humaita-se-aduena-de-los-puntos-en-el-eleuterio-sanchez','en-marcha-el-capitulo-20-de-la-primera-c',
)


def extrair(local,clubes=CLUBES,artigos=ARQUIVOS):
    aliases={normalizar(a):tid for tid,n,_,extras in clubes for a in (n,*extras)}
    encontrados=defaultdict(dict)
    tecnicos={}
    urls=artigos if isinstance(artigos,dict) else {nome:FONTE+nome for nome in artigos}
    for nome,url in urls.items():
        s=(local/(nome+'.html')).read_text('utf8').split('<script id="__NEXT_DATA__"',1)[0]
        for p in re.findall(r'<p\b[^>]*>(.*?)</p>',s,re.S):
            texto=' '.join(unescape(re.sub(r'<[^>]*>','',p)).split())
            m=re.fullmatch(r'(.+?)\s*(?:\s\d+)?\s*\(\d+\):\s*(.+?)\s*D\.?\s*T\.?\s*:\s*([^;,]+?)\.?',texto)
            if not m:
                continue
            equipe=aliases.get(normalizar(m[1]))
            if equipe is None:
                continue
            tecnicos.setdefault(equipe,{'nome':m[3].strip(),'fonte':url})
            setores=m[2].strip(' .').split(';')
            for i,setor in enumerate(setores):
                reservas=re.findall(r'\((?:\d+(?:\+\d+)?\s*[´’\'′]?\s*)?([^()]+)\)',setor)
                linhas=re.sub(r'\([^()]*\)','',setor)
                titulares=re.split(r',|\s+y\s+',linhas)
                posicao=(0,1,5,12)[min(i,3)] if len(setores)>=3 else (0 if i==0 and len(titulares)==1 else None)
                for n in [*titulares,*reservas]:
                    n=' '.join(n.strip(' .,').split())
                    if len(n.split())<2 or any(c.isdigit() for c in n):
                        continue
                    k=normalizar(n)
                    atual=encontrados[equipe].get(k)
                    pos=posicao if n not in reservas else None
                    if atual is None or (pos==0 and atual.get('posicao') is None):
                        encontrados[equipe][k]={'nome':n,'posicao':pos,'fonte':url}
    return {tid:{'atletas':list(p.values()),'tecnico':tecnicos[tid]} for tid,p in encontrados.items()}


def montar(candidata,local,saida):
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    editor=candidata/'FL26 Mod Studio/FL26ModStudio.exe'
    times=index(table_dir(mundo)/'Team.bin','Team')
    check(not {r[0] for r in CLUBES}&times.keys(),'IDs da Primera C ocupados')
    cadastros=[{'id':tid,'nome':nome,'cidade':cidade} for tid,nome,cidade,_ in CLUBES]
    ids=[c['id'] for c in cadastros]
    fontes=extrair(local)
    check(set(fontes)==set(ids),'Faltam súmulas de clubes da Primera C')
    rel=montar_cadastros(mundo,editor,saida,cadastros,fontes,pais=150,modelo=73541,
                        bases_atletas={i:(224000+32*(i-78720),)*2 for i in ids},
                        indices_cadastro={i:1490+i-78720 for i in ids},federacao='APF',rotulo='clubes-primera-c-apf')
    check(rel['reais']+rel['procedurais']==230,'Inscrições da Primera C incompletas')
    return {k:rel[k] for k in ('cadastrados','reais','procedurais')}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for nome in ('candidata','fontes','saida'):
        p.add_argument(nome,type=Path)
    p.add_argument('--publicar',action='store_true')
    a=p.parse_args()
    c=a.candidata.resolve(strict=True)
    print(publicar_cadastros(c,a.saida) if a.publicar else json.dumps(montar(c,a.fontes,a.saida),ensure_ascii=False))
