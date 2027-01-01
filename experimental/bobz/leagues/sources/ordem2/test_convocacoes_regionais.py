"""Exercita regras regionais com Player IDs existentes e atos esportivos simulados."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from abertura import check, index, table_dir
from bezinha.montar import texto
from convocacoes_regionais import convocar, dados_da_candidata, registrar
from procedurais import TAG


def falha(operacao):
    try:
        operacao()
    except ValueError:
        return
    raise AssertionError('Uma inscrição inválida foi aceita')


def testar(candidata, ofi, ufi, pasta_prova):
    db=table_dir(candidata/'SiderAddons/livecpk/_FL26Brasil')
    protegidos=('Team.bin','Player.bin','PlayerAssignment.bin','CompetitionEntry.bin','CompetitionRegulation.bin')
    antes={n:sha256((db/n).read_bytes()).hexdigest() for n in protegidos}
    jogadores=index(db/'Player.bin','Player')
    selecao=next(tid for tid,row in index(db/'Team.bin','Team').items() if row[83]&128)
    falha(lambda:dados_da_candidata(candidata,{selecao:'Setor fictício'}))
    reais={pid for pid,r in jogadores.items() if not texto(r,68,61).endswith(TAG)}
    clubes={r['team_id']:r['setor'] for r in ofi['clubes']}
    assert len(clubes)==len(ofi['clubes'])
    vinculos,perfis,duplos=dados_da_candidata(candidata,clubes)
    assert not duplos and set(perfis)<=jogadores.keys()
    setor='Salto Capital'
    amostra=[pid for pid,tid in vinculos.items() if clubes[tid]==setor and pid in reais and pid in perfis]
    assert len(amostra)>=26
    fichas={p:{'setor':setor,'habilitacao':'simulada','sumulas':['a','b','c','d']} for p in amostra}
    insuficiente=amostra[0]
    fichas[insuficiente]['sumulas']=['a','a','c','d']
    pos,_=perfis[insuficiente];perfis[insuficiente]=(pos,99999)
    rel=convocar('OFI',setor,clubes,vinculos,perfis,fichas,limite=23,edicao=2027)
    ids={r['pid'] for r in rel}
    assert len(ids)==23 and insuficiente not in ids
    assert sum(perfis[r['pid']][0]==0 for r in rel)>=2
    escolhido=rel[0]['pid']
    destino=next(t for t,s in clubes.items() if s=='Artigas Interior')
    mudou={**vinculos,escolhido:destino}
    antes_do_corte=convocar('OFI',setor,clubes,mudou,perfis,fichas,limite=23,edicao=2027)
    assert escolhido not in {r['pid'] for r in antes_do_corte}
    assert not convocar('OFI','Artigas Interior',clubes,mudou,perfis,fichas,limite=23,edicao=2027)
    fichas[escolhido].update(opcao_emprestimo=setor,formulario_opcao='simulado')
    com_opcao=convocar('OFI',setor,clubes,mudou,perfis,fichas,limite=23,edicao=2027)
    assert escolhido in {r['pid'] for r in com_opcao}
    fichas[insuficiente]['excecao']='primeiro_registro'
    assert insuficiente not in {r['pid'] for r in convocar(
        'OFI',setor,clubes,vinculos,perfis,fichas,limite=23,edicao=2027)}
    fichas[insuficiente]['comprovante_da_excecao']='simulado'
    com_excecao=convocar('OFI',setor,clubes,vinculos,perfis,fichas,limite=23,edicao=2027)
    assert insuficiente in {r['pid'] for r in com_excecao}
    h={}
    registrar(h,'OFI',2027,setor,rel)
    adicionais=convocar('OFI',setor,clubes,vinculos,perfis,fichas,limite=5,edicao=2027,ja_inscritos=ids)
    assert len(adicionais)==5 and not ids&{r['pid'] for r in adicionais}
    falha(lambda:registrar(h,'OFI',2027,setor,[*adicionais,rel[0]],adicoes=True))
    registrar(h,'OFI',2027,setor,adicionais,adicoes=True)
    falha(lambda:registrar(h,'OFI',2027,'Artigas Interior',rel))
    with TemporaryDirectory(dir=pasta_prova) as tmp:
        caminho=Path(tmp)/'edicao.json'
        caminho.write_text(json.dumps(h,ensure_ascii=False),'utf8')
        relido=json.loads(caminho.read_bytes())
    assert relido==h
    registrar(relido,'OFI',2027,setor,rel)
    falha(lambda:registrar(relido,'OFI',2027,setor,antes_do_corte))

    fonte_ufi=ufi['clubes_com_filiacao_documentada']
    clubes_ufi={r['team_id']:r['liga'] for r in fonte_ufi}
    departamentos={r['liga']:r['departamento'] for r in fonte_ufi}
    vinc_ufi,perfis_ufi,duplos_ufi=dados_da_candidata(candidata,clubes_ufi)
    assert not duplos_ufi
    campos={}
    for tid in (78737,78741):
        liga=clubes_ufi[tid]
        pids=[p for p,c in vinc_ufi.items() if c==tid and p in reais and p in perfis_ufi]
        provas={pid:{'liga':liga,'habilitacao_apf':'simulada','registro_ufi':'simulado','via':'registro_local'} for pid in pids}
        campo=convocar('UFI',liga,clubes_ufi,vinc_ufi,perfis_ufi,provas,limite=23,edicao=2026)
        assert len(campo)==len(pids)>=11
        p=pids[0]
        provas[p].update(via='retorno',data_registro='2026-08-01')
        sem_atrasado=convocar('UFI',liga,clubes_ufi,vinc_ufi,perfis_ufi,provas,limite=23,edicao=2026)
        assert p not in {r['pid'] for r in sem_atrasado}
        provas[p]['data_registro']='2026-07-31'
        no_prazo=convocar('UFI',liga,clubes_ufi,vinc_ufi,perfis_ufi,provas,limite=23,edicao=2026)
        assert p in {r['pid'] for r in no_prazo}
        registrar(h,'UFI',2026,liga,no_prazo,limite_ufi=23)
        outro_clube=78741 if tid==78737 else 78737
        transferiu={**vinc_ufi,p:outro_clube}
        depois=convocar('UFI',liga,clubes_ufi,transferiu,perfis_ufi,provas,limite=23,edicao=2026)
        assert p not in {r['pid'] for r in depois}
        with TemporaryDirectory(dir=pasta_prova) as tmp:
            caminho=Path(tmp)/'edicao.json'
            caminho.write_text(json.dumps(h,ensure_ascii=False),'utf8')
            relido=json.loads(caminho.read_bytes())
        assert relido==h
        registrar(relido,'UFI',2026,liga,no_prazo,limite_ufi=23)
        falha(lambda:registrar(relido,'UFI',2026,liga,depois,limite_ufi=23))
        campos[liga]=len(campo)
    # Ambas pertencem à 1ª Federação de Concepción, segundo o cadastro da UFI.
    origem=clubes_ufi[78730]
    chegada='Liga Concepcionera de Fútbol'
    departamentos[chegada]=1
    pid=next(pid for pid,t in vinc_ufi.items() if clubes_ufi[t]==origem and pid in perfis_ufi and pid in reais)
    ficha={'liga':chegada,'habilitacao_apf':'simulada','registro_ufi':'simulado','reforco_autorizado':True,
           'liga_de_origem_eliminada':True}
    kwargs={'limite':23,'edicao':2026,'departamentos':departamentos}
    assert not convocar('UFI',chegada,clubes_ufi,vinc_ufi,perfis_ufi,{pid:ficha},**kwargs)
    reforco=convocar('UFI',chegada,clubes_ufi,vinc_ufi,perfis_ufi,{pid:ficha},fase='interdepartamental',**kwargs)
    assert len(reforco)==1 and reforco[0]['pid']==pid
    ficha['liga_de_origem_eliminada']=False
    assert not convocar('UFI',chegada,clubes_ufi,vinc_ufi,perfis_ufi,{pid:ficha},fase='interdepartamental',**kwargs)
    assert antes=={n:sha256((db/n).read_bytes()).hexdigest() for n in protegidos}
    return {'tipo':'Elencos BIN reais com súmulas, habilitações e transferências simuladas',
            'bin_sha256':antes,'ofi':{'setor':setor,'clubes_verificados':len(clubes),'vinculos':len(vinculos),
            'convocados_no_cenario':len(ids),'adicoes':len(adicionais),'transferencia_antes_do_registro':True,
            'recarga_de_lista_registrada':True},'ufi':{'clubes_verificados':len(clubes_ufi),'vinculos':len(vinc_ufi),
            'exemplo_interdepartamental':campos,'reforco_do_mesmo_departamento':[origem,chegada],
            'transferencia_antes_do_registro':True,'recarga_de_lista_registrada':True},
            'runtime':'Bancada de convocação e recarga de arquivo. Registro da escalação e disputa na Liga Master pendentes.'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for nome in ('candidata','ofi','ufi','saida'):
        p.add_argument(nome,type=Path)
    a=p.parse_args()
    rel=testar(a.candidata,json.loads(a.ofi.read_bytes()),json.loads(a.ufi.read_bytes()),a.saida.parent)
    a.saida.write_text(json.dumps(rel,ensure_ascii=False,indent=2)+'\n','utf8')
    print(f'OFI: {rel["ofi"]["convocados_no_cenario"]} convocações e recarga. UFI: {rel["ufi"]["exemplo_interdepartamental"]}.')
