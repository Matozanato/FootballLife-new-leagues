"""Publica a Liga3 e seus elencos a partir das bancadas verificadas."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from abertura import PROJECT, check, table_dir, validate
from caliente_publicar import conferir, gravar
from test_liga3 import testar


def publicar(candidata, bancos, cadastros, fontes, brasil_anterior, join_anterior=None):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),
          'Use a candidata portátil de desenvolvimento')
    mod=candidata/'SiderAddons/modules'
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    editor=candidata/'FL26 Mod Studio/pack/modules'
    caminhos=(mod/'fl26world.txt',mundo/'fl26world.txt')
    check(caminhos[0].read_bytes()==caminhos[1].read_bytes(),'Receitas da candidata divergem')
    receita=(bancos/'fl26world.txt').read_bytes()
    copa=join_anterior is None
    rel=json.loads((bancos/('copa-peru.json' if copa else 'liga3.json')).read_bytes())
    validate(mundo,bancos)
    dados=dict.fromkeys(caminhos,receita)
    modulos=[('brasil',brasil_anterior,fontes if copa else fontes/'brasil')]
    if not copa:modulos.append(('join',join_anterior,fontes/'join'))
    for nome,anterior,novo in modulos:
        dll='fl26'+nome+'.dll'
        instalados=(mod/dll,editor/dll)
        verificado=(anterior/dll).read_bytes()
        check(all(p.read_bytes()==verificado for p in instalados),'DLL anterior divergente '+dll)
        dados.update(dict.fromkeys(instalados,(novo/dll).read_bytes()))
    brasil=modulos[0][2]
    conferir(brasil/'fl26brasil.dll',receita)
    with TemporaryDirectory(dir=fontes.parent) as temp:
        if copa:
            from test_copa_peru import testar as testar_copa
            testar_copa(brasil,Path(temp))
        else:
            testar(brasil,Path(temp))
    for p in table_dir(bancos).glob('*.bin'):
        alvo=table_dir(mundo)/p.name
        novo=p.read_bytes()
        if novo!=alvo.read_bytes():dados[alvo]=novo
    conf=candidata/'Conferencia/ordem2'
    prefixo=Path('common/character0/model/character/uniform/team')
    for p in (cadastros/prefixo).rglob('*'):
        if p.is_file():dados[mundo/p.relative_to(cadastros)]=p.read_bytes()
    for p in (cadastros/'Conferencia').glob('*'):
        dados[conf/p.name]=p.read_bytes()
    rel['sha256']={'receita':sha256(receita).hexdigest(),
                   'brasil':sha256(dados[mod/'fl26brasil.dll']).hexdigest()}
    if not copa:rel['sha256']['join']=sha256(dados[mod/'fl26join.dll']).hexdigest()
    rel['limites']=(['Fases distrital, provincial e departamental pendentes de integração',
                     'Inscrição de referência. Os classificados departamentais de 2027 ainda não foram definidos',
                     'Resolução 034 reproduzida no teste histórico e sede neutra pendente em jogo',
                     'Acessos exportados para Liga2 e Liga3 aguardam vínculo na virada'] if copa else
                    ['Inscritos e calendário de referência de 2026','Placares administrativos como evidência de teste',
                     'Sede e janelas de semifinais e final projetadas','Trocas com Liga2 e Copa Perú pendentes',
                     'Fair play e licenciamento conforme boletim futuro'])
    dados[conf/('copa-peru.json' if copa else 'liga3-peru.json')]=(json.dumps(rel,indent=2,ensure_ascii=False)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for n in ('candidata','bancos','cadastros','fontes','brasil_anterior'):
        parser.add_argument(n,type=Path)
    parser.add_argument('join_anterior',type=Path,nargs='?')
    print(publicar(*(p.resolve(strict=True) if p else None for p in vars(parser.parse_args()).values())))
