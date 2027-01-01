"""Confere a abertura uruguaia no banco portátil e as duas edições de média."""
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys

from integrar_d import DIR,EditorModules,index

def conferir(candidata):
    db=candidata/'SiderAddons/livecpk/_FL26Brasil/common/etc/pesdb'
    loader=EditorModules(candidata/'FL26 Mod Studio/FL26ModStudio.exe')
    sys.meta_path.insert(0,loader)
    try:
        import mkleague
        regs=index(db/'CompetitionRegulation.bin','CompetitionRegulation')
        niveis={rid:mkleague.get_tier(regs[rid]) for rid in (227,345,17408,21504,5120)}
        assert list(niveis.values())==[1,2,3,3,4]
    finally:
        sys.meta_path.remove(loader)
    hashes={}
    for f in ('fl26rank.lua','fl26deeprank.lua'):
        atual=(candidata/'SiderAddons/modules'/f).read_bytes()
        assert atual==(candidata/'FL26 Mod Studio/pack/modules'/f).read_bytes()
        hashes[f]=hashlib.sha256(atual).hexdigest()
    for ini in ('sider.ini.migrado','ordem-modulos.ini'):
        mods=[l.partition('=')[2].strip().strip('"') for l in (candidata/ini).read_text('utf8').splitlines()
              if l.strip().startswith('lua.module')]
        assert mods.count('fl26rank.lua')==mods.count('fl26deeprank.lua')==1
        assert mods.index('fl26rank.lua')<mods.index('fl26deeprank.lua')
    data=json.loads((DIR/'medias_b.json').read_text('utf8'))['edicoes']
    a={r[0]:(r[-2],r[-1]) for r in data['2025']}
    b={r[0]:(r[-2],r[-1]) for r in data['2026']}
    assert len(a)==len(b)==14 and [r[-1] for r in data['2026']]==[32]*14
    tabela=sorted(b,key=lambda id:Fraction(b[id][0]+a.get(id,(0,0))[0],b[id][1]+a.get(id,(0,0))[1]))
    assert tabela[:2]==[73601,73592] and 73600 not in tabela[:2]
    return {'niveis_no_editor':niveis,'modulos_habilitados_nas_duas_configuracoes':hashes,
            'descenso_2026':[(i,b[i][0]+a[i][0],b[i][1]+a[i][1]) for i in tabela[:2]],
            'inscricoes_2025':len(a),'inscricoes_2026':len(b),
            'divergencias_auf_2026':[r[0] for r in data['2026'] if r[2:4]!=r[4:6]]}
if __name__=='__main__':print(json.dumps(conferir(Path(sys.argv[1])),ensure_ascii=False))
