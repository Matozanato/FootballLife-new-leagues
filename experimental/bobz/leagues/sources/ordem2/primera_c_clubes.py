"""Cadastro dos participantes de 2026 e do campeão do Promocional."""
import argparse
from html import unescape
import json
from pathlib import Path
import re

from abertura import check
from cadastros_piramides import montar_cadastros, publicar_cadastros

DIR=Path(__file__).resolve().parent
EDICAO=json.loads((DIR/'primera_c_2026.json').read_bytes())
CIDADES={
    243:'Rosario',247:'General Rodríguez',249:'Buenos Aires',253:'Berazategui',256:'Cañuelas',
    257:'Villa Sarmiento',258:'Claypole',261:'José León Suárez',262:'Rosario',265:'Ensenada',
    268:'Buenos Aires',270:'Gerli',274:'Pilar',278:'Buenos Aires',283:'Loma Hermosa',
    284:'San Miguel',285:'General Rodríguez',289:'Tapiales',290:'Luján',297:'Campana',300:'Buenos Aires',
    307:'Buenos Aires',314:'Valentín Alsina',317:'Buenos Aires',346:'Muñiz',438:'Mercedes',
    900:'Alejandro Korn',1075:'Bajo Belgrano',1228:'Rosario',
}
CLUBES={**EDICAO['clubes'],'1075':{'nome':'Barrancas FC','site':'https://www.soloascenso.com.ar/club/barrancas-fc/1075'}}
IDS={int(slug):78300+i for i,slug in enumerate(CLUBES)}


def montar(candidata,pasta,saida):
    clubes=[]
    fontes={}
    posicoes={'ARQ':0,'DEF':1,'MED':5,'DEL':12}
    for slug,c in CLUBES.items():
        slug=int(slug)
        tid=IDS[slug]
        clube={'id':tid,'nome':c['nome'],'cidade':CIDADES[slug]}
        clubes.append(clube)
        s=(pasta/f'{slug}.html').read_text('utf8')
        s=s.split('<h2>El Plantel</h2>',1)[1]
        nomes=re.findall(r'class="club2">([^<>]+?) - (ARQ|DEF|MED|DEL|DT)</p>',s)
        plantel=[{'nome':unescape(n),'fonte':c['site'],'posicao':posicoes[p]} for n,p in nomes if p!='DT']
        dt=[unescape(n) for n,p in nomes if p=='DT']
        check(plantel,f'Plantel ausente em {c["nome"]}')
        fontes[tid]={'atletas':plantel}
        if len(dt)==1:
            fontes[tid]['tecnico']={'nome':dt[0],'fonte':c['site']}
    bases={tid:(223000+25*(tid-78300),)*2 for tid in IDS.values()}
    indices={tid:1150+tid-78300 for tid in IDS.values()}
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    r=montar_cadastros(mundo,candidata/'FL26 Mod Studio/FL26ModStudio.exe',saida,clubes,fontes,
                       pais=144,modelo=73355,bases_atletas=bases,indices_cadastro=indices,
                       federacao='AFA',rotulo='clubes-primera-c')
    check(r['reais']+r['procedurais']==667,'Vínculos da Primera C incompletos')
    return {k:r[k] for k in ('cadastrados','reais','procedurais')}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('candidata','fontes','saida'):
        p.add_argument(n,type=Path)
    p.add_argument('--publicar',action='store_true')
    a=p.parse_args()
    candidata=a.candidata.resolve(strict=True)
    print(publicar_cadastros(candidata,a.saida) if a.publicar else montar(candidata,a.fontes,a.saida))
