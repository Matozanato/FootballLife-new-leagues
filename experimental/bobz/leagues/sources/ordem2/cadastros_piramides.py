"""Cadastro de clubes e elencos pesquisados nas pirâmides da Ordem 2."""
from collections import defaultdict
import csv
import json
from pathlib import Path
import shutil
import sys
import tempfile

DIR=Path(__file__).resolve().parent
sys.path[:0]=[str(DIR.parent),str(DIR.parents[1]/'framework')]
from abertura import salvar_tabela
from bezinha.montar import bits, candidatos, montar, normalizar, set_bits, texto
from editor_modules import EditorModules
from expandir import PROJECT, assemble, check, index, table_dir, u32, validate
from integrar_candidata import uniformes_provisorios, vincular_escudos
from procedurais import POSICOES, TAG, banco_nomes, gerar_dados, registro
from brasil.adesao_paulista import gravar


def convocar(mundo,clubes,fontes,*,pais,bases_atletas,indices_cadastro,federacao,jogos=()):
    """Concilia os nomes pesquisados antes de preencher 23 vagas, de forma determinística."""
    db=table_dir(mundo)
    banco=index(db/'Player.bin','Player')
    times_base=index(db/'Team.bin','Team')
    vinculos=index(db/'PlayerAssignment.bin','PlayerAssignment')
    selecoes={i for i,row in times_base.items() if row[83]&128}
    vinculados={u32(v,4) for v in vinculos.values() if u32(v,8) not in selecoes}
    nomes_base=defaultdict(set)
    for pid,row in banco.items():
        for off in (68,129,190,251):
            nome=texto(row,off,61)
            if nome:nomes_base[normalizar(nome)].add(pid)
    ordenados=sorted(nomes_base)
    nomes=banco_nomes(banco,pais)
    fontes={int(t):v for t,v in fontes.items()}
    nomes[2].update(normalizar(j['nome']) for c in fontes.values() for j in c['atletas'])
    saida={'bases_atletas':{},'indices_cadastro':{},'atletas':{},'tecnicos':{},
           'jogos':jogos,'fonte':'{}','federacao':federacao,
           'campo_registro':'indice_na_lista_de_trabalho','numeros_publicados':False}
    times=[]; ignorados=[]; usados=set(); pids_usados=set(); papeis={}
    for c in clubes:
        tid=c['id']
        local=c.get('nome_pes') or f"{c['nome']} ({c['cidade']})"
        sigla=(c.get('sigla') or normalizar(c['nome']).upper()[:3]).ljust(3)
        times.append((tid,local,local,local,c['cidade'],sigla))
        base,aid=bases_atletas[tid]
        saida['bases_atletas'][tid]=(base,aid)
        saida['indices_cadastro'][tid]=indices_cadastro[tid]
        fonte=fontes[tid]
        if fonte.get('tecnico'):
            saida['tecnicos'][local]=[fonte['tecnico']['nome'],fonte['tecnico']['fonte']]
        reais=[]
        nacionalidades={}
        locais=set()
        pids_locais=set()
        for item in fonte['atletas']:
            nome=item['nome']
            chave=normalizar(nome)
            nacionalidade=item.get('pais',pais)
            possiveis=candidatos(nome,nomes_base,ordenados)
            pid=possiveis[0] if len(possiveis)==1 else None
            if (chave in usados or chave in locais or
                (possiveis and (pid is None or pid in vinculados or pid in pids_usados or pid in pids_locais
                                or bits(banco[pid],233,9)!=nacionalidade))):
                ignorados.append((tid,nome,possiveis))
                continue
            pos=bits(banco[pid],434,4) if pid is not None else item.get('posicao')
            reais.append((nome,pos,item['fonte'],pid))
            nacionalidades[nome]=nacionalidade
            locais.add(chave)
            if pid is not None:pids_locais.add(pid)
        # Duas vagas de goleiro mesmo onde a reportagem só identifica atletas de linha.
        reais=sorted(reais,key=lambda t:t[1]!=0)[:23-max(0,2-sum(a[1]==0 for a in reais))]
        alvos=list(POSICOES)
        for _,pos,_,_ in reais:
            if pos in alvos:alvos.remove(pos)
        posicoes=[p for p in alvos if p]
        lista=[]
        for nome,pos,fonte_nome,pid in reais:
            if pos is None:pos=posicoes.pop(0) if posicoes else 5
            lista.append((nome,pos,fonte_nome))
            usados.add(normalizar(nome))
            if pid is not None:pids_usados.add(pid)
        for nome,pos in gerar_dados(tid,[r[1] for r in lista],nomes):
            lista.append((nome,pos,'Preenchimento procedural autorizado'))
        gks=[r for r in lista if r[1]==0]
        linha=[r for r in lista if r[1]!=0]
        lista=[gks[0],*linha[:10],*gks[1:],*linha[10:]]
        check(len(lista)==23 and len(gks)>=2,f'Convocação inválida em {tid}')
        saida['atletas'][local]={i+1:[nome,i+1,'procedural' if nome.endswith(TAG) else 'identificado','',fonte_nome,
                                          int(not nome.endswith(TAG)),pos==0]
                                     for i,(nome,pos,fonte_nome) in enumerate(lista)}
        for i,(nome,pos,_) in enumerate(lista):papeis[base+i]=(tid,nome,pos,nacionalidades.get(nome,pais))
    return times,saida,ignorados,papeis


def perfis(mundo,alvo,editor,papeis,pais):
    original=index(table_dir(mundo)/'Player.bin','Player')
    path=table_dir(alvo)/'Player.bin'
    atual=index(path,'Player')
    protos={}
    for row in original.values():
        if bits(row,233,9)==pais:protos.setdefault(bits(row,434,4),row)
    loader=EditorModules(editor)
    sys.meta_path.insert(0,loader)
    try:
        import playeredit
        for pid,(tid,nome,pos,nacionalidade) in papeis.items():
            if pid not in atual:continue  # perfil uruguaio livre e existente reaproveitado pelo montador
            check(pid not in original and texto(atual[pid],68,61)==nome,'ID de atleta divergente')
            if nome.endswith(TAG):
                row=bytearray(registro(protos[pos],pid,nome,playeredit))
            else:
                row=bytearray(atual[pid])
            set_bits(row,434,4,pos)
            set_bits(row,233,9,nacionalidade)
            set_bits(row,(350,468,318,474,414,456,466,460,464,472,476,478,470)[pos],2,2)
            atual[pid]=bytes(row)
        salvar_tabela(path,atual.values())
    finally:
        sys.meta_path.remove(loader)


def montar_cadastros(mundo,editor,dest,clubes,fontes,*,pais,modelo,bases_atletas,indices_cadastro,
                    federacao,jogos=(),escudos=None,uniformes=True,rotulo='planteles'):
    """Cria um mundo de bancada no destino novo, sem alterar a origem.
    
    escudos é uma pasta com origens.json e os PNGs do subconjunto que tem arte.
    Os relatórios ficam em Conferencia/{rotulo}.csv e Conferencia/cadastros-{rotulo}.json.
    """
    mundo=Path(mundo).resolve(strict=True);editor=Path(editor).resolve(strict=True)
    dest=Path(dest).resolve()
    check(not dest.exists() and dest.is_relative_to(PROJECT/'.work'),'Selecione saída nova em .work')
    times,dados,ignorados,papeis=convocar(mundo,clubes,fontes,pais=pais,bases_atletas=bases_atletas,
                                          indices_cadastro=indices_cadastro,federacao=federacao,jogos=jogos)
    with tempfile.TemporaryDirectory(dir=dest.parent) as t:
        tmp=Path(t)
        ledger=tmp/(rotulo+'.csv')
        resumo=montar(mundo,tmp/'adicao',ledger,clubes=times,dados=dados,modelo=modelo)
        check(not resumo['coincidencias_preservadas'] and set(resumo['campos_por_clube'].values())=={23},'Conciliação dos inscritos divergente')
        alvo=tmp/'resultado';assemble(mundo,tmp/'adicao',alvo)
        perfis(mundo,alvo,editor,papeis,pais)
        db=table_dir(alvo);ids={c[0] for c in times}
        if uniformes:
            rel_uniforme=Path('common/character0/model/character/uniform/team')
            (alvo/rel_uniforme).mkdir(parents=True,exist_ok=True)
            for name in ('UniformParameter.bin','UniColor.bin'):
                shutil.copy2(mundo/rel_uniforme/name,alvo/rel_uniforme/name)
            uniformes_provisorios(alvo,ledger,editor)
        logos=0
        if escudos is not None:
            arte=Path(escudos)
            com_arte={int(k) for k in json.loads((arte/'origens.json').read_text('utf8'))}
            check(com_arte<=ids,'Escudo fora do campo solicitado')
            logos=vincular_escudos(alvo,com_arte,arte)
        jogadores=index(db/'Player.bin','Player')
        elenco=defaultdict(list)
        for a in index(db/'PlayerAssignment.bin','PlayerAssignment').values():
            if u32(a,8) in ids:elenco[u32(a,8)].append(jogadores[u32(a,4)])
        contagens={}
        for tid,lista in elenco.items():
            n=sum(texto(r,68,61).endswith(TAG) for r in lista)
            check(len(lista)==23 and sum(bits(r,434,4)==0 for r in lista)>=2,'Elenco inválido')
            check(all(all(texto(r,o,61)==texto(r,68,61) for o in (129,190,251)) for r in lista if texto(r,68,61).endswith(TAG)),'Tag procedural incompleta')
            contagens[tid]={'reais':23-n,'procedurais':n}
        check(set(elenco)==ids,'Clube sem elenco')
        banco=validate(alvo)
        rel={'por_clube':contagens,'escudos':logos,'homonimos_e_vinculos_preservados':ignorados,
             'cadastrados':len(ids),'reais':sum(x['reais'] for x in contagens.values()),'procedurais':sum(x['procedurais'] for x in contagens.values()),
             'banco':banco['registros'],'montagem':resumo}
        conf=alvo/'Conferencia';conf.mkdir()
        with ledger.open(encoding='utf-8-sig',newline='') as arq:
            linhas=list(csv.DictReader(arq,delimiter=';'))
        for linha in linhas:
            if linha['nome'].endswith(TAG):linha['origem']='procedural (p)'
        with (conf/ledger.name).open('w',encoding='utf-8-sig',newline='') as arq:
            w=csv.DictWriter(arq,fieldnames=linhas[0].keys(),delimiter=';');w.writeheader();w.writerows(linhas)
        (conf/('cadastros-'+rotulo+'.json')).write_text(json.dumps(rel,ensure_ascii=False,indent=1)+'\n','utf8')
        alvo.rename(dest)
    return rel


def publicar_cadastros(candidata,bancada):
    """Instala os cadastros da bancada na portátil, com releitura e rollback."""
    check(candidata.is_relative_to(PROJECT/'.work') or
          (candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2')),
          'Selecione a candidata de desenvolvimento')
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    espelho=candidata/'SiderAddons/modules/fl26world.txt'
    check(espelho.read_bytes()==(mundo/espelho.name).read_bytes(),'Receitas divergentes')
    validate(mundo,bancada)
    conf=candidata/'Conferencia/ordem2'
    arquivos={}
    for p in bancada.rglob('*'):
        if p.is_file():
            r=p.relative_to(bancada)
            arquivos[conf/p.name if r.parts[0]=='Conferencia' else mundo/r]=p.read_bytes()
    arquivos[espelho]=arquivos[mundo/espelho.name]
    return len(gravar(arquivos,{p:p.read_bytes() if p.exists() else None for p in arquivos}))


