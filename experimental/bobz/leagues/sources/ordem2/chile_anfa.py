"""Apura as duas divisões da ANFA e a fronteira com a Segunda profissional."""
from collections import Counter
from itertools import product
import json
from pathlib import Path

from abertura import check
from chile_segunda import tabela

EDICAO=json.loads(Path(__file__).with_name('chile_anfa_2026.json').read_bytes())


def decidir(*jogos):
    _,casa,fora,x,y,p,q=jogos[0]
    if len(jogos)==2:
        _,a,b,g,h,pp,qq=jogos[1]
        check((a,b)==(fora,casa),'Volta sem mando invertido')
        x+=h;y+=g;p,q=qq,pp
    margem=x-y or p-q
    check(margem,'Decisão sem vencedor')
    return (casa,fora) if margem>0 else (fora,casa)


def apurar():
    ed=EDICAO
    ordenados={}
    for fase,t in ed['tabelas'].items():
        times=[r[0] for r in t]
        grade=ed['jogos'][fase]
        check(len(set(times))==14 and len(grade)==182 and Counter((r[2],r[3]) for r in grade)==Counter(
              (a,b) for a,b in product(times,repeat=2) if a!=b),f'Grade {fase} inválida')
        for rodada in range(1,27):
            check(Counter(c for r in grade if r[0]==rodada for c in r[2:4])==Counter(times),
                  f'Rodada {fase}{rodada} inválida')
        stats=tabela(times,grade,{})
        if fase=='A':key=lambda r:(r[1],r[6]-r[7],r[6],r[3],r[8])
        else:key=lambda r:(r[1],r[3],r[6]-r[7],-r[7])
        stats.sort(key=key,reverse=True)
        check([v[:8] for v in stats]==t,f'Tabela {fase} diverge dos placares arquivados')
        ordenados[fase]=times
    a,n,s=(ordenados[k] for k in 'ANS')
    check(len(set(a+n+s))==42,'Clube inscrito em duas zonas ou categorias')
    k=ed['mata_mata']
    semis=k['A_semifinais'];final,=k['A_final']
    check(semis[0][1:3]==[a[4],a[1]] and set(semis[2][1:3])=={a[2],a[3]},'Semifinais da A divergentes')
    check(set(final[1:3])=={decidir(*semis[:2])[0],decidir(*semis[2:])[0]},'Final da A divergente')
    t=k['B_titulo'];check(set(t[0][1:3])=={n[0],s[0]},'Final nacional da B divergente')
    desempate,=k['B_desempate']
    check(set(desempate[1:3])=={s[2],s[3]} and ed['tabelas']['S'][2][1]==ed['tabelas']['S'][3][1],
          'O terceiro lugar da zona Sul não está empatado')
    acesso=k['B_acesso']
    check(set(acesso[0][1:3])=={n[2],s[1]} and set(acesso[2][1:3])=={decidir(desempate)[0],n[1]},
          'Liguilla da B divergente')
    up,bye=zip(decidir(*acesso[:2]),decidir(*acesso[2:]),strict=True)
    promos=k['promocao']
    check(promos[0][1:3]==[bye[0],a[10]] and promos[2][1:3]==[bye[1],a[11]],'Promoção A–B divergente')
    promovidos=[decidir(*promos[:2])[0],decidir(*promos[2:])[0]]
    return {'A_acessos':[a[0],decidir(final)[0]],'A_descensos':a[-2:],
            'B_titulo':decidir(*t)[0],'B_acessos':[n[0],s[0],*up],'B_descensos':n[-2:]+s[-2:],
            'promocao':promovidos,'regulares':sum(map(len,ed['jogos'].values())),
            'eliminatorios':sum(map(len,k.values()))}


def virada(segunda,elegiveis,candidatos_b,resultado=None):
    r=resultado or apurar()
    a={j[0] for j in EDICAO['tabelas']['A']}
    b={j[0] for g in 'NS' for j in EDICAO['tabelas'][g]}
    segunda=set(segunda);elegiveis=set(elegiveis)
    check(len(segunda)==2 and not segunda&(a|b),'Os rebaixados da Segunda divergem')
    sai_a=set(r['A_acessos'])&elegiveis
    entram_a=segunda&elegiveis
    b_sobem=set(r['B_acessos'])|b.intersection(r['promocao'])
    a_caem=set(r['A_descensos'])|a.intersection(set(EDICAO['mata_mata']['promocao'][i][2] for i in (0,2))-set(r['promocao']))
    nova_a=a-sai_a-a_caem|entram_a|b_sobem
    nova_b=b-b_sobem-set(r['B_descensos'])|a_caem
    vagas=28-len(nova_b)
    novos=list(dict.fromkeys(candidatos_b))
    check(not (set(novos)&(nova_a|a|b|segunda)), 'Candidatura nova duplica um clube da pirâmide')
    return {'A':sorted(nova_a),'B':sorted(nova_b|set(novos[:vagas])),
            'Segunda_acessos':sorted(sai_a),'A_rebaixados_da_Segunda':sorted(entram_a),'B_vagas':vagas-len(novos[:vagas])}


if __name__=='__main__':
    print(json.dumps(apurar(),ensure_ascii=False,indent=2))
