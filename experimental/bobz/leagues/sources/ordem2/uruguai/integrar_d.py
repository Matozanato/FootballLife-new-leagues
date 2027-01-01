"""Integra a Divisional D uruguaia a uma cópia de desenvolvimento."""
import argparse
import json
from pathlib import Path
import shutil
import sys
import tempfile

DIR = Path(__file__).resolve().parent
sys.path[:0] = [str(DIR), str(DIR.parents[1]), str(DIR.parents[2]/'framework')]
from divisional_d import AUF, CAMPO, CID, PLAYOFF, REGULAR, classificar, receita
from bezinha.montar import montar
from capacidade.piloto_grade_bezinha import adicionar_liga_pareada
from editor_modules import EditorModules
from expandir import KEYS, PROJECT, REC, assemble, check, cid, index, table_dir, u32, validate
from integrar_candidata import uniformes_provisorios, vincular_escudos


def planteles(edicao=AUF):
    times, goleiros = [], {}
    dados = {'atletas':{}, 'tecnicos':{}, 'jogos':edicao['jogos'], 'fonte':'{}',
             'federacao':'AUF', 'campo_registro':'indice_plantel_auf', 'numeros_publicados':False}
    for c in edicao['clubes']:
        nome, lista, referencia = c['nome'], c['jogadores'], c['fonte_plantel']
        if not lista:
            check(c['id']==77817,'Plantel AUF ausente para '+nome)
            continue
        times.append((c['id'], nome, nome, c['oficial'], c.get('cidade',''), c['sigla'].ljust(3,'\0')))
        gk = next((j for j in lista if j.get('posicao')=='Golero'), None)
        if not gk:
            # A AUF não preencheu posição para este plantel. Preserva a identidade
            # e registra quem ocupou o lugar por minutos/jogos, para a revisão.
            gk = max((j for j in lista if not j['gols']), key=lambda j:j['minutos'])
            goleiros[nome] = gk['nome']
        ordenados = [gk, *(j for j in lista if j is not gk)]
        dados['atletas'][nome] = {i:[j['nome'],i,'plantel 1A','',referencia,j['jogos'],j is gk]
                                  for i,j in enumerate(ordenados[:45],1)}
        comissao = c['comissao_auf']
        tec = next((n for n in comissao if len(n.split())>=2 and '.' not in n),comissao[0])
        dados['tecnicos'][nome] = (tec.title() if tec.isupper() else tec, referencia)
    return times,dados,goleiros


def inscrever(mundo, editor, saida):
    db=table_dir(mundo)
    loader=EditorModules(editor)
    sys.meta_path.insert(0,loader)
    try:
        import leaguebuilder as lb
        import mkleague as mk
        lb.W.set_cid_wide(True)
        livres, _=lb.free_comp_ids(db)
        check(CID in livres,'O CID 819 da Divisional D já tem proprietário')
        nomes=('Competition','CompetitionRegulation','CompetitionEntry')
        tabelas=[mk.load(db,n+'.bin') for n in nomes]
        regs=index(db/'CompetitionRegulation.bin','CompetitionRegulation')
        check(not {REGULAR,PLAYOFF} & regs.keys(),'Par de regulamentos AUF já em uso')
        # O par anterior fica reservado à Paceña mesmo em um ensaio sem a Bolívia.
        ocupados=set(regs)|{3072,4096}
        par=adicionar_liga_pareada(mk,tabelas,ocupados,CID,97,'Divisional D AUF','AUF_DIV_D',CAMPO,
                                   'FL_345_LEAGUE',4,regs[13],8)
        check(par==(REGULAR,PLAYOFF),'O editor atribuiu outro par de regulamentos')
        for nome,tabela in zip(nomes[:2],tabelas[:2],strict=True):
            t=REC[nome]
            tabela[:]=b''.join(sorted((tabela[i:i+t] for i in range(0,len(tabela),t)),key=KEYS[nome]))
        mk.write_tables(saida,*tabelas)
        for n in nomes:
            novo=table_dir(saida)/(n+'.bin')
            antes=index(db/(n+'.bin'),n)
            depois=index(novo,n)
            check([(k,v) for k,v in depois.items() if k in antes]==list(antes.items()),
                  'O editor alterou um registro existente de '+n)
            shutil.copyfile(novo,db/(n+'.bin'))
    finally:
        sys.meta_path.remove(loader)
    ent=index(db/'CompetitionEntry.bin','CompetitionEntry')
    check([u32(r,0) for r in ent.values() if cid(r,8,11)==CID]==CAMPO,'Inscrições AUF incorretas')


def aplicar(candidata):
    candidata=candidata.resolve(strict=True)
    check(candidata.is_relative_to(PROJECT/'.work') or
          (candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2')),
          'Selecione uma cópia de desenvolvimento da ordem 2')
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    runtime=candidata/'SiderAddons/modules/fl26world.txt'
    editor=candidata/'FL26 Mod Studio/FL26ModStudio.exe'
    check(runtime.read_bytes()==(mundo/'fl26world.txt').read_bytes(),'Receitas de entrada divergentes')
    conf=candidata/'Conferencia/ordem2'
    check(not (conf/'divisional-d.json').exists(),'A D já foi instalada')
    with tempfile.TemporaryDirectory(dir=PROJECT/'.work') as t:
        tmp=Path(t)
        clubes,dados,goleiros=planteles()
        ledger=tmp/'planteles-auf.csv'
        resumo=montar(mundo,tmp/'adicao',ledger,clubes=clubes,dados=dados,modelo=73591)
        alvo=tmp/'mundo'
        assemble(mundo,tmp/'adicao',alvo)
        inscrever(alvo,editor,tmp/'inscricoes')
        rec=alvo/'fl26world.txt'
        rec.write_bytes(receita(rec.read_bytes()))
        banco=validate(alvo)
        uniformes=Path('common/character0/model/character/uniform/team')
        (alvo/uniformes).mkdir(parents=True,exist_ok=True)
        for nome in ('UniformParameter.bin','UniColor.bin'):
            shutil.copy2(mundo/uniformes/nome,alvo/uniformes/nome)
        uniformes_provisorios(alvo,ledger,editor)
        escudos=vincular_escudos(alvo,set(CAMPO),DIR/'escudos')
        ranking,pontos=classificar(AUF['jogos'])
        rel={'cid':CID,'regulamentos':[REGULAR,PLAYOFF],'clubes':CAMPO,'tabela_2026':ranking,
             'pontos':{i:pontos[i][0] for i in ranking},'banco':banco['registros'],
             'escudos':escudos,'planteles':resumo,'goleiros_de_posicao_projetada':goleiros,
             'tecnicos':'Um integrante da comissão publicada por clube; função de principal requer conferência.',
             'fonte':AUF['regulamento'],'perfil_plantel':'Categoria 1A de 2026. Numeração e posições sem ficha são provisórias.',
             'abertura':'Campo da D de 2026 enquanto o acesso real de 2027 está em disputa. Classificação à C consultável pelos resultados por ano.'}
        for f in alvo.rglob('*'):
            if f.is_file():
                dest=mundo/f.relative_to(alvo)
                if not dest.exists() or f.read_bytes()!=dest.read_bytes():
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copy2(f,dest)
        runtime.write_bytes(rec.read_bytes())
        conf.mkdir(parents=True,exist_ok=True)
        shutil.copy2(ledger,conf/ledger.name)
        (conf/'divisional-d.json').write_text(json.dumps(rel,ensure_ascii=False,indent=2)+'\n','utf8')
    return rel


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidata',type=Path)
    print(json.dumps(aplicar(parser.parse_args().candidata)['banco']))
