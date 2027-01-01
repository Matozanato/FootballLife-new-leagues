"""Concilia as súmulas da primeira fase do Regional com as chaves nominais do fixture."""
from collections import defaultdict
from difflib import SequenceMatcher
from html import unescape
from itertools import permutations
import json
from pathlib import Path
import re
from capacidade import check, normalizar

FECHAS=(211,212,213,215,216,217)


def rotulo(nome):
    curto=normalizar(nome.split('(')[0])
    if curto in ('allboys','allsboys','huracan'):
        return curto.replace('allsboys','allboys')+normalizar(nome.split('(')[-1])
    for prefixo,unico in [('juvunidaeltri','juvunidaeltriangulo'),('defensdelaboca','defensoresdelaboca'),
            ('spvillacubas','villacubas'),('sanlorenzovcast','sanlorenzovcastells'),
            ('asoccristiana','asociaccristiana'),('ministerioob','ministerioobraspublicas'),
            ('empleadosdecomer','empleadosdecomercio')]:
        if curto.startswith(prefixo):return unico
    return curto


def dados_html(pasta):
    dados=defaultdict(list)
    for dia,arq in enumerate(FECHAS,1):
        s=(pasta/f'partidos-{arq}.html').read_bytes().decode('utf8','replace')
        regiao=zona=ultimo=None
        for tr in re.findall(r'<tr\b[^>]*>(.*?)</tr\s*>',s,re.I|re.S):
            cols=[' '.join(unescape(re.sub(r'<[^>]+>',' ',x)).split())
                  for x in re.findall(r'<td\b[^>]*>(.*?)</td\s*>',tr,re.I|re.S)]
            if len(cols)==1:
                chave=normalizar(cols[0])
                if chave.startswith('region') and len(chave)<28:
                    regiao=chave.removeprefix('region').replace('pampeana','bonaerensepampeana')
                    ultimo=None
                if chave.startswith('zona') and chave[4:].isdigit():
                    zona=int(chave[4:]);ultimo=None
            if len(cols)!=7:continue
            if cols[3].strip('.').lower()=='vs' and cols[1] and cols[5]:
                ultimo={'dia':dia,'campo':[cols[1],cols[5]],'placar':cols[2:5:2],'estado':cols[6],'gols':[[],[]]}
                # En dos planillas la zona figura fuera de la fila de encabezado.
                z=zona
                if regiao=='norte' and cols[1] in ('Libertad (Campo Santo)','Sp. Pocitos (Salvador Mazza)'):z=3
                if regiao=='litoralnorte' and cols[1] in ('Municipal (San Fco. de Laishi)','Libertad (Clorinda)'):z=1
                dados[regiao,z].append(ultimo)
            elif ultimo and not cols[0] and not cols[3]:
                for i,c in enumerate((cols[1],cols[5])):
                    if c:ultimo['gols'][i].append(c)
            elif any(cols):ultimo=None
    return dados


def conciliar(pasta,bancada):
    ed=json.loads((bancada/'regional.json').read_bytes())
    dados=dados_html(pasta); final=[];pend=[]
    for zona in ed['zonas']:
        chave=normalizar(zona['regiao']),zona['zona']
        jogos=dados[chave]
        referencia={rotulo(n):n for j in jogos for n in j['campo']}
        nomes=sorted(referencia)
        ids=zona['inscritos']
        padrao={tuple(j) for j in zona['jogos']}
        if len(nomes)!=len(ids):
            pend.append((chave,len(jogos),nomes));continue
        def pontos(perm):
            mapa=dict(zip(nomes,perm))
            acertos=sum((j['dia'],*(mapa[rotulo(n)] for n in j['campo'])) in padrao for j in jogos)
            sim=0
            for n,t in mapa.items():
                c=ed['cadastro'][str(t)]
                sim+=SequenceMatcher(None,normalizar(referencia[n]),normalizar(c['nome']+' '+c['cidade'])).ratio()
            return acertos,sim
        ordenadas=sorted(permutations(ids),key=pontos,reverse=True)
        certos,tie=pontos(ordenadas[0]);segundo=pontos(ordenadas[1])
        if chave==('centro',10):
            # A edição jogada inverteu datas e mandos das rodadas 2/3 e 5/6.
            completos={'camioneros':'Club Atlético Camioneros','argentino':'Club Atlético Argentino',
                       'sportivosuardi':'Club Sportivo Suardi'}
            por_nome={ed['cadastro'][str(i)]['nome']:i for i in ids}
            mapa={n:por_nome[v] for n,v in completos.items()}
            check(set(mapa)==set(nomes) and set(mapa.values())==set(ids),'Campos de Córdoba divergentes')
        elif certos!=len(jogos) or (certos==segundo[0] and tie-segundo[1]<.15):
            pend.append((chave,len(jogos),certos,segundo[0],nomes));continue
        else:mapa=dict(zip(nomes,ordenadas[0]))
        for j in jogos:
            final.append(dict(j,regiao=zona['regiao'],zona=zona['zona'],clubes=[mapa[rotulo(n)] for n in j['campo']]))
    return final,pend


def publicar(pasta,bancada,saida):
    jogos,pend=conciliar(pasta,bancada)
    check(not pend and len(jogos)==632,'Grade sem conciliação integral')
    ed=json.loads((bancada/'regional.json').read_bytes())
    indice={t:i for zona in ed['zonas'] for i,t in enumerate(zona['inscritos'])}
    retificacoes={'ceferinofcsalta':(0,1),'deportivotricolorwilde':(0,1),
        'atlsanjulianptosanjulian':(1,0),'deportivorocageneralroca':(2,0)}
    out=[]; excluidos=[];notas=[]
    for jogo in jogos:
        clubes=jogo['clubes'];marcadores=[[],[]]
        for lado,lista in enumerate(jogo['gols']):
            for s in lista:
                if any(v in s.lower() for v in ('clasific','elimin','fallo','suspen','susp.','tribuna','presentó','incidente')):
                    continue
                nome=re.sub(r'^(?:(?:\d+(?:[+\-]\d+)?\s*)?(?:pt|st|p\.t|s\.t)\.?\s+|\d+[\'’°]\s*)','',s,flags=re.I)
                proprio=bool(re.search(r'\(e\s*/?\s*c\)',nome,re.I))
                nome=re.sub(r'\s*\((?:p|e\s*/?\s*c)\)\s*$','',nome,flags=re.I).strip()
                if 2<=len(nome.split())<=5 and all(t.replace('-','').replace('’','').replace("'","").isalpha()
                                                   for t in nome.split()) and not nome.isupper():
                    marcadores[1-lado if proprio else lado].append(nome)
                else:excluidos.append(s)
        chave=normalizar(jogo['campo'][0])
        tribunal=any('Fallo' in s for grupo in jogo['gols'] for s in grupo)
        placar=retificacoes[chave] if tribunal and chave in retificacoes else tuple(map(int,jogo['placar']))
        linha=[jogo['regiao'],jogo['zona'],jogo['dia'],*(indice[i] for i in clubes),*placar,marcadores]
        out.append(linha)
        if tribunal:notas.append({'partida':linha[:7],'publicado':jogo['placar'],'ocorrencia':jogo['gols']})
    check(len(notas)==6,'Ocorrências disciplinares divergentes')
    rel={'fontes':{dia:f'https://www.ascensodelinterior.com.ar/tdi/resultados/{k}/torneo-regional-2026---fecha-{dia}/'
                   for dia,k in enumerate(FECHAS,1)},'campos':['regiao','zona','rodada','mandante_indice','visitante_indice','gols_m','gols_v','nomes_com_gol_por_clube'],
         'jogos':out,'tribunal':notas,'grafias_sem_identidade_completa':sorted(set(excluidos))}
    saida.write_text(json.dumps(rel,ensure_ascii=False,separators=(',',':'))+'\n','utf8')
    return len(jogos),len(notas)

if __name__=='__main__':
    import sys
    pasta=Path(sys.argv[1]);print(publicar(pasta,Path(sys.argv[2]),Path(sys.argv[3])))
