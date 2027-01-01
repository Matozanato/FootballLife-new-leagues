"""Monta os BINs e a rota provincial de Pacasmayo para La Libertad."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from abertura import check, validate
from copa_peru_departamentos import publicar
from copa_peru_tabelas import montar
from test_campos_seriados import testar_carga

DIR=Path(__file__).resolve().parent
RECEITA=DIR/'copa_peru_pacasmayo_receita.json'
REFERENCIA=DIR/'copa_peru_pacasmayo_2026.json'


def receita(raw,lotes):
    del lotes
    p=json.loads(RECEITA.read_bytes())
    linhas=raw.decode('utf8').splitlines()
    check(not any(l.startswith('league 63084 ') for l in linhas),'Pacasmayo já consta da receita')
    cal,=[i for i,l in enumerate(linhas) if l.startswith('xline fl26_swiss_br_dates ')]
    dias,=[i for i,l in enumerate(linhas) if l.startswith('xline fl26_swiss_br_fixture_days 2026 ')]
    linhas[cal]+=' '+' '.join(map(str,p['calendario_a_acrescentar']))
    for ajuste in p['mandos_com_data_propria_a_acrescentar']:
        linhas[dias]+=' '+' '.join(map(str,ajuste))
    linhas.extend(p['linhas_receita'])
    for l in p['linhas_receita']:
        if l.startswith(('fieldblock ','xline fl26_swiss_brregional ','xline fl26_swiss_peru_etapa ')):
            linhas.append(l.replace(' 2026 ',' 2027 ',1))
    sep='\r\n' if b'\r\n' in raw else '\n'
    return ((sep.join(linhas)+sep).encode(),)


def bancada(candidata,palco,fonte):
    p=json.loads(RECEITA.read_bytes())
    montar(candidata,palco,({'nome':'Pacasmayo','codigo':'PERU_PROV_PACASMAYO',
           'cid':891,'rid':63084,'campo':p['campo_fl26join'],'provincial':(63021,4,3),
           'grupos':(p['campo_fl26join'],),'novos':[(t['id'],t['nome'],t['cidade'])
                                                    for t in p['novos']]},),
           'clubes-copa-peru-pacasmayo',2330,receita)
    return conferir(candidata,palco,fonte)


def conferir(candidata,palco,fonte):
    p=json.loads(RECEITA.read_bytes())
    conf=candidata/'Conferencia/ordem2'
    relatorios=palco/'Conferencia'
    m=candidata/'SiderAddons/livecpk/_FL26Brasil'
    mod=candidata/'SiderAddons/modules'
    raw=(palco/'fl26world.txt').read_bytes()
    hashes={'sha256_receita':sha256(raw).hexdigest(),
            'sha256_dll':sha256((fonte/'fl26brasil.dll').read_bytes()).hexdigest()}
    registros=validate(m,palco)['registros']
    blocos=testar_carga(mod,palco,mod/'brasil_config.lua',fonte/'fl26brasil.dll')
    check(blocos==sum(l.startswith(b'fieldblock ') for l in raw.splitlines()),'Campos relidos incompletos')
    for nome in ('copa-peru-departamentos.json','copa-peru-tabelas.json','referencia-selecoes-2026.json',
                 'encadeamento-selecoes-2026.json','ofi-abertura-2027.json','copa-peru-abertura-2027.json'):
        rel=json.loads((conf/nome).read_bytes())
        if nome=='copa-peru-abertura-2027.json':
            for chave in ('rotas','blocos','regras_nativas'): rel[chave]+=1
            rel['blocos_na_carga']=blocos
        if nome=='encadeamento-selecoes-2026.json':
            rel['blocos']=blocos
            rel['banco']=registros
        rel.update({k:v for k,v in hashes.items() if k in rel})
        (relatorios/nome).write_text(json.dumps(rel,ensure_ascii=False,indent=1)+'\n','utf8')
    (relatorios/'pacasmayo-provincial-2026.json').write_bytes(REFERENCIA.read_bytes())
    resultado={'edicoes':[2026,2027],'regulamento':'2026, referência para a abertura de 2027',
               'campo':p['campo_fl26join'],'jogos_iniciais':20,'quartas':4,'finais_paralelas':2,
               'destino':{'rid':63021,'posicoes':[4,3]},'banco':registros,'blocos_na_carga':blocos,
               'ato_2026':p['vetor_ato_2026'],'criterio_projetado':'A igualdade nos pontos das finais '
               'usa saldo, gols e vitórias. Persistindo a igualdade, aguarda sorteio.',**hashes}
    (relatorios/'pacasmayo-provincial-integracao.json').write_text(
        json.dumps(resultado,ensure_ascii=False,indent=1)+'\n','utf8')
    return resultado


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ('candidata','palco','fonte'):parser.add_argument(arg,type=Path)
    modo=parser.add_mutually_exclusive_group()
    modo.add_argument('--publicar',type=Path,metavar='FONTE_ANTERIOR')
    modo.add_argument('--conferir',action='store_true')
    args=parser.parse_args()
    c=args.candidata.resolve(strict=True)
    if args.publicar:
        print(publicar(c,args.palco.resolve(strict=True),args.fonte.resolve(strict=True),
                       args.publicar.resolve(strict=True)))
    elif args.conferir:
        print(conferir(c,args.palco.resolve(strict=True),args.fonte.resolve(strict=True)))
    else:
        print(bancada(c,args.palco.resolve(),args.fonte.resolve(strict=True)))
