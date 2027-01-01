"""Fase regular, Torneo Competencia e acesso da Segunda AUF."""
import json

from primera_auf import DIR, tabela, vencedor

SEGUNDA=json.loads((DIR/'segunda_2026.json').read_bytes())


def playoff(ordem, competencia):
    if len(ordem)!=14 or len(set(ordem))!=14 or competencia not in ordem:
        raise ValueError('Campo do playoff da Segunda incompleto')
    clubes=ordem[2:6] if competencia in ordem[:5] else ordem[2:5]+[competencia]
    return [(clubes[3],clubes[0]),(clubes[2],clubes[1])]


def serie(ida, volta):
    _, _, casa, fora, x, y, *_=ida
    _, _, v, c, z, w, p, q, *_=volta
    if (v,c)!=(fora,casa) or None in (x,y,z,w):
        raise ValueError('Volta da série de acesso incompleta')
    pontos=(3*(x>y)+(x==y)+3*(w>z)+(w==z),3*(x<y)+(x==y)+3*(z>w)+(w==z))
    chaves=((pontos[0],x+w,q),(pontos[1],y+z,p))
    if chaves[0]==chaves[1]:
        raise ValueError('Série de acesso sem desempate')
    return casa if chaves[0]>chaves[1] else fora


def apurar_2026():
    j=SEGUNDA['jogos']
    grupos=[tabela(j[k]) for k in ('competencia_a','competencia_b')]
    if tuple(g[0][0] for g in grupos)!=tuple(j['competencia_final'][0][2:4]):
        raise ValueError('Final do Competencia divergente')
    competencia=vencedor(j['competencia_final'][0])
    reg=j['competencia_a']+j['competencia_b']+j['regular']
    ajuste=SEGUNDA['ajuste']
    decisao,=[p for p in reg if p[:6]==ajuste]
    a,b=decisao[2:4]
    anual=tabela(reg,((a,3),(b,-3)))
    for row in anual:
        if row[0] in (a,b):
            delta=1 if row[0]==b else -1
            row[3]+=delta
            row[5]-=delta
    ordem=[t[0] for t in anual]
    chaves=playoff(ordem,competencia)
    if chaves!=[tuple(x[2:4]) for x in j['playoffs'][:2]]:
        raise ValueError('Semifinalistas divulgados pela AUF divergem')
    finalistas=[serie(ida,volta) for ida,volta in zip(j['playoffs'][:2],j['playoffs'][2:4],strict=True)]
    if j['playoffs'][4][2:4]!=finalistas[::-1]:
        raise ValueError('A final do terceiro acesso diverge da semifinal')
    return {'anual':anual,'competencia':competencia,'diretos':ordem[:2],'finalistas':finalistas[::-1]}
