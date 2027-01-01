"""Reproduz as fases da Primera B usando o código composto e o campo da candidata."""
import argparse
import ctypes
from pathlib import Path
import shutil
import subprocess
import tempfile
from integrar_piramides import PROJECT, campo, index, table_dir
from reducido import NOME, formato, jornadas

HERE=Path(__file__).resolve().parent


def verificar(candidata, fonte, zig):
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    mod=candidata/'SiderAddons/modules'
    db=table_dir(mundo)
    regs=index(db/'CompetitionRegulation.bin','CompetitionRegulation')
    reg=regs[1359]
    assert reg[1170:1202]==regs[720][1170:1202] and reg[2320]==0
    assert reg[:2]==regs[720][:2] and reg[4:8]==regs[720][4:8]
    for base in [0x14,0x4b2]:
        for i in range(10):
            start=base+115*i
            assert reg[start:start+115].split(bytes(1),1)[0]==NOME.encode()
    entries=list(index(db/'CompetitionEntry.bin','CompetitionEntry').values())
    _,lower=campo(entries,220)
    _,upper=campo(entries,219)
    assert len(upper)==18 and len(lower)==22 and set(upper).isdisjoint(lower)
    assert (mod/'fl26world.txt').read_bytes()==(mundo/'fl26world.txt').read_bytes()
    lines=(mod/'fl26world.txt').read_text('utf8').splitlines()
    spec=list(map(int,next(l for l in lines if l.startswith('xline fl26_swiss_brregional 335 ')).split()[2:]))
    assert spec==formato(lower) and len(set(jornadas()))==42
    assert 'poff 1359 up=334 low=335 hold=335:2 entry=335:2,335:9,335:3,335:8,335:4,335:7,335:5,335:6' in lines
    assert (mod/'fl26brasil.dll').read_bytes()==(fonte/'fl26brasil.dll').read_bytes()
    dll=ctypes.CDLL(str(mod/'fl26brasil.dll'))
    regist=0
    for l in lines:
        if l.startswith('xline fl26_swiss_brregional '):
            args=list(map(int,l.split()[2:]))
            assert dll.fl26_swiss_brregional((ctypes.c_uint32*len(args))(*args),len(args))==max(1,args[7]),args[:8]
            regist+=1
    print(f'{regist} regionais da receita aceitos, 20 idiomas e 32 bytes centrais conferidos.',flush=True)
    with tempfile.TemporaryDirectory(dir=PROJECT/'.work/ordem2-andes') as tmp:
        pasta=Path(tmp)
        cópia=pasta/'brasil'
        shutil.copytree(fonte,cópia,ignore=shutil.ignore_patterns('*.dll','*.lib','*.exe','*.o'))
        leitores={'fl26swiss.c':[
            ('get_rec(uint16_t id)','bancada_reg(id)'),
            ('ko_round(uint16_t reg, uint32_t kind)','bancada_rodada(reg,kind)'),
            ('ko_match(uint16_t id)','bancada_partida(id)'),
            ('team_array(uint32_t* n)','(*n=0,(unsigned char*)0)')],
            'brasil_engine.h':[('br_matches(uint32_t* cap)','bancada_partidas(cap)')]}
        for arq,itens in leitores.items():
            path=cópia/arq
            texto=path.read_text('utf8')
            for nome,retorno in itens:
                assinatura='static unsigned char* '+nome+'\n{'
                assert texto.count(assinatura)==1
                texto=texto.replace(assinatura,assinatura+'\n  return '+retorno+';')
            path.write_text(texto,'utf8')
        publicado=(PROJECT/'.work/exp-168/tools/native/fl26chain.c').read_text('utf8')
        a=publicado.index('static uint32_t poff_decide(')
        b=publicado.index('\n/*',a)
        assert '#define POFF_ENTRY 32' in publicado
        (cópia/'vencedor_chain.h').write_text('#define POFF_ENTRY 32\n'+publicado[a:b],'utf8')
        exe=pasta/'replay.exe'
        subprocess.run([zig,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                        '-I',cópia,HERE/'test_reducido.c','-o',exe,'-lkernel32'],check=True)
        campos=[lower]
        for l in lines:
            if l.startswith('xline fl26_swiss_brgrid 335 '):
                v=list(map(int,l.split()[2:]))
                if v[:4]==[335,24|768,46,552]:
                    campos.append(list(dict.fromkeys(t for i,t in enumerate(v[4:]) if i%3)))
        _,zona_a=campo(entries,218)
        for clubes in campos:
            acima=[t for t in dict.fromkeys((*upper,*zona_a)) if t not in clubes][:18]
            assert len(acima)==18 and len(clubes) in (22,24)
            entrada=[len(spec),*spec,*acima,len(clubes),*clubes]
            subprocess.run([exe],input=' '.join(map(str,entrada)),text=True,check=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('candidata',type=Path)
    p.add_argument('fonte',type=Path)
    p.add_argument('--zig',type=Path,default=PROJECT/'.work/zig-0.15.2/ziglang/zig.exe')
    a=p.parse_args()
    verificar(a.candidata.resolve(),a.fonte.resolve(),a.zig.resolve())
