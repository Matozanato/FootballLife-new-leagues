"""Inscreve cinco fases finais da LigaPro na cópia de desenvolvimento."""
import argparse
import ctypes
import json
from pathlib import Path
import struct
import tempfile

from auditar import DIR, RECIPE, catalogo, index, table_dir
from grades import DATAS, DESVIOS, GRADE, gerar, validar_dll
from pacena import empacotar, ordinal, sha

EDICAO=json.loads((DIR/'equador_finais_2026.json').read_text('utf8'))
FASES={7168:(224,1,6,'Hexagonal por el título'),9216:(224,7,4,'Cuadrangular por la Sudamericana'),
       11264:(224,11,6,'Hexagonal por la permanencia'),13312:(341,1,6,'Hexagonal de ascenso'),
       15360:(341,7,6,'Hexagonal de descenso')}


def diretivas(campos):
    linhas=[];datas=[];ajustes=[]
    for rid in (224,341):
        campo=list(map(int,campos[str(rid)]['clubes']))
        n=len(campo)
        if n!={224:16,341:12}[rid]:raise ValueError(f'Número de clubes inesperado no RID {rid}')
        linhas.append(('xline fl26_swiss_brregional ',[rid,rid,2026,6,0,n*(n-1),1,0,n,*campo]))
    for rid,(liga,primeiro,n,nome) in FASES.items():
        rodadas=[[partida[:3] for partida in rodada] for rodada in EDICAO['grupos'][str(rid)]]
        membros=sorted({j[1] for r in rodadas for j in r})
        # O jogo remarcado da primeira rodada do hexagonal do título ocorreu em novembro.
        grade,cal,ad=gerar(rid,membros,rodadas,n)
        inicio=min(ordinal(j[0]) for j in rodadas[0])
        linhas.extend([(GRADE,grade),('xline fl26_swiss_brstate_pool ',
                        [liga,rid,inicio,2*(n-1),2026,*range(primeiro,primeiro+n)])])
        datas.extend(cal);ajustes.extend(ad)
        linhas.append(('lphase ',[liga,rid,5]));linhas.append(('lpname ',[rid,nome]))
    return linhas,datas,ajustes


def montar(mundo):
    db=table_dir(mundo)
    arquivo=db/'CompetitionRegulation.bin'
    regs=index(arquivo,'CompetitionRegulation')
    campos=catalogo(mundo)['equador']
    linhas,cal,ajustes=diretivas(campos)
    original=(mundo/RECIPE).read_bytes()
    texto=original.decode('utf8').splitlines()
    if any(l.startswith(('xline fl26_swiss_brregional 224 224 ','xline fl26_swiss_brregional 341 341 ')) for l in texto):
        raise ValueError('As regulamentações da LigaPro já estão presentes')
    for rid,(liga,_,n,_) in FASES.items():
        if rid in regs or rid+1024 in regs:raise ValueError(f'Par da fase {rid} já ocupado')
        row=bytearray(regs[liga])
        if row[9]!=4:raise ValueError(f'RID {liga} não é liga')
        row[:8]=struct.pack('<4H',0,rid,0,0)
        row[11]=(row[11]&192)|n
        regs[rid]=row
    for pref,extra in ((DATAS,cal),(DESVIOS,ajustes)):
        pos=[i for i,l in enumerate(texto) if l.startswith(pref)]
        if len(pos)!=1:raise ValueError('Vetor de calendário ausente ou duplicado')
        texto[pos[0]]+=' '+' '.join(map(str,extra))
    texto.extend(pref+' '.join(map(str,vals)) for pref,vals in linhas)
    nl='\r\n' if b'\r\n' in original else '\n'
    return arquivo,empacotar(arquivo,[regs[i] for i in sorted(regs)]),(nl.join(texto)+nl).encode('utf8')


def conferir(dll,receita):
    controles=validar_dll(dll,receita)
    lib=ctypes.CDLL(str(dll.resolve()))
    from _ctypes import FreeLibrary
    try:
        for simbolo in ('fl26_swiss_brgrid','fl26_swiss_brregional','fl26_swiss_brstate_pool'):
            export=getattr(lib,simbolo)
            export.argtypes=(ctypes.POINTER(ctypes.c_uint32),ctypes.c_int)
            aceitos=0
            for l in receita.decode('utf8').splitlines():
                if not l.startswith('xline '+simbolo+' '):continue
                vals=list(map(int,l.split()[2:]))
                esperado=vals[3] if simbolo.endswith('brgrid') else max(vals[7],1) if simbolo.endswith('brregional') else 1
                if export((ctypes.c_uint32*len(vals))(*vals),len(vals))!=esperado:
                    raise ValueError('O módulo recusou '+l[:110])
                aceitos+=1
            controles[simbolo]=aceitos
    finally:FreeLibrary(lib._handle)
    return controles


def integrar(candidata,dll,sha_fonte,sha_novo,join,sha_join_fonte,sha_join_novo):
    candidata=Path(candidata)
    sider=candidata/'SiderAddons'
    mundo=sider/'livecpk/_FL26Brasil'
    receitas=(mundo/RECIPE,sider/'modules'/RECIPE)
    bins=(sider/'modules/fl26brasil.dll',candidata/'FL26 Mod Studio/pack/modules/fl26brasil.dll')
    joins=tuple(p.with_name('fl26join.dll') for p in bins)
    join_bytes=Path(join).read_bytes()
    if sha(join_bytes)!=sha_join_novo or any(sha(p.read_bytes())!=sha_join_fonte for p in joins):
        raise ValueError('O módulo de inscrição anterior ou novo divergiu do hash de composição')
    novo=Path(dll).read_bytes()
    if sha(novo)!=sha_novo or any(sha(p.read_bytes())!=sha_fonte for p in bins):
        raise ValueError('Os módulos não correspondem à composição verificada')
    if receitas[0].read_bytes()!=receitas[1].read_bytes():raise ValueError('As receitas prévias divergem')
    reg,dados,receita=montar(mundo)
    provas=conferir(Path(dll),receita)
    alvos={reg:dados};alvos.update(dict.fromkeys(receitas,receita))
    if sha_fonte!=sha_novo:alvos.update(dict.fromkeys(bins,novo))
    if sha_join_fonte!=sha_join_novo:alvos.update(dict.fromkeys(joins,join_bytes))
    previos={p:p.read_bytes() for p in alvos}
    gravados=[]
    try:
        for p,buf in alvos.items():
            with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
                tmp=Path(f.name);f.write(buf)
            try:tmp.replace(p)
            finally:tmp.unlink(missing_ok=True)
            gravados.append(p)
    except OSError:
        for p in gravados:p.write_bytes(previos[p])
        raise
    return {'dll':sha_novo,'join':sha_join_novo,'controles':provas,'rids':list(FASES),'partidas_nas_fases_finais':132,
            'clubes_por_fase_2026':{rid:sorted({j[1] for r in EDICAO['grupos'][str(rid)] for j in r}) for rid in FASES},
            'sha256':{str(p.relative_to(candidata)):sha(p.read_bytes()) for p in alvos}}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidata',type=Path)
    parser.add_argument('dll',type=Path)
    parser.add_argument('sha_fonte')
    parser.add_argument('sha_novo')
    parser.add_argument('join',type=Path)
    parser.add_argument('sha_join_fonte')
    parser.add_argument('sha_join_novo')
    args=parser.parse_args()
    print(json.dumps(integrar(**vars(args)),ensure_ascii=False,indent=2))
