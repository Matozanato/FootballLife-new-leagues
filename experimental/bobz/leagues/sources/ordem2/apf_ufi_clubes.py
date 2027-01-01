"""Cadastros dos campeões departamentais da Copa Paraguay de 2026."""
import argparse
import json
from pathlib import Path

from abertura import check
from apf_c_clubes import FONTE,extrair
from cadastros_piramides import montar_cadastros,publicar_cadastros

CLUBES=(
    (78730,'Deportivo Ñepytyvó','Yby Yaú',()),
    (78731,'4 de Mayo','Capiibary',('4 de Mayo de Capiibary',)),
    (78732,'Teniente Fariña','Caacupé',('Teniente Fariña de Cordillera','Teniente Fariña de Caacupé')),
    (78733,'3 de Mayo de Garay','General Eugenio A. Garay',('3 de Mayo','3 de Mayo de Guairá')),
    (78734,'Deportivo Yhú','Yhú',('Deportivo Yhú de Caaguazú',)),
    (78735,'14 de Mayo de Caazapá','Fulgencio Yegros',('14 de Mayo',)),
    (78736,'Atlético Campo Florido','José Leandro Oviedo',('Campo Florido','Atlético Campo Florido de Itapúa')),
    (78737,'15 de Agosto FBC','Santiago',('15 de Agosto','15 de Agosto de Misiones')),
    (78738,'Atlético Guaraní','La Colmena',('Atlético Guaraní de Paraguarí','Atlético Guaraní de La Colmena')),
    (78739,'Deportivo Santa Mónica','Minga Guazú',('Santa Mónica','Santa Mónica de Alto Paraná')),
    (78740,'Juventud Ypanense','Ypané',('Juventud Ypanense de Central',)),
    (78741,'Sportivo Oliveño','Villa Oliva',('Sportivo Oliveño de Ñeembucú',)),
    (78742,'Deportivo Obrero','Capitán Bado',('Deportivo Obrero de Amambay','Deportivo Obrero de Capitán Bado')),
    (78743,'General Caballero de Katueté','Katueté',('General Caballero de Canindeyú','General Caballero (Katueté)')),
    (78744,'10 de Julio','Remansito',('10 de Julio de Presidente Hayes','10 de Julio de Villa Hayes')),
    (78745,'Atlético Naciones Unidas','Filadelfia',('Naciones Unidas','Atl. Naciones Unidas de Boquerón','Atlético Naciones Unidas de Boquerón')),
    (78746,'General Caballero de Fuerte Olimpo','Fuerte Olimpo',('General Caballero (Fuerte Olimpo)','General Caballero de Alto Paraguay')),
)
ARTIGOS={n:FONTE+n for n in (
    'juventud-ypanense-inscribe-su-nombre-en-la-segunda-fase','santa-monica-logra-su-clasificacion',
    'el-3-de-mayo-consigue-el-boleto-de-clasificacion','el-15-de-agosto-de-misiones-clasifica-a-la-segunda-fase-copa-py',
    'campo-florido-de-itapua-clasificado-a-segunda-fase','4-de-mayo-continua-en-la-copa-de-todos',
    'deportivo-obrero-se-apunta-en-la-siguiente-instancia','fernando-de-la-mora-se-mete-a-los-octavos-de-final',
    'naciones-unidas-y-10-de-julio-cierran-la-fase-1-de-la-copa-paraguay',
)}
ARTIGOS['obrero-nepytyvo-amambay']='https://amambaynews.com/deportivo-obrero-de-capitan-bado-gana-en-penales-y-pasa-a-la-proxima-ronda-de-la-copa-paraguay.html'
ARTIGOS['capiibary-katuete-abc']='https://www.abc.com.py/deportes/futbol/copa-paraguay/2026/06/04/el-4-de-mayo-de-capiibary-avanzo-con-autoridad-a-la-fase-2-de-la-copa-paraguay/?outputType=amp'


def montar(candidata,local,saida):
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    editor=candidata/'FL26 Mod Studio/FL26ModStudio.exe'
    fontes=extrair(local,CLUBES,ARTIGOS)
    check(len(fontes)>=14,'Reveja os aliases das súmulas da UFI')
    cadastros=[{'id':tid,'nome':nome,'cidade':cidade} for tid,nome,cidade,_ in CLUBES]
    ids=[c['id'] for c in cadastros]
    for tid in ids:
        fontes.setdefault(tid,{'atletas':[]})
    rel=montar_cadastros(mundo,editor,saida,cadastros,fontes,pais=150,modelo=78727,
                        bases_atletas={i:(225000+32*(i-78730),)*2 for i in ids},
                        indices_cadastro={i:1500+i-78730 for i in ids},federacao='UFI/APF',rotulo='clubes-ufi-copa-paraguai')
    check(rel['reais']+rel['procedurais']==391,'Inscrições da Copa Paraguay incompletas')
    return {k:rel[k] for k in ('cadastrados','reais','procedurais')}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('candidata','fontes','saida'):
        p.add_argument(k,type=Path)
    p.add_argument('--publicar',action='store_true')
    a=p.parse_args()
    c=a.candidata.resolve(strict=True)
    print(publicar_cadastros(c,a.saida) if a.publicar else json.dumps(montar(c,a.fontes,a.saida),ensure_ascii=False))
