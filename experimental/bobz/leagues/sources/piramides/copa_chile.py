"""Cria a Copa de la Liga na cópia de desenvolvimento com o protótipo da copa chilena."""
import argparse
from collections import Counter
import json
from pathlib import Path
import struct
import sys
import tempfile

from auditar import DIR, PROJECT, RECIPE, cid, index, table_dir, u32
from equador import conferir
from grades import DATAS,DESVIOS,GRADE
from pacena import empacotar,ordinal,sha

CID,GRUPO,FINAL=820,23552,24576
NOME='Copa de la Liga'
COPA=json.loads((DIR/'chile_copa_2026.json').read_text('utf8'))


def diretivas():
    clubes=COPA['sementes_2025'];grupos=COPA['grupos']
    grade=[GRUPO,0x300|16,6,48];datas=[GRUPO,6];ajustes=[]
    pares=set()
    for rodada in range(1,10):
        jogos=[(ordinal(d),a,b) for r,d,a,b,*_ in COPA['jogos'] if r==rodada]
        base=min(d for d,a,b in jogos)
        if rodada<=6:
            if Counter(t for _,a,b in jogos for t in (a,b))!=Counter(clubes):raise ValueError('Rodada incompleta')
            datas.append(base)
            for _,a,b in jogos:
                if not any(a in g and b in g for g in grupos) or (a,b) in pares:raise ValueError('Grupo/mando divergente')
                pares.add((a,b));grade.extend((rodada,a,b))
        for d,a,b in jogos:
            if d!=base:ajustes.extend((GRUPO if rodada<=6 else FINAL,a,b,base,d))
    if len(pares)!=48 or any((b,a) not in pares for a,b in pares):raise ValueError('Voltas incompletas')
    regra=[GRUPO,FINAL,2026,1,datas[2],48,4,2]
    for g in grupos:regra.extend((4,*g))
    regra.extend((ordinal('2026-07-08'),ordinal('2026-07-12'),2,1,4,2,3,ordinal('2026-11-14'),0,1,32769,32770))
    return grade,datas,ajustes,regra


def montar(mundo,orig):
    db=table_dir(mundo)
    nomes=['Competition','CompetitionRegulation','CompetitionEntry']
    co,reg,ent=[index(db/(n+'.bin'),n) for n in nomes]
    if CID in co or GRUPO in reg or FINAL in reg:raise ValueError('Par ou CID da copa ocupado')
    elite=[u32(e,0) for e in ent.values() if cid(e,8,11)==23]
    if len(elite)!=16 or set(elite)!=set(COPA['sementes_2025']):raise ValueError('Elite de outra edição')
    sys.path.insert(0,str(PROJECT/'framework'))
    from editor_modules import EditorModules
    editor=PROJECT/'entregas/Ordem 1 - Capacidade de competicoes/FL26 Mod Studio/FL26ModStudio.exe'
    loader=EditorModules(editor);sys.meta_path.insert(0,loader)
    try:
        import leaguebuilder as lb, mkleague as mk
        lb.W.set_cid_wide(True)
        if CID not in lb.free_comp_ids(db)[0]:raise ValueError('O editor não liberou o CID')
        c=bytearray(co[56]);mk.set_comp_cid(c,CID);mk.put(c,mk.CODE_OFF,'CHILE_LEAGUE_CUP',mk.COMP-mk.CODE_OFF);co[CID]=c
        for rid,modelo,n in [(GRUPO,538,16),(FINAL,720,4)]:
            row=bytearray(reg[modelo]);row[:8]=struct.pack('<4H',0,rid,0,0);mk.set_reg_cid(row,CID)
            row[11]=(row[11]&192)|n;mk.put_names(row,0,NOME)
            reg[rid]=row
        for i,id in enumerate([id for g in COPA['grupos'] for id in g],1):
            num=max(ent)+1;e=bytearray(12);struct.pack_into('<II',e,0,id,num);mk.set_ent_cid(e,CID);e[9]=i;ent[num]=e
    finally:sys.meta_path.remove(loader)
    grade,datas,ajustes,regra=diretivas()
    linhas=orig.decode('utf8').splitlines()
    pos=[i for i,l in enumerate(linhas) if l.startswith('league 338 ')]
    if len(pos)!=1 or ' lcup=' in linhas[pos[0]]:raise ValueError('Vínculo da ANFP já ocupado')
    linhas[pos[0]]=linhas[pos[0]].replace(' name=',f' lcup={GRUPO} lcuptop=67 lcuplow=0 lcupn=16 name=')
    for prefixo,valores in ((DATAS,datas),(DESVIOS,ajustes)):
        pos=[i for i,l in enumerate(linhas) if l.startswith(prefixo)]
        if len(pos)!=1:raise ValueError('Calendário duplicado ou ausente')
        linhas[pos[0]]+=' '+' '.join(map(str,valores))
    for inicio,v in [(GRADE,grade),('xline fl26_swiss_brregional ',regra)]:
        linhas.append(inicio+' '.join(map(str,v)))
    linhas.extend((f'lphase {GRUPO} {FINAL} 2',f'lpname {FINAL} Semifinal y final'))
    sep='\r\n' if b'\r\n' in orig else '\n'
    banco={}
    for n,registros in zip(nomes,(co,reg,ent)):
        p=db/(n+'.bin');banco[p]=empacotar(p,[registros[k] for k in sorted(registros)])
    return banco,(sep.join(linhas)+sep).encode('utf8')


def integrar(candidata,dll,origem,alvo,join=None,join_origem=None,join_alvo=None):
    sider=Path(candidata)/'SiderAddons';mundo=sider/'livecpk/_FL26Brasil'
    copia=(sider/'modules'/RECIPE,mundo/RECIPE)
    anterior=copia[0].read_bytes()
    if copia[1].read_bytes()!=anterior:raise ValueError('Receitas divergentes')
    mods=(sider/'modules/fl26brasil.dll',Path(candidata)/'FL26 Mod Studio/pack/modules/fl26brasil.dll')
    novo=Path(dll).read_bytes()
    if sha(novo)!=alvo or any(sha(p.read_bytes())!=origem for p in mods):raise ValueError('Módulo da composição divergente')
    arquivos,receita=montar(mundo,anterior)
    if join is not None:
        joins=tuple(p.with_name('fl26join.dll') for p in mods);j=Path(join).read_bytes()
        if sha(j)!=join_alvo or any(sha(p.read_bytes())!=join_origem for p in joins):raise ValueError('Módulo de inscrição divergente')
        sys.path.insert(0,str(DIR.parent/'ordem2/uruguai'))
        from ligacao_auf import receita as ligacao
        receita=ligacao(receita)
        if join_alvo!=join_origem:arquivos.update(dict.fromkeys(joins,j))
    controles=conferir(Path(dll),receita)
    arquivos.update(dict.fromkeys(copia,receita))
    if alvo!=origem:arquivos.update(dict.fromkeys(mods,novo))
    originais={p:p.read_bytes() for p in arquivos};gravados=[]
    try:
        for p,v in arquivos.items():
            with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:f.write(v);tmp=Path(f.name)
            try:tmp.replace(p)
            finally:tmp.unlink(missing_ok=True)
            gravados.append(p)
    except OSError:
        for p in gravados:p.write_bytes(originais[p])
        raise
    return {'cid':CID,'grupo':GRUPO,'final':FINAL,'sementes':COPA['sementes_2025'],'jogos':53,'dll':alvo,
            'join':join_alvo,'controles':controles,'sha256':{str(p.relative_to(candidata)):sha(v) for p,v in arquivos.items()}}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('candidata',type=Path);p.add_argument('dll',type=Path);p.add_argument('origem');p.add_argument('alvo')
    p.add_argument('--join',type=Path);p.add_argument('--join-origem');p.add_argument('--join-alvo')
    print(json.dumps(integrar(**vars(p.parse_args())),ensure_ascii=False,indent=2))
