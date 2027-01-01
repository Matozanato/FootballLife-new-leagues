"""Acrescenta oito registros eliminatórios do Regional ao CID 825 já instalado."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory

from capacidade import CID, PROJECT, check, cid, index, salvar_tabela, table_dir
from editor_modules import EditorModules
from expandir import REGIONAL_A, validate
from interface import REGIOES
from brasil.adesao_paulista import gravar

sys.path.insert(0,str(PROJECT/'expansao/piramides'))
from grades import validar_dll


def publicar(candidata,origem,fonte):
    check(candidata.is_relative_to(PROJECT/'.work') or
          (candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2')),
          'Selecione a candidata de desenvolvimento')
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    mod=candidata/'SiderAddons/modules'
    editor=candidata/'FL26 Mod Studio/pack/modules'
    receita=mundo/'fl26world.txt'
    raw=receita.read_bytes()
    check(raw==(mod/receita.name).read_bytes(),'Receitas divergentes')
    alvo=table_dir(mundo)/'CompetitionRegulation.bin'
    regs=index(alvo,'CompetitionRegulation')
    existentes={r+1024 for r in REGIONAL_A}&regs.keys()
    check(CID in {cid(regs[r],8,2320) for r in REGIONAL_A} and len(existentes) in (0,8),
          'As oito chaves precisam estar livres ou pertencer ao Regional')
    linhas=raw.decode('utf8').splitlines()
    loader=EditorModules(candidata/'FL26 Mod Studio/FL26ModStudio.exe')
    sys.meta_path.insert(0,loader)
    try:
        import leaguebuilder as lb
        import mkleague as mk
        lb.W.set_cid_wide(True)
        for i,(rid,regiao) in enumerate(zip(REGIONAL_A,REGIOES,strict=True)):
            novo=rid+1024
            rec=bytearray(regs[13])
            check(rec[mk.R_TYPE]==3 and cid(regs[rid],8,2320)==CID,'Modelo de eliminatória incompatível')
            nome='TRFA - '+regiao+(' e Etapa Final' if i==0 else '')
            struct.pack_into('<H',rec,mk.R_ID,novo)
            rec[mk.R_TEAMS]=(rec[mk.R_TEAMS]&192)|16
            mk.put_names(rec,0,nome)
            mk.set_reg_cid(rec,CID)
            fase=f'lphase 33792 {novo} 2'
            rotulo=f'lpname {novo} {nome}'
            if novo in existentes:
                check(regs[novo]==rec and linhas.count(fase)==linhas.count(rotulo)==1,
                      'Regulamento já publicado diverge')
            else:
                regs[novo]=bytes(rec)
                linhas.extend((fase,rotulo))
    finally:
        sys.meta_path.remove(loader)
    nl='\r\n' if b'\r\n' in raw else '\n'
    texto=(nl.join(linhas)+nl).encode()
    dll=fonte/'fl26brasil.dll'
    validar_dll(dll,texto)
    destinos=[p/dll.name for p in (mod,editor)]
    check(all(p.read_bytes()==(origem/dll.name).read_bytes() for p in destinos),'Composição de origem divergente')
    with TemporaryDirectory(dir=fonte.parent) as t:
        stage=Path(t)
        arq=table_dir(stage)/alvo.name
        arq.parent.mkdir(parents=True)
        arq.write_bytes(alvo.read_bytes()[:8])
        salvar_tabela(arq,[regs[k] for k in sorted(regs)])
        (stage/receita.name).write_bytes(texto)
        validate(mundo,stage)
        dados={alvo:arq.read_bytes(),**dict.fromkeys((receita,mod/receita.name),texto),
               **dict.fromkeys(destinos,dll.read_bytes())}
        rel={'cid':CID,'regulamentos':[r+1024 for r in REGIONAL_A],
             'receita_sha256':sha256(texto).hexdigest(),'modulo_sha256':sha256(dll.read_bytes()).hexdigest(),
             'edicao':2026,'motor_recebe_mando_nominal_na_final':True,
             'pareamento_final':'Projeção geográfica até o Conselho Federal publicar os confrontos.',
             'saidas':'Quatro vencedores ao Federal A e 12 classificados ao Interior. Escrita do campo seguinte pendente.'}
        conf=candidata/'Conferencia/ordem2/regional-chaves.json'
        dados[conf]=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
        return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('candidata','origem','composta'):
        p.add_argument(n,type=Path)
    a=p.parse_args()
    print(publicar(*(v.resolve(strict=True) for v in (a.candidata,a.origem,a.composta))))
