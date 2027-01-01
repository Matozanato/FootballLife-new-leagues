"""Aplica à abertura projetada da Copa do Brasil os campeões estaduais verificados."""
import argparse
import json
from pathlib import Path
import re
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from expandir import check


def corrigir(raw,campeoes,trocas=(),segunda_fase=()):
    linhas=raw.decode('utf8').splitlines(keepends=True)
    prefixo='xline fl26_swiss_brcup_'
    def localizar(comando):
        [i]=[i for i,l in enumerate(linhas) if l.startswith(prefixo+comando+' 2027 ')]
        dados=list(map(int,linhas[i].split()[3:]))
        check(len(set(dados))==len(dados)==128,f'{comando}: quadro duplicado ou incompleto')
        return i,dados
    s,campo=localizar('seed')
    r,rnc=localizar('rnc')
    check(set(campo)==set(rnc),'Campeões estaduais devem usar o mesmo campo do ranking')
    estaduais=set(campo[:102])
    for origem,destino,antes in trocas:
        check(origem in estaduais and destino not in rnc and (not antes or antes in rnc) and origem!=antes,
              f'Troca estadual inválida {origem} → {destino}')
        estaduais.remove(origem);estaduais.add(destino)
        rnc.remove(origem)
        rnc.insert(rnc.index(antes) if antes else len(rnc),destino)
    lista=[tid for tid in rnc if tid in estaduais]
    campeoes=set(campeoes)
    prioridade=campeoes|set(segunda_fase)
    diretos=sorted(lista,key=lambda tid:tid not in prioridade)[:66]
    direto=set(diretos)
    fase1=[t for t in lista if t not in direto]
    fase2=[t for t in lista if t in direto]
    check(len(fase1)==36 and len(fase2)==66 and not prioridade&set(fase1),'Classificado prioritário colocado na fase 1')
    primeiro=[t for jogo in zip(fase1[:18],reversed(fase1[18:]),strict=True) for t in jogo]
    abertura=[*primeiro,*fase2,*campo[102:]]
    check(len(set(abertura))==128 and set(abertura)==set(rnc),'O campo corrigido diverge do RNC')
    for i,k,valores in ((s,'seed',abertura),(r,'rnc',rnc)):
        quebra=re.search(r'[\r\n]*$',linhas[i])[0]
        linhas[i]=prefixo+k+' 2027 '+' '.join(map(str,valores))+quebra
    info={'campo':abertura,'fases':{k:[v for v in parte if v in campeoes]
          for k,parte in ((1,abertura[:36]),(2,abertura[36:102]),(3,abertura[102:108]),(5,abertura[108:]))},
          'campeoes_ausentes':sorted(campeoes-set(abertura)),'trocas':list(trocas)}
    return ''.join(linhas).encode(),info


# As âncoras correspondem à ordem RNC 2026 já adotada no restante do quadro.
TROCAS=(
    (76473,76589,73431),(76590,76588,0),                  # Acre
    (76486,76598,0),(76600,76599,0),                      # Amapá
    (76606,76460,5048),                                  # Maranhão
    (76474,76485,76508),(76643,73400,76471),              # Sergipe
    (73433,73401,76444),(73403,2460,5767),                # Santa Catarina
    (73405,76450,0),(2465,5139,73413),(5911,76452,0),    # São Paulo, completa a sexta vaga
)


def abertura(raw,auditoria):
    campeoes={c['team_id'] for c in auditoria['campeoes']}
    check(len(campeoes)==27,'A referência precisa cobrir as 27 federações')
    lado,rel=corrigir(raw,campeoes,TROCAS,segunda_fase=(76599,))
    campo=rel['campo']
    check(not rel['campeoes_ausentes'] and set(campeoes)==set().union(*map(set,rel['fases'].values())),
          'Campeão ausente na edição projetada')
    for uf,esperados in {
        'AC':(76588,76589,76439),'AP':(76598,76599,76465),'MA':(76437,73411,76460),
        'SE':(76485,73400,73409),'SC':(73401,4108,2460,73427),
        'SP':(73431,76450,73407,5139,76452,76871),
    }.items():
        check(set(esperados)<=set(campo[:102]),f'Abertura provisória de {uf} incompleta')
    check(all(t in campo[36:102] for t in (73430,73425,76490,76437,76624,76520,76588,76598,73401,76485)),
          'Um campeão estadual perdeu a preferência de fase')
    rel.update({
        'edicao':2027,'regulamento_anterior':2026,'oficial':False,
        'fontes':auditoria['fontes'],
        'segundo_finalista_ap_fase_2':76599,
        'campeoes_por_uf':auditoria['campeoes'],
        'criterios_provisorios':{
            'SC':'Criciúma disputa a fase estadual no cenário sem promoção nacional. Joinville conserva provisoriamente a vaga da Copa SC. O título e a inscrição podem mudar o quarto nome.',
            'SP':'O cenário usa a Série A já projetada na candidata, com Corinthians e Mirassol. O quinto indicado do Paulista é Primavera nesse cenário. A última rodada pode trocar a indicação.',
            'Fase 3 e Série A':'O cenário preserva as rotas nacionais e regionais provisionadas. Os resultados do Brasileiro, os playoffs e os atos da CBF decidem as vagas efetivas.',
            'Ranking':'RNC 2026 de referência. As novas inscrições sem pontuação no RNC entram por ordem determinada. A atualização de 2027 ainda pode modificar mandos.',
        },
    })
    return lado,rel


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ('receita','auditoria','saida','relatorio'):parser.add_argument(k,type=Path)
    args=parser.parse_args()
    raw,rel=abertura(args.receita.read_bytes(),json.loads(args.auditoria.read_bytes()))
    args.saida.write_bytes(raw)
    args.relatorio.write_text(json.dumps(rel,ensure_ascii=False,indent=1)+'\n','utf8')
