"""Junta o plantel publicado, os gols da edição e as chaves de perfil do NewLife."""
from collections import defaultdict
from html import unescape
import json
from pathlib import Path
import re
import sys
from capacidade import DIR,check,normalizar
from newlife import CSV,DECISOES,ler


def preparar(pasta,bancada):
    ed=json.loads((bancada/'regional.json').read_bytes())
    dados=json.loads((DIR/'partidas_2026.json').read_bytes())
    font=json.loads((DIR/'fontes_clubes.json').read_bytes())
    zmap={(z['regiao'],z['zona']):z['inscritos'] for z in ed['zonas']}
    posmap={'ARQ':0,'DEF':1,'MED':5,'DEL':12}
    lista={i:{} for i in ed['cadastro']};tecnicos={};paginas={}
    for reg,z,dia,a,b,_,_,marcadores in dados['jogos']:
        for i,ns in zip((a,b),marcadores):
            tid=str(zmap[reg,z][i])
            for n in ns:
                k=normalizar(n)
                it=lista[tid].setdefault(k,{'nome':n[0].upper()+n[1:],'posicao':None,'jogos':[]})
                it['jogos'].append(dia)
    ultimos=defaultdict(set)
    for tid,nomes in lista.items():
        for k in nomes:ultimos[k].add(tid)
    for tid,c in font.items():
        url='https://www.soloascenso.com.ar'+c['fonte']
        local=pasta/('club-'+url.rsplit('/',1)[1]+'.html')
        if not local.exists():continue
        s=local.read_bytes().decode('utf8','replace')
        check(ed['cadastro'][tid]['nome']==c['nome'] and ed['cadastro'][tid]['cidade']==c['cidade'],'Identidade divergente')
        paginas[tid]=url
        for trecho in re.findall(r'<article\b[^>]*>(.*?)</article\s*>',s,re.I|re.S):
            v=re.search(r'class="club2">([^<>]+?) - (ARQ|DEF|MED|DEL|DT)</p>',trecho)
            if not v:continue
            n,pos=unescape(v[1]).strip(),v[2]
            if pos=='DT':
                tecnicos.setdefault(tid,[]).append(n);continue
            k=normalizar(n)
            if k in ultimos and tid not in ultimos[k]:continue
            it=lista[tid].setdefault(k,{'nome':n,'jogos':[]})
            it.update(posicao=posmap[pos],plantel=url)
    newlife=defaultdict(list)
    recusados={l['source_hash'] for l in ler(DECISOES) if l['action']=='NAO_IMPORTAR'}
    for l in ler(CSV):
        if l['_source_hash'] not in recusados:newlife[l['club_id'],normalizar(l['name'])].append(l)
    probs={}
    preco=defaultdict(set)
    for tid,itens in lista.items():
        for k in itens:preco[k].add(tid)
    for tid,itens in lista.items():
        atletas=[];retidos=[]
        for k,it in itens.items():
            if len(preco[k])>1:
                retidos.append([it['nome'],'nomes iguais em equipes diferentes']);continue
            if it['jogos']:
                it['fonte']=dados['fontes'][str(max(it['jogos']))]
                it['jogos']=sorted(set(it['jogos']))
            else:it['fonte']=it['plantel']
            nl=newlife.get((ed['cadastro'][tid].get('nl'),k),[])
            if len(nl)==1:
                it['newlife']=nl[0]['newlife_id']
                it['posicao_newlife']=nl[0]['Registered Position']
            atletas.append(it)
        atletas.sort(key=lambda q:(not bool(q['jogos']),not bool(q.get('plantel')),not bool(q.get('newlife')),q['nome']))
        probs[tid]={'nome':ed['cadastro'][tid]['nome'],'cidade':ed['cadastro'][tid]['cidade'],
                    'atletas':atletas,'retidos':retidos,'pagina_clube':paginas.get(tid)}
        if len(tecnicos.get(tid,[]))==1:
            probs[tid]['tecnico']={'nome':tecnicos[tid][0],'fonte':paginas[tid]}
    return probs

if __name__=='__main__':
    elenco=preparar(Path(sys.argv[1]),Path(sys.argv[2]))
    Path(sys.argv[3]).write_text(json.dumps(elenco,ensure_ascii=False,separators=(',',':'))+'\n','utf8')
    print(len(elenco),sum(len(c['atletas']) for c in elenco.values()),sum(not c['atletas'] for c in elenco.values()))
