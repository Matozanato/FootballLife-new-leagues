"""Atualiza a grade chilena de janeiro pelos 480 jogos do portal da ANFP."""
import argparse
import json
from pathlib import Path

from auditar import DIR, RECIPE, catalogo
from grades import DATAS, DESVIOS, GRADE, GRADES, gerar, validar_dll
from pacena import ordinal

EDICAO=json.loads((DIR/'chile_edicao_2026.json').read_text('utf8'))


def montar(original,campos):
    previas={}
    finais={}
    for k,fonte in EDICAO.items():
        rid=int(k)
        clubes=campos[k]['clubes']
        previas[rid]=gerar(rid,clubes,GRADES[k]['rodadas'])
        jogos=[[j[:3] for j in r] for r in fonte['rodadas']]
        base={16:ordinal('2026-07-19')} if rid==338 else None
        finais[rid]=gerar(rid,clubes,jogos,datas_base=base)
    # As alterações ficam somente nos blocos já identificados destes dois RIDs.
    linhas=original.decode('utf8').splitlines()
    encontrados=set()
    for i,linha in enumerate(linhas):
        if linha.startswith(GRADE):
            v=list(map(int,linha[len(GRADE):].split()))
            if v[0] not in finais:continue
            if v[0] in encontrados or v not in (previas[v[0]][0],finais[v[0]][0]):
                raise ValueError(f'Grade preexistente incompatível em {v[0]}')
            encontrados.add(v[0])
            linhas[i]=GRADE+' '.join(map(str,finais[v[0]][0]))
            continue
        if linha.startswith(DATAS):
            if DATAS in encontrados:raise ValueError('Datas duplicadas')
            encontrados.add(DATAS)
            v=list(map(int,linha[len(DATAS):].split()));pos=0;vistos=set();out=[]
            while pos<len(v):
                n=v[pos+1]+2;bloco=v[pos:pos+n];rid=bloco[0]
                if len(bloco)!=n:raise ValueError('Calendário truncado')
                if rid in finais:
                    if rid in vistos or bloco not in (previas[rid][1],finais[rid][1]):
                        raise ValueError(f'Datas preexistentes incompatíveis em {rid}')
                    vistos.add(rid);bloco=finais[rid][1]
                out.extend(bloco);pos+=n
            if vistos!=finais.keys():raise ValueError('Calendário prévio incompleto')
            linhas[i]=DATAS+' '.join(map(str,out))
        if linha.startswith(DESVIOS):
            if DESVIOS in encontrados:raise ValueError('Remarcações duplicadas')
            encontrados.add(DESVIOS)
            v=list(map(int,linha[len(DESVIOS):].split()))
            if v[:1]!=[2026] or (len(v)-1)%5:raise ValueError('Remarcações truncadas')
            blocos=[v[x:x+5] for x in range(1,len(v),5)]
            for rid in finais:
                previa=[x for b in blocos if b[0]==rid for x in b]
                if previa not in (previas[rid][2],finais[rid][2]):raise ValueError(f'Remarcações preexistentes incompatíveis em {rid}')
            out=[2026,*[x for b in blocos if b[0] not in finais for x in b],*[x for g in finais.values() for x in g[2]]]
            linhas[i]=DESVIOS+' '.join(map(str,out))
    if encontrados!={67,338,DATAS,DESVIOS}:raise ValueError('Faltam grades ou datas chilenas')
    sep='\r\n' if b'\r\n' in original else '\n'
    return (sep.join(linhas)+sep).encode('utf8')


def integrar(candidata):
    sider=Path(candidata)/'SiderAddons'
    mundo=sider/'livecpk/_FL26Brasil'
    arquivos=(mundo/RECIPE,sider/'modules'/RECIPE)
    orig=arquivos[0].read_bytes()
    if arquivos[1].read_bytes()!=orig:raise ValueError('Receitas divergentes')
    novo=montar(orig,catalogo(mundo)['chile'])
    provas=validar_dll(sider/'modules/fl26brasil.dll',novo)
    if novo!=orig:
        try:
            for arq in arquivos:arq.write_bytes(novo)
        except OSError:
            for arq in arquivos:arq.write_bytes(orig)
            raise
    return {'jogos':480,'placares_conhecidos':sum(j[3] is not None for f in EDICAO.values() for r in f['rodadas'] for j in r),
            'remarcacoes_individuais':283,'controles':provas}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('candidata',type=Path)
    print(json.dumps(integrar(p.parse_args().candidata),ensure_ascii=False,indent=2))
