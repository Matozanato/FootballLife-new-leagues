"""Completa as inscrições dos clubes ANFA no banco de desenvolvimento."""
from collections import Counter, defaultdict
import csv
import io
import json
import re
import struct
import sys

from abertura import PROJECT, check, index, salvar_tabela, table_dir, u32
from bezinha.montar import bits, fixed, normalizar, texto
from chile_anfa import EDICAO
from procedurais import TAG, banco_nomes, gerar_dados, registro

NEWLIFE=PROJECT.drive+'/brand/Comparacao_NewLife_DB_CSV/America_do_Sul/NewLife_jogadores_restantes.csv'
ATLETAS={
    75047:('Mauro Heredia',7,144,24,557614,'2002-05-07',
           'https://tribuna.com/es/clubs/cabrero/squad/',
           'https://www.transfermarkt.com/deportes-iberia_comunal-cabrero/index/spielbericht/4328056'),
    75050:('Bastián Bravo',1,147,23,733151,'2003-07-14',
           'https://www.transfermarkt.co/bastian-bravo/rueckennummern/spieler/1122986',
           'https://www.sofascore.com/football/team/cd-imperial-unido/521663'),
}


def completar(candidata,palco):
    db=table_dir(palco)
    p=index(db/'Player.bin','Player');a=index(db/'PlayerAssignment.bin','PlayerAssignment')
    clubes={int(i):nome for i,nome in EDICAO['clubes'].items()}
    campos=defaultdict(list)
    frequencia=Counter(u32(r,4) for r in a.values())
    for r in a.values():
        if u32(r,8) in clubes:
            check(frequencia[u32(r,4)]==1,'Atleta ANFA já inscrito em outro clube')
            campos[u32(r,8)].append(r)
    check(set(campos)==set(clubes),'Clube ANFA sem elenco')
    originais=sum(map(len,campos.values()))
    nomes=banco_nomes(p,147)
    modelos=defaultdict(list)
    for rows in campos.values():
        for r in rows:
            jogador=p[u32(r,4)]
            if bits(jogador,233,9)==147 and not texto(jogador,68,61).endswith(TAG):
                modelos[bits(jogador,434,4)].append(jogador)
    faltantes=set(range(13))-modelos.keys()
    for jogador in p.values():
        pos=bits(jogador,434,4)
        if pos in faltantes and bits(jogador,233,9)==147 and not texto(jogador,68,61).endswith(TAG):
            modelos[pos].append(jogador)
    for nome,*_ in ATLETAS.values():
        k=normalizar(nome)
        check(k not in nomes[2],'Novo nome ANFA já consta do banco')
        nomes[2].add(k)
    sys.path.insert(0,str(PROJECT/'framework'))
    from editor_modules import EditorModules
    loader=EditorModules(candidata/'FL26 Mod Studio/FL26ModStudio.exe');sys.meta_path.insert(0,loader)
    try:import playeredit
    finally:sys.meta_path.remove(loader)
    faixa=(i for i in range(243000,244000) if i not in p and i not in a)
    inclusoes={}
    for tid in sorted(clubes):
        rows=campos[tid]
        posicoes=[bits(p[u32(r,4)],434,4) for r in rows]
        ordens={(u32(r,12)>>10)&63 for r in rows}
        camisas={(u32(r,12)&1023)+1 for r in rows}

        def adicionar(nome,pos,atleta=None):
            pid=next(faixa)
            modelos_pos=modelos[pos]
            check(modelos_pos,'Não há referência para a posição ANFA')
            modelo=modelos_pos[pid%len(modelos_pos)]
            if atleta:
                _,_,pais,idade,nl,nasc,*fontes=atleta
                row=bytearray(modelo);struct.pack_into('<I',row,8,pid)
                for off in (68,129,190,251):fixed(row,off,61,nome.encode())
                playeredit.setf(row,'Nationality',pais)
                playeredit.setf(row,'Age',idade)
                inclusoes[pid]={'newlife_id':nl,'nascimento':nasc,'fontes':fontes,'team_id':tid,'nome':nome}
                p[pid]=bytes(row)
            else:
                p[pid]=registro(modelo,pid,nome,playeredit)
            ordem=next(i for i in range(45) if i not in ordens)
            camisa=next(i for i in range(1,100) if i not in camisas)
            ordens.add(ordem);camisas.add(camisa);posicoes.append(pos)
            a[pid]=struct.pack('<4I',pid,pid,tid,(ordem<<10)|(camisa-1))
            rows.append(a[pid])

        if tid in ATLETAS:
            atleta=ATLETAS[tid];adicionar(*atleta[:2],atleta)
        for nome,pos in gerar_dados(tid,posicoes,nomes):
            adicionar(nome,pos)
        check(len(rows)==23 and posicoes.count(0)>=2,'Elenco ANFA sem a cobertura mínima')
    for tab,rows in (('Player',p),('PlayerAssignment',a)):
        path=db/(tab+'.bin');salvar_tabela(path,[rows[i] for i in sorted(rows)])
        check(index(path,tab)==rows,'Releitura de '+tab+' divergente')
    receita=palco/'fl26world.txt'
    cab,q=re.subn(rb'(?m)^(game fl27 teams=\d+ players=)(\d+)(?=\r?$)',
                  lambda m:m[1]+str(max(int(m[2]),len(p))).encode(),receita.read_bytes())
    check(q==1,'Cabeçalho ausente');receita.write_bytes(cab)
    buf=io.StringIO(newline='');csvout=csv.writer(buf,delimiter=';')
    csvout.writerow(('team_id','player_id','nome'))
    grupos=Counter()
    for tid,rows in sorted(campos.items()):
        for r in rows:
            pid=u32(r,4);nome=texto(p[pid],68,61)
            csvout.writerow((tid,pid,nome));grupos['procedurais' if nome.endswith(TAG) else 'reais']+=1
    (palco/'clubes-chile-anfa.csv').write_bytes(buf.getvalue().encode('utf-8-sig'))
    rel={'cadastrados':len(campos),'originais':originais,**grupos,'identidades_incluidas':inclusoes,
         'fonte_de_conciliacao':NEWLIFE,'corte':'2026-11-27',
         'abertura':'Conserva inscrições existentes e usa continuidade projetada para as novas afiliações corroboradas.'}
    (palco/'cadastros-chile-anfa.json').write_text(json.dumps(rel,ensure_ascii=False,indent=2)+'\n','utf8')
    return rel
