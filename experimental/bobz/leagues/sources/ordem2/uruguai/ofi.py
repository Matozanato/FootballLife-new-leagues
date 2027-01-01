"""Reconstitui as vagas das duas Copas do Interior pelos jogos da edição."""
from collections import Counter, defaultdict
from pathlib import Path
import json

OFI=json.loads(Path(__file__).with_name('ofi_2026.json').read_text('utf8'))


def exigir(condicao, mensagem):
    if not condicao:
        raise ValueError(mensagem)


def tabela(jogos):
    totais=defaultdict(lambda:[0,0,0])
    for jogo in jogos:
        gols=jogo['gols']
        for lado,clube in enumerate((jogo['local'],jogo['visitante'])):
            pro,contra=gols[lado],gols[1-lado]
            vetor=totais[clube]
            vetor[0]+=3 if pro>contra else int(pro==contra)
            vetor[1]+=pro-contra
            vetor[2]+=pro
    return dict(totais)


def equipes(jogos):
    return {j[k] for j in jogos for k in ('local','visitante')}


def vencedores(jogos,pernas=2):
    chaves=defaultdict(list)
    for jogo in jogos:
        chaves[frozenset((jogo['local'],jogo['visitante']))].append(jogo)
    saida=[]
    for clubes,partidas in chaves.items():
        exigir(len(clubes)==2 and len(partidas)==pernas,f'Chave incompleta {clubes}')
        if pernas==2:
            exigir(len({j['local'] for j in partidas})==2,f'Mandos repetidos {clubes}')
        t=tabela(partidas)
        a,b=clubes
        if t[a][:2]!=t[b][:2]:
            saida.append(max(clubes,key=lambda c:t[c][:2]))
        else:
            ultima=max(partidas,key=lambda j:j['rodada'])
            pk=ultima.get('penaltis')
            exigir(pk and pk[0]!=pk[1],f"Disputa não resolvida {ultima['comet']} {clubes}")
            saida.append(ultima['local'] if pk[0]>pk[1] else ultima['visitante'])
    return set(saida)


def por_merito(clubes,estatisticas,desempate=()):
    """A ordem documentada de fair play/sorteio só interfere após P, SG e GP."""
    prioridade={t:-i for i,t in enumerate(desempate)}
    return sorted(clubes,key=lambda t:(estatisticas[t],prioridade.get(t,-1000),-t),reverse=True)


def classificar(edicao=OFI):
    resumo={}
    for divisao,todos in edicao['jogos'].items():
        fases=defaultdict(list)
        for jogo in todos:fases[jogo['fase']].append(jogo)
        serie=defaultdict(list)
        for jogo in fases['grupos']:serie[jogo['serie']].append(jogo)
        exigir(all(len(j)==12 and len(equipes(j))==4 and len({(x['local'],x['visitante']) for x in j})==12 for j in serie.values()),'Série incompleta')
        totais=tabela(fases['grupos'])
        for decisao in edicao.get('decisoes_grupos',{}).get(divisao,{}).values():
            for tid,ajustado in decisao['pontos_e_saldo'].items():
                totais[int(tid)][:2]=ajustado
        grupos={s:por_merito(equipes(j),totais) for s,j in serie.items()}
        primeiros={v[0] for v in grupos.values()}
        segundos={v[1] for v in grupos.values()}
        avancam=primeiros|segundos
        extra={}
        if divisao=='B':
            ganham=vencedores(fases['preliminar'])
            candidatos=equipes(fases['preliminar'])-ganham
            melhor=por_merito(candidatos,tabela(fases['preliminar']))[0]
            exigir((ganham|{melhor})==equipes(fases['grupos']) & equipes(fases['preliminar']),'Repescado da primeira fase B divergente')
            diretos=set(por_merito(segundos,totais)[:2])
            exigir(equipes(fases['repechaje'])==segundos-diretos,'Repescagem da B divergente')
            avancam=primeiros|diretos|vencedores(fases['repechaje'],1)
            extra={'melhor_perdedor_preliminar':melhor,'segundos_diretos':sorted(diretos)}
        exigir(avancam==equipes(fases['oitavas']),f'Oitavas {divisao}: {avancam ^ equipes(fases["oitavas"])}')
        quartas=vencedores(fases['oitavas'])
        exigir(quartas==equipes(fases['quartas']),f'Quartas divergentes em {divisao}')
        if divisao=='A':
            perdedores=avancam-quartas
            melhores=set(por_merito(perdedores,tabela(fases['oitavas']))[:4])
            exigir(melhores==equipes(fases['permanencia']),f'Permanência {melhores ^ equipes(fases["permanencia"])}')
            extra['copa_auf_e_permanencia']=sorted(quartas|vencedores(fases['permanencia']))
        semis=vencedores(fases['quartas'])
        exigir(semis==equipes(fases['semis']),f'Semifinal divergente em {divisao}')
        final=vencedores(fases['semis'])
        exigir(final==equipes(fases['final']),f'Final divergente em {divisao}')
        campeao,=vencedores(fases['final'])
        resumo[divisao]={'jogos':dict(Counter(j['fase'] for j in todos)),'series':grupos,
                         'semifinalistas':sorted(semis),'finalistas':sorted(final),'campeao':campeao,**extra}
    return resumo


def abertura(permanencia,promovidos,departamentais,ano=2027,edicao=OFI):
    entrada=[*permanencia,*promovidos,*departamentais]
    catalogo={c['id']:c for c in edicao['clubes']}
    exigir((len(permanencia),len(promovidos),len(departamentais))==(10,4,18),'A OFI exige 10+4+18')
    exigir(len(set(entrada))==32 and set(entrada)<=catalogo.keys(),'Inscrição duplicada ou desconhecida')
    exigir(len({catalogo[c]['departamento_competitivo'] for c in departamentais})==18,'Representação territorial duplicada')
    exigir(ano not in (2027,2028) or 78820 not in entrada,'Peñarol suspenso pela OFI')
    return entrada


if __name__=='__main__':
    r=classificar()
    print(json.dumps(r,ensure_ascii=False,indent=2))
    print(abertura(r['A']['copa_auf_e_permanencia'],r['B']['semifinalistas'],OFI['vagas_departamentais_projetadas_2027']))
