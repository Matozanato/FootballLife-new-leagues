"""Acrescenta os clubes do Interior com escudos e elencos, em cópia portátil."""
import argparse
import json
from pathlib import Path
import shutil
import sys
import tempfile

from integrar_d import DIR,PROJECT,check
from ofi import OFI,classificar
sys.path.insert(0,str(DIR.parent))
from cadastros_piramides import montar_cadastros


def montar_bancada(candidata,dest):
    candidata=Path(candidata).resolve(strict=True)
    dest=Path(dest)
    clubes=OFI['clubes']
    fontes=json.loads((DIR/'ofi_planteles.json').read_text('utf8'))
    bases={c['id']:(210000+45*(c['id']-78800),)*2 for c in clubes}
    indices={tid:1250+tid-78800 for tid in bases}
    rel=montar_cadastros(candidata/'SiderAddons/livecpk/_FL26Brasil',
                         candidata/'FL26 Mod Studio/FL26ModStudio.exe',dest,clubes,fontes,
                         pais=152,modelo=73591,bases_atletas=bases,indices_cadastro=indices,
                         federacao='OFI',jogos=[*OFI['jogos']['A'],*OFI['jogos']['B']],
                         escudos=DIR/'escudos_ofi',rotulo='planteles-ofi')
    check(rel['cadastrados']==85 and rel['escudos']==255,'Catálogo OFI incompleto')
    rel.update(regulamentos=OFI['regulamentos'],replay=classificar())
    conf=dest/'Conferencia';(conf/'cadastros-planteles-ofi.json').unlink()
    (conf/'cadastros-ofi.json').write_text(json.dumps(rel,ensure_ascii=False,indent=1)+'\n','utf8')
    return rel


def aplicar(candidata):
    candidata=Path(candidata).resolve(strict=True)
    check(candidata.is_relative_to(PROJECT/'.work') or (candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2')),
          'Apenas bancada ou candidata de desenvolvimento')
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'; runtime=candidata/'SiderAddons/modules/fl26world.txt'
    check(runtime.read_bytes()==(mundo/'fl26world.txt').read_bytes(),'As receitas divergem')
    with tempfile.TemporaryDirectory(dir=PROJECT/'.work') as t:
        palco=Path(t)/'banco'
        rel=montar_bancada(candidata,palco)
        for f in palco.rglob('*'):
            if not f.is_file():continue
            nome=f.relative_to(palco)
            dest=candidata/'Conferencia/ordem2'/nome.name if nome.parts[0]=='Conferencia' else mundo/nome
            if not dest.exists() or dest.read_bytes()!=f.read_bytes():
                dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,dest)
        runtime.write_bytes((palco/'fl26world.txt').read_bytes())
    return rel


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidata',type=Path)
    parser.add_argument('--bancada',type=Path)
    args=parser.parse_args()
    rel=montar_bancada(args.candidata,args.bancada) if args.bancada else aplicar(args.candidata)
    print({k:rel[k] for k in ('cadastrados','reais','procedurais','escudos')})
