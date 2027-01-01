"""Integra os campos e as fases da Copa Paraguay na candidata portátil."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from abertura import PROJECT,check,table_dir
from apf_copa_banco import bancada
from apf_copa_chave import jogos
from equador import conferir
from expandir import validate

sys.path.insert(0,str(PROJECT/'expansao/brasil'))
from adesao_paulista import gravar


def receita(raw,cortes):
    texto=raw.decode('utf8').splitlines()
    i,=[i for i,l in enumerate(texto) if l.startswith('league 225 ')]
    anterior=' cupall=1 cuptop=225 cuplow=342 cupn=44 cupthird=343 '
    check(anterior in texto[i], 'Inscrição anterior da Copa diverge')
    texto[i]=texto[i].replace(anterior,' ')
    i,=[i for i,l in enumerate(texto) if l.startswith('jline fl26_join_chain_fields ')]
    palavras=texto[i].split()
    check(palavras.count('541')==1,'Inscrição paralela da Copa diverge')
    palavras.remove('541')
    texto[i]=' '.join(palavras)
    i,=[i for i,l in enumerate(texto) if l.startswith('dates 541 ')]
    del texto[i]
    i,=[i for i,l in enumerate(texto) if l.startswith('xline fl26_swiss_br_dates ')]
    for rid,_,dias,_,_ in jogos()[1]:
        texto[i]+=' '+' '.join(map(str,(rid,3,*dias)))
    texto.extend('fieldblock '+' '.join(map(str,v)) for v in cortes)
    texto.extend(('lphase 541 1565 2','lpname 1565 Primera fase y fase 2 · Llaves 1 a 10',
                  'lphase 541 2589 2','lpname 2589 Primera fase y fase 2 · Llaves 11 a 20',
                  'lphase 541 4637 5','lpname 4637 Triangular metropolitano',
                  'lphase 541 5661 5','lpname 5661 Triangular de la Región Occidental'))
    nl='\r\n' if b'\r\n' in raw else '\n'
    return (nl.join(texto)+nl).encode()


def publicar(candidata,fonte,anterior,join):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),
          'Use a candidata portátil de desenvolvimento')
    mod=candidata/'SiderAddons/modules'
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    editor=candidata/'FL26 Mod Studio/pack/modules'
    paths=(mod/'fl26world.txt',mundo/'fl26world.txt')
    raw=paths[0].read_bytes()
    check(raw==paths[1].read_bytes(),'Receitas da candidata divergem')
    dll='fl26brasil.dll'
    antes=(anterior/dll).read_bytes()
    check(all((p/dll).read_bytes()==antes for p in (mod,editor)),'DLL anterior à Copa diverge')
    dados=dict.fromkeys((mod/dll,editor/dll),(fonte/dll).read_bytes())
    with TemporaryDirectory(dir=fonte.parent) as tmp:
        palco=Path(tmp)/'banco'
        banca=bancada(candidata,palco,join)
        nova=receita(raw,banca['blocos'])
        conferir(fonte/dll,nova)
        for p in table_dir(mundo).glob('*.bin'):
            n=table_dir(palco)/p.name
            if n.is_file():
                dados[p]=n.read_bytes()
            else:
                shutil.copy2(p,n)
        (palco/'fl26world.txt').write_bytes(nova)
        validate(palco)
        teste=Path(__file__).with_name('test_apf_copa.py')
        replay=subprocess.run([sys.executable,'-X','utf8','-B',teste,fonte],check=True,capture_output=True,text=True,
                              encoding='utf8',errors='replace').stdout.strip()
        rel=json.loads((palco/'inscricao-copa-paraguai.json').read_bytes())
    dados.update(dict.fromkeys(paths,nova))
    rel['sha256']={'receita':sha256(nova).hexdigest(),'dll':sha256(dados[mod/dll]).hexdigest()}
    rel['replay']=replay.splitlines()
    rel['projecao']='Preserva o desenho e as datas de 2026. Em 2027 a Honor e a Intermedia leem os campos da carreira. Um representante inicial que sobe é substituído por um clube disponível da Metropolitana.'
    rel['pendencias']=['Sorteio oficial e representantes da UFI da nova edição','W.O. administrativo e empate integral no triangular','Tela e estádios neutros em jogo']
    rac=candidata/'Conferencia/ordem2/copa-paraguai.json'
    dados[rac]=(json.dumps(rel,indent=2,ensure_ascii=False)+'\n').encode()
    return gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados})


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('candidata','fonte','anterior','join'):
        p.add_argument(k,type=Path)
    a=p.parse_args()
    print([x.name for x in publicar(*(x.resolve(strict=True) for x in vars(a).values()))])
