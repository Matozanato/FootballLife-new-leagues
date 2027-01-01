"""Inscreve as quatro zonas do Federal A e a grade do Conselho Federal."""
import argparse
from datetime import date
import json
from pathlib import Path
import sys
import tempfile

from abertura import DIR, PROJECT, check, index, table_dir, validate
from expandir import FEDERAL_A, KEYS, REC, cid, u32
from federal_a import EDICAO, FONTE
from conmebol.integrar_piramides import serializar
sys.path.insert(0,str(DIR.parent/'piramides'))
from grades import validar_dll

FIXTURE=json.loads((FONTE/'primeira-fase.json').read_bytes())
TABELAS=('Competition','CompetitionRegulation','CompetitionEntry')


def zona(z,rid):
    cid_liga,n=FEDERAL_A[rid]
    campo=[c['id'] for c in EDICAO['clubes'] if c['zona']==z]
    # O campeão de 2026 está na Nacional. A AFA ainda precisa publicar as zonas de 2027.
    troca={77900:73355}
    campo=[troca.get(t,t) for t in campo]
    grade=[rid,0x300|n|(0x400 if n%2 else 0),18,n*(n-1)]
    datas=[rid,18]; mandos=set()
    for r,(dia,jogos) in enumerate(FIXTURE['zonas'][str(z)],1):
        datas.append((date.fromisoformat(dia)-date(2026,1,1)).days)
        presentes=set()
        for a,b in jogos:
            a,b=troca.get(a,a),troca.get(b,b)
            check(a!=b and (a,b) not in mandos and not {a,b}&presentes,'Confronto inválido')
            presentes.update((a,b)); mandos.add((a,b)); grade.extend((r,a,b))
        check(len(presentes)==n//2*2,'Rodada incompleta')
    check(len(campo)==n and mandos=={(a,b) for a in campo for b in campo if a!=b}
          and datas[2:]==sorted(set(datas[2:])),'Zona ou calendário divergente')
    return campo,grade,datas


def aplicar(candidata):
    check(candidata.is_relative_to(PROJECT/'.work') or (candidata.parent==PROJECT/'entregas' and
          candidata.name.startswith('Ordem 2')),'Selecione a candidata de desenvolvimento')
    sider=candidata/'SiderAddons'
    mundo=sider/'livecpk/_FL26Brasil'
    receita=mundo/'fl26world.txt';runtime=sider/'modules/fl26world.txt'
    raw=receita.read_bytes()
    check(raw==runtime.read_bytes(),'Receitas divergentes')
    linhas=raw.decode().splitlines()
    data_idx,=[i for i,l in enumerate(linhas) if l.startswith('xline fl26_swiss_br_dates ')]
    db=table_dir(mundo)
    regs=index(db/'CompetitionRegulation.bin','CompetitionRegulation')
    check(not regs.keys()&FEDERAL_A.keys(),'Federal A já instalado ou RID ocupado')
    clubes=index(db/'Team.bin','Team')
    sys.path.insert(0,str(PROJECT/'framework'))
    from editor_modules import EditorModules
    loader=EditorModules(candidata/'FL26 Mod Studio/FL26ModStudio.exe')
    sys.meta_path.insert(0,loader)
    try:
        import leaguebuilder as lb
        import mkleague as mk
        lb.W.set_cid_wide(True)
        livres=lb.free_comp_ids(db)[0]
        tabelas=[mk.load(db,n+'.bin') for n in TABELAS]
        campos={}
        for z,(rid,(comp,n)) in enumerate(FEDERAL_A.items(),1):
            campo,grade,datas=zona(z,rid)
            check(comp in livres and set(campo)<=clubes.keys(),'Clube ausente ou CID ocupado')
            nome=f'Torneo Federal A - Zona {z}'
            mk.add_league(*tabelas,comp,rid,mk.enc_region(17),nome,f'ARGENTINA_FEDERAL_A_Z{z}',
                          campo,proto_code='FL_335_LEAGUE',quiet=True,tier=3)
            linhas[data_idx]+=' '+' '.join(map(str,datas))
            linhas.extend([f'league {rid} cid={comp} region=17 country=144 conf=4 slot=197 tier=3 promote=0 demote=0 '
                           f'clubs={n} legs=2 cal=1 kickoff={datas[2]} name={nome}',
                           'xline fl26_swiss_brgrid '+' '.join(map(str,grade))])
            campos[rid]=campo
    finally:
        sys.meta_path.remove(loader)
    check(len({t for campo in campos.values() for t in campo})==37,'Dupla inscrição no Federal A')
    sep='\r\n' if b'\r\n' in raw else '\n'
    nova=(sep.join(linhas)+sep).encode()
    controles=validar_dll(sider/'modules/fl26brasil.dll',nova)
    antes={}; depois={receita:nova,runtime:nova}
    for nome,table in zip(TABELAS,tabelas,strict=True):
        arq=db/(nome+'.bin'); antigos=index(arq,nome)
        tamanho=REC[nome]; rows=[table[i:i+tamanho] for i in range(0,len(table),tamanho)]
        if nome!='CompetitionEntry':
            rows.sort(key=KEYS[nome])
        check([r for r in rows if KEYS[nome](r) in antigos]==list(antigos.values()),'Registro legado modificado')
        if nome=='CompetitionEntry':
            for rid,(c,_) in FEDERAL_A.items():
                check([u32(r,0) for r in rows if cid(r,8,11)==c]==campos[rid],'Ordem de inscrição divergente')
        depois[arq]=serializar(arq,rows)
    try:
        for path,b in depois.items():
            antes[path]=path.read_bytes()
            with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
                tmp=Path(f.name); f.write(b)
            try:tmp.replace(path)
            finally:tmp.unlink(missing_ok=True)
        validate(mundo)
    except Exception:
        for path,b in antes.items():path.write_bytes(b)
        raise
    rel={'fonte':FIXTURE['fonte'],'sha256_pdf':FIXTURE['sha256'],'clubes_por_zona':campos,'mandos':306,
         'rodadas_por_zona':18,'controle_dll':controles,'substituicao_projetada':{'77900':73355}}
    (candidata/'Conferencia/ordem2/zonas-federal-a.json').write_text(json.dumps(rel,ensure_ascii=False,indent=1)+'\n','utf8')
    return controles


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('candidata',type=Path)
    print(aplicar(p.parse_args().candidata.resolve(strict=True)))
