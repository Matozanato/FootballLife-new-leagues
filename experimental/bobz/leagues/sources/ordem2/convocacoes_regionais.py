"""Apura convocações por filiação e conserva as listas de cada edição em bancada."""
from collections import defaultdict
from datetime import date
from pathlib import Path
import sys

from abertura import check, index, table_dir, u32
from bezinha.montar import bits

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'framework'))
from editor_modules import EditorModules


def dados_da_candidata(candidata, clubes):
    pasta=table_dir(candidata/'SiderAddons/livecpk/_FL26Brasil')
    times=index(pasta/'Team.bin','Team')
    jogadores=index(pasta/'Player.bin','Player')
    check(all(tid in times and not times[tid][83]&128 for tid in clubes),
          'Uma filiação regional aponta para cadastro inexistente ou seleção FIFA')
    vinculos=defaultdict(set)
    for row in index(pasta/'PlayerAssignment.bin','PlayerAssignment').values():
        pid,tid=u32(row,4),u32(row,8)
        if tid in times and not times[tid][83]&128:
            vinculos[pid].add(tid)
    locais={pid:next(iter(ids)) for pid,ids in vinculos.items()
            if len(ids)==1 and ids<=clubes.keys() and pid in jogadores}
    duplos=sorted(pid for pid,ids in vinculos.items() if len(ids)>1 and ids&clubes.keys())
    loader=EditorModules(candidata/'FL26 Mod Studio/FL26ModStudio.exe')
    sys.meta_path.insert(0,loader)
    try:
        import playeredit
        atributos=[k for k,(_,n,base) in playeredit.FIELDS.items() if (n,base)==(6,40)]
        goleiro=[k for k in atributos if k.startswith('GK ')]
        linha=[k for k in atributos if not k.startswith('GK ')]
        check(len(goleiro)==5 and len(linha)==20,'Atributos de força divergentes')
        perfis={}
        for pid in locais:
            row=jogadores[pid];pos=bits(row,434,4)
            if pos>=13:
                continue
            valores=[playeredit.getf(row,k) for k in (linha if pos else goleiro)]
            forca=sum(sorted(valores,reverse=True)[:10]) if pos else 2*sum(valores)
            perfis[pid]=(pos,forca)
    finally:
        sys.meta_path.remove(loader)
    return locais,perfis,duplos


def motivo_ofi(setor, filiacao, ficha):
    if not ficha.get('habilitacao') or ficha.get('setor')!=setor:
        return None
    if filiacao!=setor and (ficha.get('opcao_emprestimo')!=setor or not ficha.get('formulario_opcao')):
        return None
    if len(set(ficha.get('sumulas',())))>=4:
        return 'quatro sumulas oficiais'
    if (ficha.get('comprovante_da_excecao')
            and ficha.get('excecao') in ('temporada_no_setor','retorno_emprestimo','primeiro_registro')):
        return ficha['excecao']
    return None


def motivo_ufi(liga, filiacao, ficha, fase, departamentos, edicao):
    if not ficha.get('habilitacao_apf') or not ficha.get('registro_ufi') or ficha.get('liga')!=liga:
        return None
    if filiacao==liga:
        via=ficha.get('via')
        if via=='registro_local':
            return via
        entrada=ficha.get('data_registro')
        if (via in ('retorno','clube_ufi_na_apf') and entrada
                and date.fromisoformat(entrada)<=date(edicao,7,31)):
            return via
        # A data de nascimento e o histórico de primeiro vínculo exigem verificação federativa.
        if via in ('origem_apf_antes_dos_21','liberado_de_clube_ufi','estrangeiro_primeiro_registro_ufi'):
            return via if ficha.get('comprovante_da_excecao') else None
        return None
    if (fase in ('interdepartamental','nacional') and filiacao in departamentos
            and departamentos[filiacao]==departamentos.get(liga) and ficha.get('reforco_autorizado')
            and ficha.get('liga_de_origem_eliminada')):
        return 'reforco do mesmo departamento'
    return None


def convocar(entidade, setor, clubes, vinculos, perfis, fichas, *, limite, edicao,
             fase='inicial', departamentos=None, ja_inscritos=()):
    check(entidade in ('OFI','UFI') and limite>0 and (entidade!='OFI' or limite<=40),
          'Competição regional ou limite inválido')
    motivos={}
    for pid,ficha in fichas.items():
        if pid not in perfis or pid not in vinculos or pid in ja_inscritos:
            continue
        filiacao=clubes.get(vinculos[pid])
        if entidade=='OFI':
            motivo=motivo_ofi(setor,filiacao,ficha)
        else:
            motivo=motivo_ufi(setor,filiacao,ficha,fase,departamentos or {},edicao)
        if motivo:
            motivos[pid]=motivo
    ordem=sorted(motivos,key=lambda pid:(-perfis[pid][1],pid))
    # As duas vagas de goleiro são da bancada do mod, dentro da lista permitida.
    gk=[pid for pid in ordem if perfis[pid][0]==0][:min(limite,2)]
    elenco=[*gk,*(pid for pid in ordem if pid not in gk)][:limite]
    return [{'pid':pid,'clube_no_registro':vinculos[pid],'motivo':motivos[pid]} for pid in elenco]


def registrar(historico, entidade, edicao, setor, lista, *, adicoes=False, limite_ufi=None):
    chave=f'{entidade}:{edicao}:{setor}'
    registro='adicoes' if adicoes else 'inicial'
    atual=historico.get(chave,{})
    if registro in atual:
        check(atual[registro]==lista,'A lista já registrada diverge da proposta')
        return
    check(not adicoes or entidade=='OFI' and 'inicial' in atual,'Adições sem lista inicial OFI')
    pids={r['pid'] for r in lista}
    limite=(5 if adicoes else 40) if entidade=='OFI' else limite_ufi
    check(entidade in ('OFI','UFI') and limite and 0<len(pids)==len(lista)<=limite,
          'Quantidade de inscritos inválida')
    prefixo=f'{entidade}:{edicao}:'
    usados={r['pid'] for k,v in historico.items() if k.startswith(prefixo)
            for elenco in v.values() for r in elenco}
    check(usados.isdisjoint(pids),'Um atleta já está inscrito nessa edição')
    historico[chave]={**atual,registro:[dict(r) for r in lista]}
