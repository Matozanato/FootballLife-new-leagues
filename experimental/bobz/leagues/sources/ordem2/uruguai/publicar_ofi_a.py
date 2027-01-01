"""Inscreve a Copa Nacional de Clubes A na candidata e no leitor portátil."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from integrar_d import EditorModules, KEYS, PROJECT, REC, adicionar_liga_pareada
from integrar_d import check, cid, index, table_dir, u32, validate
from modulo_ofi import aplicar_fontes
from test_ofi_a import testar
from torneios_ofi import A, CHAVE_A, CIDA, config_a, receita_a
from brasil.adesao_paulista import gravar

sys.path.insert(0,str(PROJECT/'expansao/piramides'))
from grades import validar_dll


def aplicar(candidata,base,fonte):
    check(candidata.is_relative_to(PROJECT/'.work') or
          (candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2')),
          'Selecione a candidata de desenvolvimento')
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    db=table_dir(mundo)
    par=(mundo/'fl26world.txt',candidata/'SiderAddons/modules/fl26world.txt')
    raw=par[0].read_bytes()
    check(par[1].read_bytes()==raw,'Receitas divergentes')
    destinos=[mod/'fl26brasil.dll' for mod in
              (candidata/'SiderAddons/modules',candidata/'FL26 Mod Studio/pack/modules')]
    check(all(d.read_bytes()==(base/'fl26brasil.dll').read_bytes() for d in destinos),
          'Módulo instalado diverge da fonte precedente')
    grupos,_,_,_=config_a()
    campo=[t for g in grupos.values() for t in g]
    check(len(set(campo))==32 and set(campo)<=index(db/'Team.bin','Team').keys(),'Campo da OFI A inválido')
    receita=receita_a(raw)
    shutil.copytree(base,fonte)
    aplicar_fontes(fonte)
    with tempfile.TemporaryDirectory(dir=fonte.parent) as tmp:
        ensaio=Path(tmp)
        testar(fonte,ensaio)
        zig=PROJECT/'.work/zig-0.15.2/ziglang/zig.exe'
        dll=fonte/'fl26brasil.dll'
        subprocess.run([zig,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o',dll.name,
                        'fl26swiss.c','-lkernel32'],cwd=fonte,check=True)
        provas=validar_dll(dll,receita)
        stage=ensaio/'mundo'
        stage.mkdir()
        loader=EditorModules(candidata/'FL26 Mod Studio/FL26ModStudio.exe')
        sys.meta_path.insert(0,loader)
        nomes=('Competition','CompetitionRegulation','CompetitionEntry')
        try:
            import leaguebuilder as lb
            import mkleague as mk
            lb.W.set_cid_wide(True)
            regs=index(db/'CompetitionRegulation.bin','CompetitionRegulation')
            tabelas=[mk.load(db,n+'.bin') for n in nomes]
            construida=adicionar_liga_pareada(mk,tabelas,set(regs),CIDA,97,'Copa Nacional de Clubes A',
                        'URUGUAI_OFI_A',campo,'FL_345_LEAGUE',5,regs[13],16)
            check(construida==(A,CHAVE_A),'Alocação da OFI A divergente')
            for nome,tab in zip(nomes[:2],tabelas[:2]):
                n=REC[nome]
                tab[:]=b''.join(sorted((tab[i:i+n] for i in range(0,len(tab),n)),key=KEYS[nome]))
            mk.write_tables(stage,*tabelas)
        finally:
            sys.meta_path.remove(loader)
        (stage/'fl26world.txt').write_bytes(receita)
        validate(mundo,stage)
        novo_db=table_dir(stage)
        inscritos=[u32(r,0) for r in index(novo_db/'CompetitionEntry.bin','CompetitionEntry').values()
                   if cid(r,8,11)==CIDA]
        check(inscritos==campo,'Inscritos do editor divergentes')
        arquivos={db/(n+'.bin'):(novo_db/(n+'.bin')).read_bytes() for n in nomes}
        arquivos.update(dict.fromkeys(par,receita))
        arquivos.update(dict.fromkeys(destinos,dll.read_bytes()))
        relatorio={'cid':CIDA,'regular':A,'mata_mata':CHAVE_A,'grupos_de_abertura':grupos,
                   'hipotese':'Projeção de 2027 com as vagas departamentais disponíveis e os cruzamentos de 2026.',
                   'replay':{'jogos_2026':130,'campeoes_distintos':2},'controles_dll':provas,
                   'sha256':sha256(dll.read_bytes()).hexdigest()}
        arquivos[candidata/'Conferencia/ordem2/ofi-a.json']=(json.dumps(relatorio,ensure_ascii=False,indent=2)+'\n').encode()
        return len(gravar(arquivos,{p:p.read_bytes() if p.exists() else None for p in arquivos}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('candidata','fonte_anterior','fonte_composta'):
        p.add_argument(n,type=Path)
    a=p.parse_args()
    print(aplicar(a.candidata.resolve(strict=True),a.fonte_anterior.resolve(strict=True),a.fonte_composta.resolve()))
