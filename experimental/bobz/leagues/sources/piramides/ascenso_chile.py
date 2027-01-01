"""Regulamentos e calendário da Liguilla e dos desempates da ANFP."""
from pathlib import Path
import json

from auditar import DIR, RECIPE, cid, index, table_dir, u32
from grades import DESVIOS
from pacena import empacotar, ordinal, sha

B, LIGUILLA, TITULO, PERMANENCIA = 338,720,1362,1744
FIXTURES=json.loads((DIR/'chile_edicao_2026.json').read_text('utf8'))['338']['rodadas']
QUARTAS=[('2026-11-20','2026-11-26',73441,73448),
         ('2026-11-21','2026-11-27',73439,73438),
         ('2026-11-22','2026-11-28',73447,73440)]


def formatos(campo):
    inicio=ordinal('2026-02-20')
    def chave(rid,fases,quantidade):
        return [B,rid,2026,2,inicio,240,1,quantidade,16,*campo,*fases]
    # As semifinais e a decisão usam janelas projetadas ao terminar o corte.
    mata=[ordinal('2026-11-20'),ordinal('2026-11-26'),4099,3,8,4,7,5,6,
          ordinal('2026-12-02'),ordinal('2026-12-06'),4098,2,32771,32769,32770,
          ordinal('2026-12-12'),ordinal('2026-12-19'),4097,32769,32770]
    d=ordinal('2026-11-21')
    return [chave(LIGUILLA,mata,3),chave(TITULO,[d,0,1,1,2],1),chave(PERMANENCIA,[d,0,1,15,16],1)]


def montar(mundo,receita):
    db=table_dir(mundo)
    p=db/'CompetitionRegulation.bin'
    regs=index(p,'CompetitionRegulation')
    if cid(regs[B],8,2320)!=224 or cid(regs[LIGUILLA],8,2320)!=692:
        raise ValueError('Registros da ANFP divergentes')
    campo=[u32(row,0) for row in index(db/'CompetitionEntry.bin','CompetitionEntry').values() if cid(row,8,11)==224]
    if len(campo)!=16 or set(campo)!={t for jornada in FIXTURES for _,a,b,*_ in jornada for t in (a,b)}:
        raise ValueError('Inscrição do Ascenso diverge da temporada')
    specs=formatos(campo)
    if any(k in regs for k in (TITULO,PERMANENCIA)):
        raise ValueError('RID do desempate já ocupado')
    from auditar import PROJECT
    import sys
    sys.path.insert(0,str(PROJECT/'framework'))
    from editor_modules import EditorModules
    exe=PROJECT/'entregas/Ordem 1 - Capacidade de competicoes/FL26 Mod Studio/FL26ModStudio.exe'
    loader=EditorModules(exe);sys.meta_path.insert(0,loader)
    try:
        import leaguebuilder as lb, mkleague as mk
        lb.W.set_cid_wide(True)
        for rid,nome in ((TITULO,'Final por el título'),(PERMANENCIA,'Final por la permanencia')):
            row=bytearray(regs[LIGUILLA])
            row[:8]=bytes(2)+rid.to_bytes(2,'little')+bytes(4)
            mk.set_reg_cid(row,224);mk.put_names(row,0,nome)
            row[11]=(row[11]&192)|2
            regs[rid]=row
    finally:
        sys.meta_path.remove(loader)
    linhas=receita.decode('utf8').splitlines()
    velha='poff 720 up=67 low=338 hold=338:2 entry=338:2,338:5,338:3,338:4'
    if linhas.count(velha)!=1:raise ValueError('Vínculo da Liguilla incompatível')
    linhas[linhas.index(velha)]='poff 720 up=67 low=338 hold=338:2 entry='+','.join(f'338:{i}' for i in range(2,9))
    i,=[i for i,l in enumerate(linhas) if l.startswith(DESVIOS)]
    for ida,volta,a,b in QUARTAS:
        for atual,base,casa,fora in ((ida,QUARTAS[0][0],a,b),(volta,QUARTAS[0][1],b,a)):
            if atual!=base:linhas[i]+=f' 720 {casa} {fora} {ordinal(base)} {ordinal(atual)}'
    for v in specs:
        if any(l.startswith(f'xline fl26_swiss_brregional 338 {v[1]} ') for l in linhas):
            raise ValueError('Regulamento nativo da Liguilla duplicado')
        linhas.append('xline fl26_swiss_brregional '+' '.join(map(str,v)))
    for rid,nome in ((TITULO,'Final por el título'),(PERMANENCIA,'Final por la permanencia')):
        linhas.extend((f'lphase 338 {rid} 2',f'lpname {rid} {nome}'))
    linhas.extend(('lphase 338 720 2','lpname 720 Liguilla de Ascenso'))
    sep='\r\n' if b'\r\n' in receita else '\n'
    return {p:empacotar(p,[regs[k] for k in sorted(regs)])},(sep.join(linhas)+sep).encode('utf8')


def publicar(candidata,anterior,nova):
    import sys
    sys.path.insert(0,str(DIR.parent/'brasil'))
    from adesao_paulista import gravar
    from equador import conferir
    antiga,composta=[json.loads((p/'resultado.json').read_text('utf8')) for p in (anterior,nova)]
    mods=[candidata/'SiderAddons/modules',candidata/'FL26 Mod Studio/pack/modules']
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    receitas=[mods[0]/RECIPE,mundo/RECIPE]
    orig=receitas[0].read_bytes()
    if receitas[1].read_bytes()!=orig:raise ValueError('Receitas divergentes')
    novo,anteriores={},{}
    for nome,controle,destino,arquivo in (
        ('fl26brasil.dll',antiga['sha256'],composta['sha256'],nova/'brasil/fl26brasil.dll'),
        ('fl26chain.dll',composta['chain']['origem'],composta['chain']['sha256'],nova/'chain/fl26chain.dll')):
        data=arquivo.read_bytes()
        if sha(data)!=destino:raise ValueError('A composição de '+nome+' mudou no disco')
        for caminho in (p/nome for p in mods):
            prev=caminho.read_bytes()
            if sha(prev)!=controle:raise ValueError('A origem de '+str(caminho)+' não é a composição prevista')
            anteriores[caminho]=prev;novo[caminho]=data
    pesdb,receita=montar(mundo,orig)
    controles=conferir(nova/'brasil/fl26brasil.dll',receita)
    novo.update(pesdb);novo.update(dict.fromkeys(receitas,receita))
    for p in [*pesdb,*receitas]:anteriores[p]=p.read_bytes()
    gravados=gravar(novo,anteriores)
    return {'arquivos':len(gravados),'sha256':{p.name:sha(data) for p,data in novo.items()},
            'regulamentos':[LIGUILLA,TITULO,PERMANENCIA],'controles':controles}


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('candidata','anterior','nova'):
        parser.add_argument(key,type=Path)
    print(json.dumps(publicar(**vars(parser.parse_args())),indent=2))
