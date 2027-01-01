"""Cruza os registros NewLife argentinos com os IDs e inscrições da candidata."""
import argparse
from collections import Counter,defaultdict
import csv
from datetime import date
from hashlib import file_digest
import json
from pathlib import Path
import sys

from abertura import DIR, check, index, salvar_tabela, table_dir, u32
from conmebol.auditar import normalizar, zonas_argentinas

CSV=Path('<newlife-csv>/Comparacao_NewLife_DB_CSV/America_do_Sul/NewLife_jogadores_restantes.csv')
DECISOES=Path('<newlife-csv>/Comparacao_NewLife_DB_CSV_REVISADA/marcacoes/decisoes.csv')


def ler(arq):
    with arq.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f,delimiter=';'))


def cruzar(candidata,origem=CSV):
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    db=table_dir(mundo)
    jogadores=index(db/'Player.bin','Player')
    clubes=index(db/'Team.bin','Team')
    por_nome=defaultdict(set)
    for pid,r in jogadores.items():
        for n in (68,129,190,251):
            nome=normalizar(r[n:n+61].split(b'\0')[0].decode('utf8','replace'))
            if nome:
                por_nome[nome].add(pid)
    vinculos=defaultdict(set)
    for r in index(db/'PlayerAssignment.bin','PlayerAssignment').values():
        vinculos[u32(r,4)].add(u32(r,8))
    dados=json.loads((DIR.parent/'conmebol/argentina2026.json').read_bytes())
    clubes_pr={}
    for liga,zona,times in zonas_argentinas(dados):
        for t in times:
            if t.get('nl'):
                check(t['nl'] not in clubes_pr,'Identificador de clube repetido no PR')
                clubes_pr[t['nl']]=(liga,zona,t['nome'])
    notas={r['source_hash']:r for r in ler(DECISOES) if r['entity']=='player' and r['region']=='South-America'}
    linhas=[r for r in ler(origem) if r['club_id'] in clubes_pr]
    def nome_time(t):
        return clubes[t][368:438].split(b'\0')[0].decode('utf8')
    campos=('liga','zona','clube_pr','club_id_newlife','atleta','nascimento','posicao_newlife','id_newlife','game_id_fonte',
            'candidatos_pelo_nome','ids_sugeridos_conferidos','decisao_anterior','origem_linha','situacao')
    conf=candidata/'Conferencia/ordem2'
    estat=Counter()
    por_clube=Counter(r['club_id'] for r in linhas)
    repetidos=Counter(r['newlife_id'] for r in linhas)
    with (conf/'conciliacao-newlife-argentina.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,delimiter=';')
        writer.writerow(campos)
        for r in linhas:
            ids=por_nome[normalizar(r['name'])]
            nota=notas.get(r['_source_hash'],{})
            sugeridos={int(i) for i in (*r['_candidate_DB_IDs'].split('|'),r['game_id'],nota.get('target_ID','')) if i.isdigit()}
            def ficha(i):
                if i not in jogadores:
                    return f'{i} ausente'
                nome=jogadores[i][68:129].split(b'\0')[0].decode('utf8')
                times=', '.join(f'{t} {nome_time(t)}' for t in sorted(vinculos[i]))
                return f'{i} {nome} [{times}]'
            estado='nome único no banco' if len(ids)==1 else ('homônimos no banco' if ids else 'sem nome idêntico no banco')
            estat[estado]+=1
            writer.writerow([*clubes_pr[r['club_id']],r['club_id'],r['name'],r['birth_date'],r['Registered Position'],
                             r['newlife_id'],r['game_id'],' | '.join(map(ficha,sorted(ids))),
                             ' | '.join(map(ficha,sorted(sugeridos))),nota.get('action',''),r['_source_hash'],estado])
    with origem.open('rb') as f:
        hash_csv=file_digest(f,'sha256').hexdigest()
    rel={'fonte':str(origem),'sha256_fonte':hash_csv,'clubes_com_chave_no_pr':len(clubes_pr),
         'clubes_com_registros':len(por_clube),'registros':len(linhas),'atletas_unicos_pelo_id_da_origem':len(repetidos),
         'repetidos_na_origem':{i:n for i,n in repetidos.items() if n>1},'situacoes':dict(estat),
         'criterio':'Cada linha conserva a data, a posição, o clube da fonte, sugestões de ID e os nomes e vínculos lidos do banco. Uma igualdade nominal ou um ID histórico exige confirmação de identidade e de filiação por edição.',
         'por_clube':{i:{'liga':l,'zona':z,'nome':n,'registros':por_clube[i]} for i,(l,z,n) in clubes_pr.items()}}
    (conf/'conciliacao-newlife-argentina.json').write_text(json.dumps(rel,ensure_ascii=False,indent=2)+'\n','utf8')
    return {k:rel[k] for k in ('clubes_com_chave_no_pr','clubes_com_registros','registros','situacoes')}


def perfis_formosa(candidata):
    from san_martin import CLUBE
    sys.path.insert(0,str(DIR.parents[1]/'framework'))
    from editor_modules import EditorModules
    loader=EditorModules(candidata/'FL26 Mod Studio/FL26ModStudio.exe')
    sys.meta_path.insert(0,loader)
    try:
        import playeredit
    finally:
        sys.meta_path.remove(loader)
    conf=candidata/'Conferencia/ordem2'
    ficha=json.loads((DIR/'formosa/perfis.json').read_bytes())
    dados={normalizar(n):v for n,v in ficha['jogadores'].items()}
    entradas=[r for r in ler(CSV) if r['club_id']=='99897']
    recusas={n['source_hash'] for n in ler(DECISOES) if n['action']=='NAO_IMPORTAR'}
    referencia=date(2027,1,1)
    opcoes={}
    for r in entradas:
        k=normalizar(r['name'])
        if k=='blasfinardiniz':
            k='blasfinardi'
        if r['_source_hash'] not in recusas and k in dados and dados[k]['nascimento']==r['birth_date']:
            check(k not in opcoes,'Dois perfis NewLife para o mesmo atleta confirmado')
            opcoes[k]=r
    db=table_dir(candidata/'SiderAddons/livecpk/_FL26Brasil')
    arq=db/'Player.bin'
    jogadores=index(arq,'Player')
    inscritos={u32(a,4) for a in index(db/'PlayerAssignment.bin','PlayerAssignment').values() if u32(a,8)==77900}
    alterados=[]
    for local in ler(conf/'elenco-formosa.csv'):
        pid=int(local['player_id'])
        check(local['clube']==CLUBE and pid in inscritos,'Atleta fora da inscrição do San Martín')
        if 'provisório' not in local['origem']:
            continue
        antes=jogadores[pid]
        k=normalizar(local['nome'])
        if k not in dados:
            continue
        check(normalizar(antes[68:129].split(b'\0')[0].decode())==k,'Nome divergente no Team ID 77900')
        info=dados[k]
        nasc=date.fromisoformat(info['nascimento'])
        values={'Age':str(referencia.year-nasc.year-((referencia.month,referencia.day)<(nasc.month,nasc.day))),
                'Registered Position':info['posicao']}
        if info['altura']:
            values['Height (cm)']=str(info['altura'])
        nl=opcoes.get(k)
        if nl:
            # O boletim da AFA e a posição no CSV prevalecem sobre a descrição divergente do agregador.
            values={**{k:v for k,v in nl.items() if k in playeredit.FIELDS and v},**values,
                    'Registered Position':nl['Registered Position']}
        registro=bytearray(antes)
        for campo,valor in values.items():
            playeredit.setf(registro,campo,playeredit.parse(campo,valor))
        playeredit.natural(registro,antes,values)
        check(u32(registro,8)==pid and registro[68:]==antes[68:],'Identidade modificada')
        jogadores[pid]=bytes(registro)
        alterados.append({'player_id':pid,'nome':local['nome'],'nascimento':nasc.isoformat(),
                          'newlife_id':nl['newlife_id'] if nl else None,'campos':len(values)})
    check(len(alterados)>=15 and sum(bool(r['newlife_id']) for r in alterados)==5,'Escopo de conciliação divergente')
    from tempfile import TemporaryDirectory
    with TemporaryDirectory(dir=arq.parent) as tmp:
        prova=Path(tmp)/arq.name
        prova.write_bytes(arq.read_bytes()[:8])
        salvar_tabela(prova,jogadores.values())
        check(index(prova,'Player')==jogadores,'Releitura do Player.bin divergente')
        prova.replace(arq)
    (conf/'perfis-formosa.json').write_text(json.dumps({'edicao':str(referencia),'fonte':ficha['fonte'],
      'atletas':alterados},ensure_ascii=False,indent=1)+'\n','utf8')
    return len(alterados)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('candidata',type=Path)
    p.add_argument('--perfis-formosa',action='store_true')
    args=p.parse_args()
    candidata=args.candidata.resolve(strict=True)
    check(candidata.name.startswith('Ordem 2') or candidata.is_relative_to(DIR.parents[1]/'.work'),
          'Selecione uma candidata de desenvolvimento')
    if args.perfis_formosa:
        print(perfis_formosa(candidata))
    print(cruzar(candidata))
