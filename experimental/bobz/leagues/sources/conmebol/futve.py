"""Integra o calendário regular da Liga FUTVE e reproduz as tabelas oficiais de 2026."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from integrar_piramides import PROJECT, campo, check, index, table_dir

DIR=Path(__file__).resolve().parent
sys.path.insert(0,str(DIR.parent/'piramides'))
from grades import DATAS, DESVIOS, GRADE, gerar, validar_dll

DADOS=json.loads((DIR/'futve_2026.json').read_bytes())


def campeonato(campo_atual,abertura=21):
    rodadas=[]
    mandos=set()
    for nome in ('apertura','clausura'):
        etapa=DADOS[nome]
        check(set(map(int,etapa['tabela']))==set(campo_atual),'Inscritos divergentes no cadastro da Liga FUTVE')
        tabela={t:[0]*6 for t in campo_atual}
        turno=[[] for _ in range(13)]
        for n,dia,a,b,x,y in etapa['jogos']:
            check((a,b) not in mandos and a!=b and 1<=n<=13,'Confronto repetido ou jornada inválida')
            mandos.add((a,b))
            turno[n-1].append((dia,a,b))
            for id,gf,gc in [(a,x,y),(b,y,x)]:
                dados=tabela[id]
                dados[0 if gf>gc else 1 if gf==gc else 2]+=1
                dados[3]+=gf
                dados[4]+=gc
                dados[5]+=3 if gf>gc else int(gf==gc)
        check(all(Counter(c for _,a,b in jogos for c in (a,b))==Counter(campo_atual) for jogos in turno),
              f'Rodada incompleta no {nome}')
        check(tabela=={int(k):v for k,v in etapa['tabela'].items()},f'Placar ou tabela oficial divergente no {nome}')
        rodadas.extend(turno)
    # A Liga confirmou 22–24/01 em seu canal oficial. A grade conserva os mandos de 2026.
    return gerar(228,campo_atual,rodadas,14,{1:abertura})


def montar(original,campo_atual):
    return mesclar_grade(original,228,*campeonato(campo_atual),adaptar_rcal=True)


def mesclar_grade(original,rid,grade,calendario,desvios,adaptar_rcal=False):
    linhas=original.decode('utf8').splitlines()
    saida=GRADE+' '.join(map(str,grade))
    previas=[l for l in linhas if l.startswith(GRADE+str(rid)+' ')]
    check(previas in ([],[saida]),f'A liga {rid} já possui outra grade')
    if not previas:
        linhas.append(saida)
    for prefixo,novos in ((DATAS,calendario),(DESVIOS,desvios)):
        p,=[i for i,l in enumerate(linhas) if l.startswith(prefixo)]
        atual=list(map(int,linhas[p][len(prefixo):].split()))
        encontrados=[]
        if prefixo==DATAS:
            i=0
            while i<len(atual):
                check(i+2<=len(atual) and 0<atual[i+1]<=52,'Bloco de calendário inválido')
                j=i+2+atual[i+1]
                check(j<=len(atual),'Bloco de calendário truncado')
                if atual[i]==rid: encontrados.extend(atual[i:j])
                i=j
        else:
            check(atual[0]==2026 and (len(atual)-1)%5==0,'Remarcações de edição incompatível')
            encontrados=[n for i in range(1,len(atual),5) if atual[i]==rid for n in atual[i:i+5]]
        check(not encontrados or encontrados==novos,f'Calendário {rid} em conflito')
        if not encontrados and novos:
            linhas[p]+=' '+' '.join(map(str,novos))
    if adaptar_rcal:
        antigo=f'rcal {rid} 51 339 0 0 96 16'
        novo=f'rcal {rid} {calendario[2]} {calendario[-1]} 0 0 32 2'
        check(linhas.count(antigo)+linhas.count(novo)==1,f'rcal {rid} não reconhecido')
        if antigo in linhas: linhas[linhas.index(antigo)]=novo
    sep='\r\n' if b'\r\n' in original else '\n'
    return (sep.join(linhas)+sep).encode()


def integrar(alvo):
    alvo=alvo.resolve(strict=True)
    check(alvo.is_relative_to(PROJECT/'.work') or
          (alvo.parent==PROJECT/'entregas' and alvo.name.startswith('Ordem 2')),'Selecione uma candidata de desenvolvimento')
    mod=alvo/'SiderAddons/modules'
    mundo=alvo/'SiderAddons/livecpk/_FL26Brasil'
    receitas=[mod/'fl26world.txt',mundo/'fl26world.txt']
    db=table_dir(mundo)
    _,ids=campo(list(index(db/'CompetitionEntry.bin','CompetitionEntry').values()),236)
    texto=montar(receitas[0].read_bytes(),ids)
    check(texto==montar(receitas[1].read_bytes(),ids),'Receitas divergentes')
    evidencia=validar_dll(mod/'fl26brasil.dll',texto)
    for p in receitas:
        if p.read_bytes()!=texto:
            tmp=p.with_suffix('.futve.tmp')
            tmp.write_bytes(texto)
            tmp.replace(p)
    return evidencia


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('candidata',type=Path)
    print(integrar(p.parse_args().candidata))
