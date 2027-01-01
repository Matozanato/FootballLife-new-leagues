"""Concilia os elencos de 2026 do Promocional com o banco da candidata."""
import argparse
from collections import Counter
from html import unescape
import json
from pathlib import Path
import re

from cadastros_piramides import check, montar_cadastros, normalizar, publicar_cadastros
from primera_c_clubes import IDS as IDS_C

DIR = Path(__file__).resolve().parent
EDICAO = json.loads((DIR/'promocional_2026.json').read_bytes())
CLUBES = {
    'SAT': (703, 'social-atletico-television', 'Moreno'),
    'Defensores de Glew': (859, 'defensores-de-glew', 'Glew'),
    'Deportivo Metalúrgico': (1073, 'deportivo-metalurgico', 'Manuel Alberti'),
    'Náutico Hacoaj': (501, 'nautico-hacoaj', 'Tigre'),
    'Estrella de Berisso': (738, 'estrella-de-berisso', 'Berisso'),
    'Atlético Pilar': (512, 'atletico-pilar', 'Pilar'),
    'Juventud de Bernal': (759, 'juventud-de-bernal', 'Bernal'),
    'Provincial (EL)': (1076, 'provincial-de-lobos', 'Empalme Lobos'),
    'Barrancas FC': (1075, 'barrancas-fc', 'Bajo Belgrano'),
    'Uribelarrea FC': (1243, 'uribelarrea-futbol-club', 'Uribelarrea'),
    'FC Ezeiza': (1074, 'fc-ezeiza', 'Ezeiza'),
    'Buenos Aires City': (1292, 'buenos-aires-city', 'Buenos Aires'),
    'Belgrano (Z)': (470, 'belgrano-de-zarate', 'Zárate'),
    'Alumni (LH)': (1291, 'alumni-de-los-hornos', 'Los Hornos'),
    'Control Orientado': (1293, 'control-orientado', 'Benavídez'),
    'Las Mandarinas': (908, 'las-mandarinas', 'Brandsen'),
    'Everton (LP)': (476, 'everton-la-plata', 'La Plata'),
}
IDS = {n: IDS_C[1075] if s==1075 else 79630+i for i,(n,(s,*_)) in enumerate(CLUBES.items())}
EXIBICAO = {'Provincial (EL)':'Provincial de Lobos','Belgrano (Z)':'Belgrano de Zárate',
            'Alumni (LH)':'Alumni de Los Hornos','Everton (LP)':'Everton de La Plata'}


def montar(candidata, pasta, saida):
    check(set(IDS)=={t for z in EDICAO['zonas'] for t in z['campo']}, 'Campo promocional divergente')
    pos = {'ARQ':0,'DEF':1,'MED':5,'DEL':12}
    frequencia, confirmados = {}, {}
    for arquivo in pasta.glob('ficha-*.html'):
        s = arquivo.read_text('utf8')
        escudos = re.findall(r'<div id="columna[12]">\s*<img src="[^">]*/logos/(\d+)\.png"', s)
        partes = re.split(r'<div id="(?:local|visitante)">', s)
        if len(escudos)!=2 or len(partes)!=3:
            continue
        for slug, bloco in zip(map(int,escudos),partes[1:],strict=True):
            atletas = re.findall(r'<article class="(arquero|defensor|mediocampista|delantero|suplente)">'
                                 r'[\s\S]*?<a href="[^">]*/perfil/[^">]+"[^>]*>([^<>]+?)\s*\(\d+\)</a>', bloco)
            f = f'https://www.soloascenso.com.ar/ficha/{arquivo.stem.split("-")[-1]}'
            posicao = {'arquero':0,'defensor':1,'mediocampista':5,'delantero':12,'suplente':None}
            for p, n in atletas:
                n=unescape(n);chave=normalizar(n)
                frequencia.setdefault(slug,Counter())[chave]+=1
                grupo=confirmados.setdefault(slug,{})
                if chave not in grupo or grupo[chave]['posicao'] is None:
                    grupo[chave]={'nome':n,'posicao':posicao[p],'fonte':f}
    clubes, fontes = [], {}
    for n, (slug, rota, cidade) in CLUBES.items():
        if slug==1075:
            continue
        tid = IDS[n]
        link = f'https://www.soloascenso.com.ar/club/{rota}/{slug}'
        equipes = (pasta/f'clube-{slug}.html').read_text('utf8').split('<h2>El Plantel</h2>',1)[1]
        rows = [(unescape(a),p) for a,p in re.findall(r'class="club2">([^<>]+?) - (ARQ|DEF|MED|DEL|DT)</p>', equipes)]
        check(sum(p in pos for _,p in rows)>=11, f'Elenco insuficiente em {n}')
        ordem = frequencia.get(slug, Counter())
        rows.sort(key=lambda r: -ordem[normalizar(r[0])])
        clubes.append({'id':tid,'nome':EXIBICAO.get(n,n),'cidade':cidade})
        titulares = [{'nome':a,'posicao':pos[p],'fonte':link} for a,p in rows if p in pos]
        registrados = {normalizar(a['nome']) for a in titulares}
        titulares.extend(a for k,a in sorted(confirmados.get(slug,{}).items(),key=lambda p:-ordem[p[0]])
                          if k not in registrados)
        fontes[tid] = {'atletas':titulares}
        dt = [a for a,p in rows if p=='DT']
        if len(dt)==1:
            fontes[tid]['tecnico']={'nome':dt[0],'fonte':link}
    mundo = candidata/'SiderAddons/livecpk/_FL26Brasil'
    r = montar_cadastros(mundo,candidata/'FL26 Mod Studio/FL26ModStudio.exe',saida,clubes,fontes,
                        pais=144,modelo=73355,bases_atletas={c['id']:(237000+32*i,)*2 for i,c in enumerate(clubes)},
                        indices_cadastro={c['id']:2330+i for i,c in enumerate(clubes)},federacao='AFA',
                        rotulo='clubes-promocional')
    return {k:r[k] for k in ('cadastrados','reais','procedurais')}


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for n in ('candidata','fontes','saida'):
        p.add_argument(n,type=Path)
    p.add_argument('--publicar',action='store_true')
    a = p.parse_args(); d=a.candidata.resolve(strict=True)
    print(publicar_cadastros(d,a.saida.resolve()) if a.publicar else montar(d,a.fontes.resolve(),a.saida.resolve()))
