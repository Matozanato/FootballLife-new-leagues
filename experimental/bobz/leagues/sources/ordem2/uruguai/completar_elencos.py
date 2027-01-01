"""Concilia os plantéis 1A da AUF e completa as vagas físicas com a tag (p)."""
import argparse
from collections import Counter, defaultdict
import csv
import io
import json
from pathlib import Path
import re
import struct
import sys
from tempfile import TemporaryDirectory

DIR = Path(__file__).resolve().parent
sys.path[:0] = [str(DIR.parent), str(DIR.parents[1]), str(DIR.parents[1] / 'piramides')]
from abertura import PROJECT, check, cid, index, salvar_tabela, table_dir, u32
from bezinha.montar import bits, fixed, normalizar, texto
from caliente_publicar import gravar
from procedurais import POSICOES, TAG, banco_nomes, gerar_dados, registro

PAIS = 152


def completar(candidata):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),
          'Use a candidata portátil de desenvolvimento')
    sider=candidata/'SiderAddons'
    mundo=sider/'livecpk/_FL26Brasil'
    db=table_dir(mundo)
    conf=candidata/'Conferencia/ordem2'
    check(not (conf/'cadastros-uruguai-auf.json').exists(),'Complemento AUF já aplicado')
    jogadores=index(db/'Player.bin','Player')
    vinculos=index(db/'PlayerAssignment.bin','PlayerAssignment')
    anterior=len(jogadores)
    equipes=sorted({u32(r,0) for r in index(db/'CompetitionEntry.bin','CompetitionEntry').values()
                    if cid(r,8,11) in (234,235,818,819)})
    campos=defaultdict(list)
    for aid, r in vinculos.items():
        if u32(r,8) in equipes:
            campos[u32(r,8)].append(aid)
    confere_atletas=Counter(u32(v,4) for v in vinculos.values())
    donos=defaultdict(set)
    for tid in equipes:
        for registro_ in campos[tid]:
            donos[u32(vinculos[registro_],4)].add(tid)
    check(set(equipes)==set(campos) and all(len(t)==1 for t in donos.values()),'Vínculo AUF incompleto ou duplicado')
    nomes=banco_nomes(jogadores,PAIS)
    fonte={}
    for arq in ('primera_c_2026.json','divisional_d_2026.json'):
        fonte.update({r['id']:(r['fonte_plantel'],r['jogadores']) for r in
                     json.loads((DIR/arq).read_bytes())['clubes']})
    fonte[1262]=('https://auf.org.uy/historico-planteles/81/13/',
                 [{'nome':'Juan Bianchi','posicao':'Golero','nascimento':'2006-02-15','idade':20,'jogos':0,'minutos':0}])

    modelos=defaultdict(list)
    for r in jogadores.values():
        if bits(r,233,9)==PAIS and not texto(r,68,61).endswith(TAG):
            modelos[bits(r,434,4)].append(r)
    check(set(POSICOES)<=modelos.keys(),'Posição sem modelo uruguaio')
    sys.path.insert(0,str(PROJECT/'framework'))
    from editor_modules import EditorModules
    editor=EditorModules(candidata/'FL26 Mod Studio/FL26ModStudio.exe')
    sys.meta_path.insert(0,editor)
    try:
        import playeredit
    finally:
        sys.meta_path.remove(editor)

    ids=(i for i in range(244000,245000) if i not in jogadores and i not in vinculos and i not in confere_atletas)
    entradas, alteradas, inclusoes = {}, {}, {}
    for tid in equipes:
        campo=campos[tid]
        posicoes=[bits(jogadores[u32(vinculos[i],4)],434,4) for i in campo]
        if len(campo)>=23 and posicoes.count(0)>=2:
            continue
        ordens={(u32(vinculos[i],12)>>10)&63 for i in campo}
        camisas={(u32(vinculos[i],12)&1023)+1 for i in campo}
        alteradas[tid]=len(campo)

        def adicionar(nome, pos, atleta=None, url=None):
            pid=next(ids)
            modelos_pos=modelos[pos]
            modelo=modelos_pos[pid%len(modelos_pos)]
            if atleta:
                row=bytearray(modelo)
                struct.pack_into('<I',row,8,pid)
                for off in (68,129,190,251):
                    fixed(row,off,61,nome.encode())
                if idade:=atleta.get('idade'):
                    playeredit.setf(row,'Age',idade)
                jogadores[pid]=bytes(row)
                nomes[2].add(normalizar(nome))
                inclusoes[pid]={'clube':tid,'nome':nome,'fonte':url,'posicao_publicada':atleta.get('posicao'),
                                'nascimento':atleta.get('nascimento')}
            else:
                jogadores[pid]=registro(modelo,pid,nome,playeredit)
            ordem=next(n for n in range(45) if n not in ordens)
            camisa=next(n for n in range(1,100) if n not in camisas)
            ordens.add(ordem)
            camisas.add(camisa)
            vinculos[pid]=struct.pack('<4I',pid,pid,tid,(ordem<<10)|(camisa-1))
            campo.append(pid)
            posicoes.append(pos)

        url, lista=fonte.get(tid,('',[]))
        for a in sorted(lista,key=lambda r:(r.get('posicao')=='Golero',r['jogos'],r['minutos']),reverse=True):
            nome=a['nome']
            if len(nome.split())<2 or any(len(p.strip('.'))<2 or p.endswith('.') for p in nome.split()) or \
                len(nome.encode())>=61 or normalizar(nome) in nomes[2]:
                continue
            pos=a.get('posicao')
            if pos=='Golero' and posicoes.count(0)<2:
                adicionar(nome,0,a,url)
            elif len(campo)<23:
                atual, alvo=Counter(posicoes),Counter(POSICOES)
                posicao=0 if pos=='Golero' else 12 if pos=='Delantero' else min(range(1,13),key=lambda p:(atual[p]/alvo[p],p))
                adicionar(nome,posicao,a,url)
        for nome,pos in gerar_dados(tid,posicoes,nomes):
            adicionar(nome,pos)
        check(len(campo)>=23 and posicoes.count(0)>=2,'Elenco AUF sem cobertura mínima')
        entradas[tid]=[(u32(vinculos[i],4),texto(jogadores[u32(vinculos[i],4)],68,61)) for i in campo]
    buf=io.StringIO(newline='')
    w=csv.writer(buf,delimiter=';')
    w.writerow(('team_id','player_id','nome'))
    linhas=[(tid,pid,nome) for tid,rs in entradas.items() for pid,nome in rs]
    w.writerows(linhas)
    n=sum(nome.endswith(TAG) for _,_,nome in linhas)
    rel={'cadastrados':len(alteradas),'originais':sum(alteradas.values()),'reais':len(linhas)-n,'procedurais':n,
         'n_incluidos':len(jogadores)-anterior,'identidades_incluidas':inclusoes,
         'tamanhos':{i:len(v) for i,v in entradas.items()},'corte':'2026-11-27',
         'limites':['Os nomes oficiais são registros da 1A de 2026. A continuidade até a abertura é projetada.',
                    'A posição, a camisa e os atributos são propostos quando a AUF não os confirma.']}

    cfg=(sider/'modules/fl26world.txt',mundo/'fl26world.txt')
    raw=cfg[0].read_bytes()
    check(raw==cfg[1].read_bytes(),'Receitas anteriores divergentes')
    raw,q=re.subn(rb'(?m)^(game fl27 teams=\d+ players=)(\d+)(?=\r?$)',
                  lambda m:m[1]+str(max(int(m[2]),len(jogadores))).encode(),raw)
    check(q==1,'Cabeçalho ausente')
    dados=dict.fromkeys(cfg,raw)
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/primera-auf') as tmp:
        for tab,rows in (('Player',jogadores),('PlayerAssignment',vinculos)):
            path=db/(tab+'.bin')
            p=Path(tmp)/path.name
            p.write_bytes(path.read_bytes())
            salvar_tabela(p,[rows[i] for i in sorted(rows)])
            check(index(p,tab)==rows,'Releitura de '+tab+' divergente')
            dados[path]=p.read_bytes()
    dados[conf/'clubes-uruguai-auf.csv']=buf.getvalue().encode('utf-8-sig')
    dados[conf/'cadastros-uruguai-auf.json']=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados})
    return {k:rel[k] for k in ('cadastrados','originais','reais','procedurais','n_incluidos')}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidata',type=Path)
    print(completar(parser.parse_args().candidata.resolve(strict=True)))
