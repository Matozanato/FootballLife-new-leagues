"""Monta e confere a Primera C e a primeira vaga confirmada na Segunda AUF."""
import argparse
import json
from pathlib import Path
import shutil
import struct
import sys
import tempfile

from integrar_d import (DIR, KEYS, PROJECT, REC, EditorModules, adicionar_liga_pareada, assemble,
        check, cid, index, montar, planteles, table_dir, u32, uniformes_provisorios,
        validate, vincular_escudos)
from primera_c import (ACESSO, BELLA_VISTA, C, CHAVE, CID, COOPER, FINAL, INICIAL,
                       URUGUAY_MONTEVIDEO, configuracao, receita, reconstituir)


def competicoes(mundo,editor,saida,inscritos):
    db=table_dir(mundo)
    loader=EditorModules(editor)
    sys.meta_path.insert(0,loader)
    try:
        import leaguebuilder as lb
        import mkleague as mk
        lb.W.set_cid_wide(True)
        check(CID in lb.free_comp_ids(db)[0],'CID 818 indisponível')
        nomes=('Competition','CompetitionRegulation','CompetitionEntry')
        tabelas=[mk.load(db,n+'.bin') for n in nomes]
        regs=index(db/'CompetitionRegulation.bin','CompetitionRegulation')
        check(not {INICIAL,CHAVE,FINAL,ACESSO} & regs.keys(),'Conflito nos regulamentos da C')
        # Os pares de outras associações podem estar livres em uma prova parcial.
        ocupados=set(regs)|set(range(1024,INICIAL,1024))
        par=adicionar_liga_pareada(mk,tabelas,ocupados,CID,97,'Primera Divisional C','AUF_DIV_C',inscritos,
                                  'FL_345_LEAGUE',3,regs[13],4)
        check(par==(INICIAL,CHAVE),'Par da Primera C divergente')
        tam=REC['CompetitionRegulation']
        for rid,nt,nome in [(FINAL,18,'Torneo Final Divisional C'),(ACESSO,2,'Segundo ascenso')]:
            # Seleciona por RID para que a segunda iteração não use o registro recém-inserido.
            modelo=INICIAL if rid==FINAL else CHAVE
            row=next(tabelas[1][j:j+tam] for j in range(0,len(tabelas[1]),tam)
                     if struct.unpack_from('<H',tabelas[1],j+mk.R_ID)[0]==modelo)
            struct.pack_into('<H',row,mk.R_ID,rid)
            row[mk.R_TEAMS]=(row[mk.R_TEAMS]&0xc0)|nt
            mk.put_names(row,0,nome)
            tabelas[1].extend(row)
        for nome,tabela in zip(nomes[:2],tabelas[:2],strict=True):
            n=REC[nome]
            tabela[:]=b''.join(sorted((tabela[k:k+n] for k in range(0,len(tabela),n)),key=KEYS[nome]))
        tam=REC['CompetitionEntry']
        antes=index(db/'CompetitionEntry.bin','CompetitionEntry')
        b=[eid for eid,r in antes.items() if cid(r,8,11)==235 and u32(r,0)==URUGUAY_MONTEVIDEO]
        check(len(b)==1,'Uruguay Montevideo precisa ocupar uma única vaga na Segunda de entrada')
        for k in range(0,len(tabelas[2]),tam):
            if struct.unpack_from('<I',tabelas[2],k+4)[0]==b[0]:
                struct.pack_into('<I',tabelas[2],k,BELLA_VISTA)
        mk.write_tables(saida,*tabelas)
        for nome in nomes:
            fonte=table_dir(saida)/(nome+'.bin')
            original=index(db/(nome+'.bin'),nome)
            novo=index(fonte,nome)
            if nome=='CompetitionEntry':
                r=original[b[0]]
                original[b[0]]=struct.pack('<I',BELLA_VISTA)+r[4:]
            check([(i,r) for i,r in novo.items() if i in original]==list(original.items()),
                  'Alteração inesperada de '+nome)
            shutil.copyfile(fonte,db/(nome+'.bin'))
    finally:
        sys.meta_path.remove(loader)
    ent=index(db/'CompetitionEntry.bin','CompetitionEntry')
    b={u32(r,0) for r in ent.values() if cid(r,8,11)==235}
    c=[u32(r,0) for r in ent.values() if cid(r,8,11)==CID]
    check(c==inscritos and not b.intersection(c) and {73592,BELLA_VISTA}<=b,'Inscrições B/C divergentes')


def aplicar(candidata):
    candidata=Path(candidata).resolve(strict=True)
    check(candidata.is_relative_to(PROJECT/'.work') or
          (candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2')),
          'Selecione uma cópia de desenvolvimento da ordem 2')
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    runtime=candidata/'SiderAddons/modules/fl26world.txt'
    editor=candidata/'FL26 Mod Studio/FL26ModStudio.exe'
    check(runtime.read_bytes()==(mundo/'fl26world.txt').read_bytes(),'Receitas de entrada divergentes')
    conf=candidata/'Conferencia/ordem2'
    check(not (conf/'primera-c.json').exists(),'A C já foi instalada')
    with tempfile.TemporaryDirectory(dir=PROJECT/'.work') as t:
        tmp=Path(t)
        times,dados,goleiros=planteles(C)
        ids={r[0] for r in times}
        check(len(ids)==28 and COOPER not in ids,'Cooper precisa da habilitação da AUF')
        ledger=tmp/'planteles-auf-c.csv'
        resumo=montar(mundo,tmp/'adicao',ledger,clubes=times,dados=dados,modelo=73591)
        alvo=tmp/'mundo'
        assemble(mundo,tmp/'adicao',alvo)
        series,*_,datas_provisorias=configuracao()
        campo=[t for g in series for t in g]
        competicoes(alvo,editor,tmp/'inscricoes',campo)
        rec=alvo/'fl26world.txt'
        rec.write_bytes(receita(rec.read_bytes()))
        banco=validate(alvo)
        rel_uniforme=Path('common/character0/model/character/uniform/team')
        (alvo/rel_uniforme).mkdir(parents=True,exist_ok=True)
        for nome in ('UniformParameter.bin','UniColor.bin'):
            shutil.copy2(mundo/rel_uniforme/nome,alvo/rel_uniforme/nome)
        uniformes_provisorios(alvo,ledger,editor)
        artes=tmp/'escudos'
        artes.mkdir()
        origens=json.loads((DIR/'escudos_c/origens.json').read_text('utf8'))
        for tid in ids:
            shutil.copyfile(DIR/'escudos_c'/f'{tid}.png',artes/f'{tid}.png')
        (artes/'origens.json').write_text(json.dumps({i:origens[str(i)] for i in ids}),'utf8')
        escudos=vincular_escudos(alvo,ids,artes)
        rel={'cid':CID,'regulamentos':[INICIAL,CHAVE,FINAL,ACESSO],'banco':banco['registros'],
             'abertura':series,'segundo_acesso_provisorio_na_b':73592,'primeiro_acesso_na_b':BELLA_VISTA,
             'queda_confirmada_na_c':URUGUAY_MONTEVIDEO,'replay_2026':reconstituir(),
             'datas_projetadas_sem_horario_publicado':datas_provisorias,
             'planteles':resumo,'goleiros_com_posicao_projetada':goleiros,'escudos':escudos}
        for f in alvo.rglob('*'):
            if f.is_file():
                dest=mundo/f.relative_to(alvo)
                if not dest.exists() or f.read_bytes()!=dest.read_bytes():
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copy2(f,dest)
        runtime.write_bytes(rec.read_bytes())
        conf.mkdir(parents=True,exist_ok=True)
        shutil.copy2(ledger,conf/ledger.name)
        (conf/'primera-c.json').write_text(json.dumps(rel,ensure_ascii=False,indent=2)+'\n','utf8')
    return rel


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidata',type=Path)
    print(aplicar(parser.parse_args().candidata)['banco'])
