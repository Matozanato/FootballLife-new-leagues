"""Liga1 2026. Grade do mundo e apuração dos arts. 7–10 e 13–15 da LFPP."""
import argparse
from collections import Counter
import ctypes
from datetime import date
from itertools import groupby
import json
from pathlib import Path
import sys

DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(DIR.parent))
from expandir import PROJECT, check, cid, index, table_dir, u32

DADOS = json.loads((DIR/'liga1_2026.json').read_bytes())


def confrontos():
    clubes = set(DADOS['ids'].values())
    volta = [[tuple(j) for j in rodada] for rodada in DADOS['rodadas_clausura']]
    check(len(volta)==17 and len(clubes)==18,'Campo incompleto na Liga1')
    for rodada in volta:
        check(Counter(t for j in rodada for t in j)==Counter(clubes),'Clube repetido na rodada')
    check(len({frozenset(j) for rod in volta for j in rod})==153,'Confronto ausente ou duplicado')
    return [[(v,m) for m,v in r] for r in volta] + volta


def receita(original):
    rodadas = confrontos()
    datas = [(date.fromisoformat('2026-'+d)-date(2026,1,1)).days for d in DADOS['datas_de_referencia']]
    check(len(datas)==34 and datas==sorted(set(datas)), 'Calendário peruano inválido')
    grade = [226,18|0x300,34,306]
    for numero, rodada in enumerate(rodadas,1):
        for m,v in rodada:
            grade.extend((numero,m,v))
    nova = 'xline fl26_swiss_brgrid '+' '.join(map(str,grade))
    linhas = original.decode('utf8').splitlines()
    prefixo = 'xline fl26_swiss_br_dates '
    i, = [i for i,l in enumerate(linhas) if l.startswith(prefixo)]
    blocos = list(map(int,linhas[i][len(prefixo):].split()))
    pos = 0
    registros = {}
    while pos<len(blocos):
        rid,n = blocos[pos:pos+2]
        check((rid,n) not in registros and 0<n<=64 and pos+2+n<=len(blocos),'Calendário corrompido')
        registros[rid,n]=blocos[pos+2:pos+2+n]
        pos += 2+n
    anterior = [l for l in linhas if l.startswith('xline fl26_swiss_brgrid 226 ')]
    check(anterior in ([],[nova]) and registros.get((226,34),datas)==datas,'Grade peruana em conflito')
    if not anterior:
        linhas.append(nova)
    if (226,34) not in registros:
        linhas[i]+=' '+' '.join(map(str,[226,34,*datas]))
    quebra='\r\n' if b'\r\n' in original else '\n'
    return (quebra.join(linhas)+quebra).encode(),grade


def pontos(campo,jogos,ajustes):
    stats={t:[ajustes.get(t,0),0,0] for t in campo}
    for m,v,g,h in jogos:
        if m in stats and v in stats:
            for a,x,y in [(m,g,h),(v,h,g)]:
                s=stats[a]
                s[0]+=3 if x>y else int(x==y)
                s[1]+=x-y
                s[2]+=x
    return stats


def tabela(campo,jogos,ajustes,disciplina,sorteio,*,anual):
    check(set(ajustes)<=set(campo) and set(disciplina)==set(campo)
          and all(type(n) is int for n in ajustes.values()) and
          all(type(n) is int and n>=0 for n in disciplina.values()),'Dados administrativos incompletos')
    geral=pontos(campo,jogos,ajustes)
    ordem=[]
    for _,bloco in groupby(sorted(campo,key=geral.get,reverse=True),key=geral.get):
        times=list(bloco)
        direto=pontos(times,jogos,{}) if anual and len(times)>1 else {}
        def desempate(t):
            return (*direto.get(t,()),-disciplina[t])
        for _,final in groupby(sorted(times,key=desempate,reverse=True),key=desempate):
            empatados=list(final)
            if len(empatados)>1:
                opcoes=[s for s in sorteio if len(s)==len(empatados) and set(s)==set(empatados)]
                check(len(opcoes)==1,'Sorteio oficial necessário para '+str(sorted(empatados)))
                empatados=opcoes[0]
            ordem.extend(empatados)
    return ordem


def tabelas(campo,etapas):
    check(len(campo)==len(set(campo))==18 and len(etapas)==2,'Esperados 18 times e dois turnos')
    turnos=[]
    pares=[]
    for fase in etapas:
        jogos=fase['jogos']
        check(len(jogos)==153 and all(len(j)==4 and j[0] in campo and j[1] in campo and j[0]!=j[1]
              and all(type(n) is int and n>=0 for n in j[2:]) for j in jogos),'Partidas inválidas')
        check(len({frozenset(j[:2]) for j in jogos})==153,'Confrontos de turno duplicados')
        pares.append({(j[0],j[1]) for j in jogos})
        turnos.append(tabela(campo,jogos,fase['ajustes'],fase['disciplina'],fase['sorteio'],anual=False))
    check(pares[1]=={(b,a) for a,b in pares[0]},'Mandos dos turnos incompatíveis')
    return turnos


def chaves(apertura,clausura,anual):
    check(len(anual)==len(set(anual))==18 and {apertura,clausura}<=set(anual),'Tabela anual inválida')
    if apertura==clausura:
        check(apertura==anual[0],'Campeão dos dois turnos fora do topo anual: exigir resolução')
        return 'vice',[(anual[3],anual[2])],[anual[1]]
    elegiveis={apertura,clausura} & set(anual[:8])
    times=[t for t in anual if t in set(anual[:2]) | elegiveis]
    if len(times)==2:
        return 'titulo',[],times
    if len(times)==4:
        return 'titulo',[(times[3],times[0]),(times[2],times[1])],[]
    direto,=list(elegiveis & set(anual[:2])) or [times[0]]
    outros=[t for t in times if t!=direto]
    return 'titulo',[(outros[1],outros[0])],[direto]


def duelo(dados,confronto):
    ida,volta=dados['jogos']
    a,b=confronto
    check(ida[:2]==[a,b] and volta[:2]==[b,a] and
          all(len(j)==4 and all(type(v) is int and v>=0 for v in j[2:]) for j in (ida,volta)),
          'Mando ou placar incorreto')
    saldo=ida[2]-ida[3]+volta[3]-volta[2]
    pen=dados.get('penaltis')
    if saldo==0:
        check(isinstance(pen,list) and len(pen)==2 and pen[0]!=pen[1] and
              all(type(v) is int and v>=0 for v in pen),'Pênaltis da volta necessários')
        saldo=pen[1]-pen[0]
    else:
        check(pen is None,'Pênaltis sem empate')
    return (a,b) if saldo>0 else (b,a)


def fechar(campo,etapas,sorteio_anual,semis,final,*,ajustes_anuais=None,jogos_anuais=None):
    a,c=tabelas(campo,etapas)
    ajustes=ajustes_anuais if ajustes_anuais is not None else {
        t:sum(e['ajustes'].get(t,0) for e in etapas) for t in campo}
    disciplina={t:sum(e['disciplina'][t] for e in etapas) for t in campo}
    jogos=etapas[0]['jogos']+etapas[1]['jogos']
    if jogos_anuais is not None:
        check(len(jogos_anuais)==306 and all(len(j)==4 and all(type(g) is int and g>=0 for g in j[2:])
              for j in jogos_anuais) and Counter((m,v) for m,v,_,_ in jogos_anuais)==
              Counter((m,v) for m,v,_,_ in jogos),'Retificações da acumulada incompatíveis com o calendário')
        jogos=jogos_anuais
    anual=tabela(campo,jogos,ajustes,disciplina,sorteio_anual,anual=True)
    tipo,pares,diretos=chaves(a[0],c[0],anual)
    check(len(semis)==len(pares),'Número incorreto de semifinais')
    resultados=[duelo(entrada,par) for par,entrada in zip(pares,semis)]
    vagas=sorted([*diretos,*(ganhador for ganhador,_ in resultados)],key=anual.index,reverse=True)
    podium=[*duelo(final,vagas)]
    if tipo=='vice':
        podium.insert(0,a[0])
    podium+=sorted((perdeu for _,perdeu in resultados),key=anual.index)
    posicoes=podium+[t for t in anual if t not in podium]
    return {'apertura':a[0],'clausura':c[0],'anual':anual,'ordem_final':posicoes,
            'libertadores':posicoes[:4],'sul_americana':posicoes[4:8],'descensos':anual[-2:]}


def integrar(candidata):
    sider=candidata/'SiderAddons'
    mundo=sider/'livecpk/_FL26Brasil'
    caminhos=[mundo/'fl26world.txt',sider/'modules/fl26world.txt']
    original=caminhos[0].read_bytes()
    check(original==caminhos[1].read_bytes(),'Receitas não coincidem')
    ins=index(table_dir(mundo)/'CompetitionEntry.bin','CompetitionEntry')
    check({u32(r,0) for r in ins.values() if cid(r,8,11)==232}==set(DADOS['ids'].values()),'Inscritos divergentes')
    nova,grade=receita(original)
    dll=ctypes.CDLL(str((sider/'modules/fl26brasil.dll').resolve()))
    carga=(ctypes.c_uint32*len(grade))(*grade)
    check(dll.fl26_swiss_brgrid(carga,len(grade))==306,'A DLL desta candidata não comporta os 306 confrontos')
    for caminho in caminhos:
        caminho.write_bytes(nova)
    return {'clubes':18,'rodadas':34,'partidas':306}


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('candidata',type=Path)
    alvo=cli.parse_args().candidata.resolve(strict=True)
    check(alvo.is_relative_to(PROJECT/'.work') or
          (alvo.parent==PROJECT/'entregas' and alvo.name.startswith('Ordem 2')),'Use uma cópia de desenvolvimento')
    print(integrar(alvo))
