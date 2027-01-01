"""Cria a extensão aditiva dos clubes paulistas em uma nova bancada."""
import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import re
import struct
import sys
import tempfile
import unicodedata
import zlib

DIR=Path(__file__).resolve().parent
sys.path.insert(0,str(DIR.parent))
from expandir import BASE, DATABASE, KEYS, RECIPE, check, cid, index, table_dir, u32
from selecoes_candidatas import bits, fixed, set_bits

CLUBES=json.loads((DIR/'clubes.json').read_text('utf8'))
DADOS=json.loads((DIR/'sumulas_2026.json').read_text('utf8'))
REBAIXADOS_A4=[
    [77722,'AEA - Araçatuba','AE Araçatuba','Associação Esportiva Araçatuba','Araçatuba','AEA'],
    [77723,'Nacional','Nacional-SP','Nacional Atlético Clube','São Paulo','NAC'],
]
TABELAS=('Coach','Team','Player','PlayerAssignment','Tactics','TacticsFormation')
MODELO=76994


def normalizar(nome):
    return ''.join(c for c in unicodedata.normalize('NFKD',nome.casefold()) if c.isalnum())


def texto(r,ini,tam):
    return r[ini:ini+tam].split(b'\0')[0].decode('utf8','replace')


def validar_tabela(jogos=None):
    jogos=DADOS['jogos'] if jogos is None else jogos
    ids={c[1]:c[0] for c in CLUBES}
    grupos=[{c[0] for c in CLUBES[i:i+6]} for i in range(0,24,6)]
    check(len(jogos)==150 and [j[0] for j in jogos]==list(range(1,151)),'Súmulas ausentes ou duplicadas')
    por_rodada=defaultdict(list)
    for _,rodada,data,casa,fora,_ in jogos:
        check(data.startswith('2026-') and casa!=fora,'Partida inválida')
        por_rodada[rodada].append((ids[casa],ids[fora]))
    check([len(por_rodada[i]) for i in range(1,19)]==[12]*10+[8]*2+[4]*2+[2]*2+[1]*2,'Distribuição das rodadas incorreta')
    confrontos=[]
    for rodada in range(1,11):
        jogos_dia=por_rodada[rodada]
        check(len({t for jogo in jogos_dia for t in jogo})==24,'Clube duplicado na rodada')
        confrontos.extend(jogos_dia)
    check(set(confrontos)=={(a,b) for grupo in grupos for a in grupo for b in grupo if a!=b},
          'Os dois mandos de cada confronto nos grupos devem existir')
    for ida in (11,13,15,17):
        check(set(por_rodada[ida])=={(b,a) for a,b in por_rodada[ida+1]},'Chaves da volta divergentes')
    return por_rodada


def escrever_bin(db,destino,tabela,origem,novos):
    chave=KEYS[tabela]
    chaves=[chave(r) for r in novos]
    check(len(set(chaves))==len(chaves) and not origem.keys() & set(chaves),
          f'Chave já ocupada em {tabela}')
    piso=min(chaves,default=max(origem)+1)
    antigos=list(origem.values())
    corte=next((i for i,r in enumerate(antigos) if chave(r)>=piso),len(antigos))
    # A base legada tem trechos de formação fora de ordem. Preserve todos os prefixos originais.
    cauda=antigos[corte:]
    check(all(chave(a)<chave(b) for a,b in zip(cauda,cauda[1:])),
          f'Faixa de inserção atravessa registros legados fora de ordem em {tabela}')
    raw=b''.join([*antigos[:corte],*sorted([*cauda,*novos],key=chave)])
    header=(db/(tabela+'.bin')).read_bytes()[:8]
    if header[3:8]==b'WESYS':
        packed=zlib.compress(raw)
        raw=header+struct.pack('<II',len(packed),len(raw))+packed
    (destino/(tabela+'.bin')).write_bytes(raw)


def candidatos(nome,nomes,ordenados):
    chave=normalizar(nome)
    ids=set(nomes.get(chave,()))
    # A coluna da súmula corta nomes longos em 33 caracteres.
    if len(nome)>=32:
        pos=bisect_left(ordenados,chave)
        while pos<len(ordenados) and ordenados[pos].startswith(chave):
            ids.update(nomes[ordenados[pos]])
            pos+=1
    return sorted(ids)


def montar(base,destino_novo,relatorio,*,clubes=CLUBES,dados=DADOS,modelo=MODELO):
    base,destino_novo,relatorio=map(Path,(base,destino_novo,relatorio))
    check(not destino_novo.exists() and not relatorio.exists() and not relatorio.with_suffix('.json').exists(),
          'O destino da extensão e os dois relatórios devem ser novos')
    if dados is DADOS:
        validar_tabela()
    db=table_dir(base)
    tab={n:index(db/(n+'.bin'),n) for n in TABELAS}
    ativos=tab['Team']
    if modelo==MODELO:
        a4=[u32(r,0) for r in index(db/'CompetitionEntry.bin','CompetitionEntry').values() if cid(r,8,11)==814]
        check(len(a4)==16 and {76769,76994}<=set(a4),'A4 de referência divergente')
    pais=bits(ativos[modelo],562,9)
    federacao=dados.get('federacao','FPF')
    check({c[1] for c in clubes}==set(dados['atletas']),'Identidade de clube sem súmula')
    cores={i&16383 for i in ativos}
    nomes_clubes={normalizar(texto(r,368,70)) for r in ativos.values() if bits(r,562,9)==pais}
    nomes=defaultdict(list)
    for pid,r in tab['Player'].items():
        for nome in {texto(r,inicio,61) for inicio in (68,129,190,251)}:
            if nome:
                nomes[normalizar(nome)].append(pid)
    ordenados=sorted(nomes)
    vinculados=defaultdict(set)
    for r in tab['PlayerAssignment'].values():
        vinculados[u32(r,4)].add(u32(r,8))
    selecoes={i for i,r in ativos.items() if r[83]&128}
    do_modelo=[r for r in tab['PlayerAssignment'].values() if u32(r,8)==modelo]
    protos=defaultdict(list)
    for a in do_modelo:
        p=tab['Player'][u32(a,4)]
        protos[bits(p,434,4)].append(p)
    taticas=[r for r in tab['Tactics'].values() if u32(r,4)==modelo]
    formacoes={u32(t,0):sorted((r for r in tab['TacticsFormation'].values() if u32(r,0)==u32(t,0)),key=lambda r:r[10]) for t in taticas}
    check(len(taticas)==2 and all(len(f)==33 for f in formacoes.values()),'Referência tática inesperada')
    posicoes=[u32(r,4) for r in formacoes[u32(taticas[0],0)][:11]]
    base_time=ativos[modelo]
    base_tecnico=tab['Coach'][u32(base_time,0)]
    novos=defaultdict(list)
    registro,existentes,ignorados,tecnicos=[],[],[],[]
    ids_selecionados=set()
    nomes_selecionados=set()
    for tid,rotulo,curto,longa,cidade,sigla in clubes:
        if tid in (76769,76994):
            check(texto(ativos[tid],368,70)==curto,'Clube pré-existente com nome inesperado')
            existentes.append(tid)
            continue
        check(not ({normalizar(curto),normalizar(longa),normalizar(rotulo)} & nomes_clubes),
              f'Clube com nome já existente: {curto}')
        check((tid&16383) not in cores,f'TeamColor ocupado: {tid}')
        cores.add(tid&16383)
        numero=dados.get('indices_cadastro',{}).get(tid,tid-77700)
        base_pid,base_aid=dados.get('bases_atletas',{}).get(tid,(245000+45*numero,230000+45*numero))
        tecnico_id=275000+numero
        time=bytearray(base_time)
        struct.pack_into('<I',time,0,tecnico_id)
        struct.pack_into('<I',time,8,tid)
        fixed(time,368,70,curto.encode())
        time[882:885]=sigla.encode('ascii')
        novos['Team'].append(time)
        tec,jogo_tec=dados['tecnicos'].get(rotulo,[f'Técnico {sigla}',None])
        tecnico=bytearray(base_tecnico)
        struct.pack_into('<I',tecnico,0,tecnico_id)
        for ini in (8,54):
            fixed(tecnico,ini,46,tec.encode())
        novos['Coach'].append(tecnico)
        tecnicos.append([tid,tec,jogo_tec])
        for n,t in enumerate(taticas):
            tactic=48000+2*numero+n
            novos['Tactics'].append(struct.pack('<II',tactic,tid)+t[8:])
            novos['TacticsFormation'].extend(struct.pack('<I',tactic)+r[4:] for r in formacoes[u32(t,0)])
        lista=[]
        por_nome=set()
        for indice,(reg,info) in enumerate(dados['atletas'][rotulo].items()):
            nome,camisa,tipo,contrato,jogo,aparicoes,jogo_gk=info
            chave=normalizar(nome)
            if chave in por_nome:
                continue
            por_nome.add(chave)
            possiveis=candidatos(nome,nomes,ordenados)
            pid=None
            if possiveis:
                if (len(possiveis)==1 and not (vinculados[possiveis[0]]-selecoes)
                        and bits(tab['Player'][possiveis[0]],233,9)==pais and possiveis[0] not in ids_selecionados):
                    pid=possiveis[0]
                else:
                    ignorados.append([tid,reg,nome,jogo,[(p,sorted(vinculados[p])) for p in possiveis]])
                    continue
            if chave in nomes_selecionados:
                ignorados.append([tid,reg,nome,jogo,'nome já relacionado na edição'])
                continue
            lista.append((indice,reg,info,pid))
        check(len(lista)>=11 and len(dados['atletas'][rotulo])<=45,f'{curto}: atletas insuficientes ou faixa excedida')
        # Manter um titular com camisa 1 observada. Em sua ausência, usar a 12 como inferência de posição.
        gk=next((a for a in lista if a[2][6]),None) or next((a for a in lista if a[2][1]==12),None)
        check(gk,f'Nenhuma referência para goleiro em {curto}')
        lista.remove(gk)
        elenco=[gk,*lista[:22]]
        camisas=set()
        for ordem,(indice,reg,info,pid) in enumerate(elenco):
            nome,camisa,tipo,contrato,jogo,aparicoes,jogo_gk=info
            original=camisa if dados.get('numeros_publicados',True) else None
            if camisa in camisas:
                camisa=next(i for i in range(1,100) if i not in camisas and i not in {a[2][1] for a in elenco[ordem+1:]})
            camisas.add(camisa)
            pos=posicoes[ordem%11]
            if ordem==0 or (ordem>10 and jogo_gk):
                pos=0
            elif ordem>10 and pos==0:
                pos=5
            origem='PESDB' if pid is not None else f'{federacao} com perfil provisório'
            if pid is None:
                pid=base_pid+indice
                prot=protos.get(pos) or protos[5]
                player=bytearray(prot[indice%len(prot)])
                struct.pack_into('<I',player,8,pid)
                set_bits(player,434,4,pos)
                set_bits(player,(350,468,318,474,414,456,466,460,464,472,476,478,470)[pos],2,2)
                set_bits(player,408,6,5)
                set_bits(player,233,9,pais)
                for ini in (68,129,190,251):
                    fixed(player,ini,61,nome.encode())
                novos['Player'].append(player)
            nomes_selecionados.add(normalizar(nome))
            ids_selecionados.add(pid)
            aid=base_aid+indice
            flags=(int(ordem==4)<<21) | (31<<16 if ordem==9 else 0)
            novos['PlayerAssignment'].append(struct.pack('<IIII',aid,pid,tid,flags|(ordem<<10)|(camisa-1)))
            registro.append([tid,curto,pid,nome,reg,camisa,original,tipo,contrato,jogo,dados['fonte'].format(jogo),origem])
    resumo={'clubes_criados':len(novos['Team']),'clubes_preservados':existentes,
            'atletas_inscritos':len(registro),'jogadores_criados':len(novos['Player']),
            'campos_por_clube':dict(Counter(r[0] for r in registro)),
            'tecnicos_com_sumula':tecnicos,'coincidencias_preservadas':ignorados,'jogos_oficiais':len(dados['jogos'])}
    destino_novo.parent.mkdir(parents=True,exist_ok=True)
    relatorio.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destino_novo.parent) as tmp:
        raiz=Path(tmp)/'extensao'
        dbout=raiz/DATABASE
        dbout.mkdir(parents=True)
        for nome in TABELAS:
            escrever_bin(db,dbout,nome,tab[nome],novos[nome])
        receita=(base/RECIPE).read_bytes()
        def ampliar(m):
            nt,np=map(int,m.groups())
            return f"game fl27 teams={max(nt,len(tab['Team'])+len(novos['Team']))} players={max(np,len(tab['Player'])+len(novos['Player']))}".encode()
        receita,n=re.subn(rb'(?m)^game fl27 teams=(\d+) players=(\d+)(?=\r?$)',ampliar,receita)
        check(n==1,'Cabeçalho de capacidade ausente')
        (raiz/RECIPE).write_bytes(receita)
        with relatorio.open('x',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f,delimiter=';')
            w.writerow(['team_id','clube','player_id','nome',dados.get('campo_registro','registro_fpf'),'camisa_banco','camisa_sumula','titular_reserva','pro_amador','sumula','fonte','origem'])
            w.writerows(registro)
        relatorio.with_suffix('.json').write_text(json.dumps(resumo,ensure_ascii=False,indent=2),'utf8')
        raiz.rename(destino_novo)
    return resumo


def montar_rebaixados(base,destino_novo,relatorio):
    dados=json.loads((DIR/'rebaixados_a4_2026.json').read_text('utf8'))
    check(len(dados['jogos'])==1 and dados['jogos'][0][:5]==
          [86,11,'2026-03-18','AEA - Araçatuba','Nacional'],'Súmula da A4 inesperada')
    # O técnico do Araçatuba em março assumiu o Riopretano na edição seguinte da Bezinha.
    # A candidata já preserva esse vínculo mais recente.
    dados['tecnicos'].pop('AEA - Araçatuba')
    return montar(base,destino_novo,relatorio,clubes=REBAIXADOS_A4,dados=dados)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base',type=Path,default=BASE)
    p.add_argument('destino',type=Path)
    p.add_argument('relatorio',type=Path)
    args=p.parse_args()
    r=montar(args.base,args.destino,args.relatorio)
    print({k:r[k] for k in ('clubes_criados','atletas_inscritos','jogadores_criados','jogos_oficiais')})
