"""Integra lotes departamentais que classificam pela tabela."""
import argparse
from collections import defaultdict
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import shutil
import struct
import subprocess
from tempfile import TemporaryDirectory

from abertura import PROJECT, check, cid, index, table_dir, u32, validate
from bezinha.montar import bits, fixed, normalizar, texto
from cadastros_piramides import montar_cadastros
from caliente_integrar import DIR, ZIG, dia
from caliente_publicar import conferir, gravar, testar as ler_blocos
from copa_peru_carreira import testar as testar_rotas, testar_leitor
from copa_peru_amazonas_2026 import AMAZONAS, HUAMBO, LAMUD, LUYA, MENDOZA, SAN_NICOLAS, UTCUBAMBA
from copa_peru_ancash_2026 import edicao as ancash
from copa_peru_apurimac_2026 import APURIMAC
from copa_peru_arequipa_2026 import AREQUIPA
from copa_peru_bagua_2026 import BAGUA, COPALLIN
from copa_peru_bongara_2026 import BONGARA, FICHA_JAZAN, FLORIDA, JAZAN, MUN, PLANTEL_JAZAN
from copa_peru_cajamarca_2026 import CAJAMARCA
from copa_peru_callao_2026 import CALLAO, LA_PERLA
from copa_peru_chachapoyas_2026 import CHACHAPOYAS
from copa_peru_cusco_2026 import edicao as cusco
from copa_peru_ica_2026 import ICA
from copa_peru_junin_2026 import edicao as junin
from copa_peru_huancavelica_2026 import HUANCAVELICA
from copa_peru_huanuco_2026 import HUANUCO, provincial as huanuco_provincial
from copa_peru_pasco_2026 import PASCO
from copa_peru_piura_2026 import edicao as piura
from copa_peru_puno_2026 import edicao as puno
from copa_peru_libertad_2026 import LIBERTAD
from copa_peru_lima_2026 import LIMA
from copa_peru_lambayeque_2026 import edicao as lambayeque
from copa_peru_nasca_2026 import edicao as nasca
from copa_peru_loreto_2026 import LORETO
from copa_peru_san_martin_2026 import SAN_MARTIN
from copa_peru_tumbes_2026 import TUMBES
from copa_peru_ucayali_2026 import UCAYALI
from copa_peru_clubes import IDS
from copa_peru_departamentos import publicar
from pacena import empacotar
from procedurais import TAG

BRREG_FIXED_HOME=0x1000
BRREG_FINAL_FEED=0x40000
BRREG_FINAL_WILDCARD=0x80000
BRREG_OPTIONAL_GROUP=0x400000
BRGRID_TRIANGULAR=0x500|3

LIB, HUR, MAR, ENE = IDS['Liberty School College'],IDS['Atlético Huracán'],79860,79861
ADE, MAS, POT, DEL = IDS['ADEVIL FC'],IDS['La Masía Nace'],79862,79863
LOTES=({
    'nome':'Moquegua','cid':848,'rid':63017,'campo':[LIB,HUR,MAR,ENE],
    'novos':[(MAR,'Club Mariscal Nieto','Ilo'),(ENE,'Deportivo Enersur','Ilo')],
    'fontes':[
        'https://es.wikipedia.org/w/index.php?title=Ligas_Departamentales_de_F%C3%BAtbol_del_Per%C3%BA_2026&oldid=176466360#Liga_Departamental_de_Moquegua',
        'https://prensaregional.pe/cuarta-fecha-de-la-liga-de-ascenso-femenina-se-jugara-este-domingo-en-moquegua-e-ilo/',
        'https://www.futbolperuano.com/copa-peru/noticias/copa-peru-el-campeon-de-moquegua-presento-a-su-nuevo-entrenador-597728',
    ],
    'rodadas':(
        (('2026-07-23',HUR,MAR,2,2),('2026-07-23',ENE,LIB,0,1)),
        (('2026-07-26',HUR,ENE,1,2),('2026-07-26',MAR,LIB,0,1)),
        (('2026-08-01',HUR,LIB,0,0),('2026-08-02',ENE,MAR,0,3)),
        (('2026-08-09',LIB,ENE,3,1),('2026-08-09',MAR,HUR,0,1)),
        (('2026-08-15',LIB,MAR,2,1),('2026-08-16',ENE,HUR,1,2)),
        (('2026-08-23',LIB,HUR,6,1),('2026-08-23',MAR,ENE,None,None)),
    ),
},{
    'nome':'Madre de Dios','cid':849,'rid':63018,'campo':[ADE,MAS,POT,DEL],
    'novos':[(POT,'Los Potrillos','Puerto Maldonado'),(DEL,'Delta Uno','Huepetuhe')],
    'fontes':[
        'https://es.wikipedia.org/w/index.php?title=Ligas_Departamentales_de_F%C3%BAtbol_del_Per%C3%BA_2026&oldid=176466360#Liga_Departamental_de_Madre_de_Dios',
        'https://www.findglocal.com/PE/Huepetuhe/101956664925864/F.C-La-MASIA-NACE',
        'https://www.segundaperu.org/2026/09/50-equipos-50-historias-adevil-fc.html',
        'https://www.segundaperu.org/2026/09/50-equipos-50-historias-fc-la-masia-nace.html',
    ],
    'chave':(
        (('2026-07-19',DEL,ADE,1,6),('2026-07-25',ADE,DEL,5,2)),
        (('2026-07-19',POT,MAS,0,0),('2026-07-26',MAS,POT,3,1)),
        (('2026-08-09',ADE,MAS,2,1),('2026-08-16',MAS,ADE,1,1)),
    ),
},CALLAO,LA_PERLA)


def apurar(t):
    campo=t['campo'];jogos=[j for r in t['rodadas'] for j in r]
    pares={(a,b) for a in campo for b in campo if a!=b}
    feitos=[(a,b) for _,a,b,_,_ in jogos]
    if 'distrital' in t and t.get('pernas',1)==1:
        pares={tuple(sorted(p)) for p in pares};feitos=[tuple(sorted(p)) for p in feitos]
    check(set(feitos)==pares and len(feitos)==len(pares),'Quadro de mandos incompleto')
    pontos=dict.fromkeys(campo,0);saldo=dict.fromkeys(campo,0)
    falta=[]
    for _,a,b,x,y in jogos:
        if x is None:
            check(y is None,'Placar parcial')
            falta.append((a,b));continue
        pontos[a]+=3 if x>y else int(x==y)
        pontos[b]+=3 if y>x else int(x==y)
        saldo[a]+=x-y;saldo[b]+=y-x
    ordem=sorted(campo,key=lambda a:(pontos[a],saldo[a]),reverse=True)
    vagas=1 if 'distrital' in t and len(campo)<=5 else 2
    corte=pontos[ordem[vagas-1]]
    check(ordem[:vagas]==campo[:vagas] and all(corte>pontos[x]+3*sum(x in par for par in falta)
                                            for x in ordem[vagas:]),'A projeção contradiz os classificados conhecidos')
    return {'ordem':ordem,'pontos':pontos,'sem_placar':falta,
            'placares':[v for _,a,b,x,y in jogos for v in (a,b,x or 0,y or 0)]}


def receita_grupos(t,linhas,cal,dias):
    raiz=t['rid'];grades=[];sequencia=[]
    for i,fase in enumerate(t['etapas_grupos']):
        r=fase['rid'];campo=fase['campo'];n=len(campo);rodadas=fase['rodadas']
        datas=[dia(rodada[0][0]) for rodada in rodadas]
        partidas=sum(map(len,rodadas))
        grade=[r,(768 if fase.get('pernas')==2 else 256)|n,len(datas),partidas]
        placares=[]
        for j,rodada in enumerate(rodadas,1):
            for data,a,b,x,y in rodada:
                grade.extend((j,a,b));placares.extend((a,b,x,y))
                if dia(data)!=datas[j-1]:
                    linhas[dias]+=' '+' '.join(map(str,(r,a,b,datas[j-1],dia(data))))
        d=[r,len(datas),*datas]
        linhas[cal]+=' '+' '.join(map(str,d))
        grupos=fase['grupos']
        chaves=fase.get('chaves',())
        chave=r+1024 if chaves else r
        cfg=[r,chave,2026,2 if chaves else 6,datas[0],partidas,len(grupos),len(chaves),
             *(x for grupo in grupos for x in (len(grupo),*grupo))]
        for ida,volta,refs in chaves:
            flags=BRREG_FIXED_HOME| (BRREG_FINAL_FEED if i+1<len(t['etapas_grupos']) else 0)
            cfg.extend((dia(ida),dia(volta) if volta else 0,flags|len(refs)//2,*refs))
        if chaves:
            linhas.extend((f'lphase {raiz} {chave} 2',f'lpname {chave} {t["nome"]} · Eliminatorias'))
        linhas.extend(('xline fl26_swiss_brgrid '+' '.join(map(str,grade)),
                       'xline fl26_swiss_brregional '+' '.join(map(str,cfg))))
        data={'campo':campo,'config':cfg,'datas':d,'grade':grade,'placares':placares}
        if chaves:
            data['decisivos']=[k for j in fase['decisivos'] for k in j]
        if i:
            anterior=sequencia[-1]
            cfg_ant=anterior['config']
            regra=[2026,anterior['grade'][0],r,len(anterior['campo']),n,len(datas),partidas,
                   int(cfg_ant[0]!=cfg_ant[1]),*fase['refs']]
            linhas.extend((f'lphase {raiz} {r} 5',f'lpname {r} {t["nome"]} · '+('Cuadrangular' if n==4 else f'Fase {i+1}'),
                           'xline fl26_swiss_peru_grupos '+' '.join(map(str,regra))))
            data['passagem']=regra
        grades.append(grade);sequencia.append(data)
    ultima=sequencia[-1]
    r=ultima['grade'][0]
    chave=ultima['config'][1]
    rota=[2026,3,1 if chave==r else 2,r,chave,ultima['grade'][3] if chave==r else 1,len(ultima['campo']),
          65475,t['campo'][0]-79100,0,ultima['datas'][2]]
    return {'rota':rota,'campo':t['campo'],'sequencia':sequencia,'vagas':t['campo'][:2]},grades


def receita(raw,lotes=LOTES):
    linhas=raw.decode('utf8').splitlines()
    cal,=[i for i,l in enumerate(linhas) if l.startswith('xline fl26_swiss_br_dates ')]
    dias,=[i for i,l in enumerate(linhas) if l.startswith('xline fl26_swiss_br_fixture_days 2026 ')]
    etapas=[];blocos=[];grades=[]
    for t in lotes:
        c,r,n=t['cid'],t['rid'],len(t['campo'])
        tipo='Distrital' if any(k in t for k in ('distrital','distrital_final')) else (
             'Provincial' if 'provincial' in t else 'Departamental')
        for rodada in t.get('rodadas',()):
            nominal=dia(rodada[0][0])
            for data,a,b,_,_ in rodada:
                efetiva=dia(data)
                if efetiva!=nominal:
                    linhas[dias]+=' '+' '.join(map(str,(r,a,b,nominal,efetiva)))
        for nominal,efetiva,a,b in t.get('datas_chave',()):
            if efetiva!=nominal:
                linhas[dias]+=' '+' '.join(map(str,(r+1024,a,b,dia(nominal),dia(efetiva))))
        if 'etapas_grupos' in t:
            grupo,novas_grades=receita_grupos(t,linhas,cal,dias)
            etapas.append(grupo);grades.extend(novas_grades)
            rota=grupo['rota'];d=grupo['sequencia'][0]['datas'][2]
        elif 'grupos' in t or t.get('direto'):
            grupo_final=t.get('grupo_final',())
            desempate=t.get('desempate_grupo')
            chave=not grupo_final or desempate
            final=r+1024 if chave else r
            fases=t.get('fases',())
            rodadas=t.get('rodadas',())
            datas=[dia(rodada[0][0]) for rodada in rodadas]
            jogos=sum(map(len,rodadas))
            d=datas[0] if datas else dia(t['fases'][0][0])
            grupos=t.get('grupos',(t['campo'],))
            config=[r,final,2026,6 if not chave else 2 if datas else 4,d,jogos,len(grupos),len(fases)]
            config.extend(x for grupo in grupos for x in (len(grupo),*grupo))
            for i,(ida,volta,refs) in enumerate(fases,1):
                modo=BRREG_FIXED_HOME if t.get('mandos_fixos') else 0
                if desempate:
                    modo|=BRREG_OPTIONAL_GROUP
                elif t.get('liga_final') and i==len(fases):
                    modo|=BRREG_FINAL_FEED
                    if 'repescado_slot' in t:
                        modo|=BRREG_FINAL_WILDCARD|t['repescado_slot']<<20
                config.extend((dia(ida),dia(volta) if volta else 0,modo|len(refs)//2,*refs))
            rota=[2026,3,2,r,final,1,n,65475,t['campo'][0]-79100,0,d]
            if 'provincial' in t:
                destino,slot,*outras=t['provincial']
                rota=[2026,2,2,r,final,1,n,destino,slot,0,d,*outras]
            if 'distrital_final' in t:
                destino,slot,segundo=t['distrital_final']
                rota=[2026,1,2,r,final,1,n,destino,slot,int(t.get('salto_provincial',True)),d,segundo]
            primeira=[v for rodada in rodadas for _,a,b,x,y in rodada for v in (a,b,x,y)]
            etapas.append({'rota':rota,'campo':t['campo'],'config':config,
                           'placares':primeira+[v for jogo in t.get('decisivos',()) for v in jogo]})
            if t.get('liga_final'):
                liga=t['liga_final'];rodadas_finais=t['rodadas_finais']
                rota[2:6]=[6 if grupo_final else 5,r,liga,len(rodadas_finais)]
                if 'distrital_final' in t:
                    rota[11:]=[*grupo_final,t['distrital_final'][2]]
                else:
                    rota.extend(grupo_final)
                jornadas=6 if len(rodadas_finais)==12 else 3
                datas_finais=[min(dia(data) for j,data,*_ in rodadas_finais if j==i)
                              for i in range(1,jornadas+1)]
                for i,data,a,b,_,_ in rodadas_finais:
                    nominal,efetiva=datas_finais[i-1],dia(data)
                    if nominal!=efetiva:
                        linhas[dias]+=' '+' '.join(map(str,(liga,a,b,nominal,efetiva)))
                triangular=len(rodadas_finais)==3
                bits=BRGRID_TRIANGULAR if triangular else (768 if jornadas==6 else 256)|4
                g=[liga,bits,jornadas,len(rodadas_finais),
                   *(v for i,_,a,b,_,_ in rodadas_finais for v in (i,a,b))]
                datas_liga=[liga,jornadas,*datas_finais]
                linhas[cal]+=' '+' '.join(map(str,datas_liga))
                grades.append(g);linhas.append('xline fl26_swiss_brgrid '+' '.join(map(str,g)))
                nome_liga='Triangular' if triangular else 'Cuadrangular'
                linhas.extend((f'lphase {r} {liga} 5',f'lpname {liga} {t["nome"]} · {nome_liga}'))
                etapas[-1]['liga_final']=[*datas_liga,*g,
                    *(v for _,_,a,b,x,y in rodadas_finais for v in (a,b,x,y))]
            if datas:
                g=[r,(768 if t.get('pernas')==2 else 256)|n,len(datas),jogos]
                for i,rodada in enumerate(rodadas,1):
                    for _,a,b,_,_ in rodada:
                        g.extend((i,a,b))
                grades.append(g);linhas[cal]+=' '+' '.join(map(str,(r,len(datas),*datas)))
                linhas.append('xline fl26_swiss_brgrid '+' '.join(map(str,g)))
                if ('distrital_final' in t and not grupo_final) or t['rid']==BAGUA['rid']:
                    etapas[-1]['grade_inicial']=g
            if chave:
                titulo_chave='Desempate de grupo' if desempate else 'Eliminatorias'
                linhas.extend((f'lphase {r} {final} 2',f'lpname {final} {t["nome"]} · {titulo_chave}'))
            linhas.append('xline fl26_swiss_brregional '+' '.join(map(str,config)))
        elif 'chave' in t:
            final=r+1024
            d=dia(t['chave'][0][0][0])
            config=[r,final,2026,4,d,0,1,2,n,*t['campo'],
                    d,dia(t['chave'][0][1][0]),2,4,1,3,2,
                    dia(t['chave'][2][0][0]),dia(t['chave'][2][1][0]),1,32769,32770]
            rota=[2026,3,2,r,final,1,n,65475,t['campo'][0]-79100,0,d]
            etapas.append({'rota':rota,'campo':t['campo'],'config':config,
                           'placares':[v for serie in t['chave'] for _,a,b,x,y in serie for v in (a,b,x,y,0,0)]})
            linhas.extend((f'lphase {r} {final} 2',f'lpname {final} {t["nome"]} · Eliminatorias',
                           'xline fl26_swiss_brregional '+' '.join(map(str,config))))
        else:
            datas=[dia(j[0][0]) for j in t['rodadas']];d=datas[0]
            distrital=t.get('distrital')
            jogos=sum(map(len,t['rodadas']))
            flags=(768 if t.get('pernas',1 if distrital else 2)==2 else 256)|(0x400 if n%2 else 0)
            g=[r,flags|n,len(datas),jogos]
            for i,rodada in enumerate(t['rodadas'],1):
                for _,a,b,_,_ in rodada:
                    g.extend((i,a,b))
            destino,slot, *segunda_vaga=distrital or (65475,t['campo'][0]-79100)
            rota=[2026,1 if distrital else 3,1,r,r,jogos,n,destino,slot,
                  int(bool(distrital) and t.get('salto_provincial',True)),d,*segunda_vaga]
            etapas.append({'rota':rota,'campo':t['campo'],**apurar(t)})
            grades.append(g);linhas[cal]+=' '+' '.join(map(str,(r,len(datas),*datas)))
            linhas.append('xline fl26_swiss_brgrid '+' '.join(map(str,g)))
        bloco=[c,2026,r,1,n,n];blocos.append(bloco)
        linhas.extend((
            f'league {r} cid={c} region=96 country=151 conf=4 slot=206 tier=4 '
            f'promote=0 demote=0 clubs={n} legs={t.get("pernas",1 if "grupos" in t or "distrital" in t else 2)} cal=1 '
            f'kickoff={d} name=Copa Perú {tipo} · {t["nome"]}',
            'fieldblock '+' '.join(map(str,bloco)),
            'xline fl26_swiss_peru_etapa '+' '.join(map(str,rota)),
        ))
    sep='\r\n' if b'\r\n' in raw else '\n'
    return (sep.join(linhas)+sep).encode('utf8'),blocos,grades,etapas


def completar_jazan(candidata,palco):
    plantel=[(nome,posicao,FICHA_JAZAN) for posicao,jogadores in PLANTEL_JAZAN for nome in jogadores]
    return completar_plantel(candidata,palco,'clubes-copa-peru-amazonas-local',{MUN:plantel})


def completar_finalistas_lambayeque(candidata,palco,elencos):
    descricoes={'C.C.D. Cachorro':79117,'C.C.D. Cruz de Chalpón':79115}
    plantel={}
    for clube,tid in descricoes.items():
        atletas=elencos['clubes'][clube]['atletas']
        plantel[tid]=[]
        for a in sorted(atletas,key=lambda a:(
            a['posicao'] is None,'família de ataque' not in a.get('observacao',''),
        )):
            posicao=a['posicao']
            perfil=(posicao,) if posicao is not None else (
                (9,10,11,12) if 'família de ataque' in a.get('observacao','') else tuple(range(1,13)))
            plantel[tid].append((a['nome'],perfil,a['fonte']))
    return completar_plantel(candidata,palco,'clubes-copa-peru',plantel)


def completar_plantel(candidata,palco,rotulo,plantel,*,na_bancada=False):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),'Selecione a candidata')
    mundo=palco if na_bancada else candidata/'SiderAddons/livecpk/_FL26Brasil'
    db=table_dir(mundo)
    fonte=db/'Player.bin';banco=index(fonte,'Player')
    anterior=banco.copy()
    nomes=defaultdict(set)
    offsets=(68,129,190,251)
    for pid,r in banco.items():
        for off in offsets:
            nomes[normalizar(texto(r,off,61))].add(pid)
    conf=palco/'Conferencia' if na_bancada else candidata/'Conferencia/ordem2'
    arq=conf/(rotulo+'.csv');resumo=conf/('cadastros-'+rotulo+'.json')
    rel=json.loads(resumo.read_bytes())
    with arq.open(encoding='utf-8-sig',newline='') as f:
        leitor=csv.DictReader(f,delimiter=';');linhas=list(leitor)
    vinculos=index(db/'PlayerAssignment.bin','PlayerAssignment')
    substituidos={}
    for tid,jogadores in plantel.items():
        elenco=[l for l in linhas if int(l['team_id'])==tid]
        pids={int(l['player_id']) for l in elenco}
        inscritos=sorted((u32(r,4),u32(r,8)) for r in vinculos.values() if u32(r,4) in pids or u32(r,8)==tid)
        check(len(pids)==len(elenco)==23 and inscritos==sorted((p,tid) for p in pids),
              f'Vínculos do clube {tid} divergentes')
        n=0
        for nome,posicao,fonte_nome in jogadores:
            if normalizar(nome) in nomes:
                rel['homonimos_e_vinculos_preservados'].append((tid,nome,sorted(nomes[normalizar(nome)])))
                continue
            l=next((l for l in elenco if l['nome'].endswith(TAG) and bits(banco[int(l['player_id'])],434,4) in posicao),None)
            check(l is not None,f'Clube {tid} sem perfil compatível com {nome}')
            pid=int(l['player_id']);row=bytearray(banco[pid])
            check(all(texto(row,off,61)==l['nome'] for off in offsets),'Perfil procedural divergente')
            for off in offsets:
                fixed(row,off,61,nome.encode())
            banco[pid]=bytes(row);substituidos[pid]=nome
            l.update(nome=nome,fonte=fonte_nome,sumula=fonte_nome,origem='identificado',
                     titular_reserva='identificado',pro_amador='1')
            nomes[normalizar(nome)].add(pid)
            n+=1
        rel['por_clube'][str(tid)]['reais']+=n
        rel['por_clube'][str(tid)]['procedurais']-=n
        rel['reais']+=n;rel['procedurais']-=n
    check(substituidos,'Nenhum atleta novo conciliado')
    saida=StringIO(newline='')
    w=csv.DictWriter(saida,fieldnames=leitor.fieldnames,delimiter=';');w.writeheader();w.writerows(linhas)
    original={fonte:fonte.read_bytes(),arq:arq.read_bytes(),resumo:resumo.read_bytes()}
    with TemporaryDirectory(dir=palco.parent) as tmp:
        db_tmp=table_dir(Path(tmp));db_tmp.mkdir(parents=True)
        player=db_tmp/fonte.name
        player.write_bytes(empacotar(fonte,banco.values()))
        relidos=index(player,'Player')
        check(relidos==banco and list(relidos)==list(anterior) and
              {p for p in relidos if relidos[p]!=anterior[p]}==substituidos.keys() and
              all(row[:68]==anterior[p][:68] and row[312:]==anterior[p][312:] and
                  all(texto(row,off,61)==nome for off in offsets)
                  for p,nome in substituidos.items() for row in (relidos[p],)),
              'Releitura dos nomes conciliados divergente')
        gravar({fonte:player.read_bytes(),arq:saida.getvalue().encode('utf-8-sig'),
                resumo:(json.dumps(rel,ensure_ascii=False,indent=1)+'\n').encode()},original)
    return substituidos


def montar(candidata,palco,lotes=LOTES,rotulo='clubes-copa-peru-tabelas',indice=1940,receita_banco=receita,
           *,faixa_atletas=range(241640,262122,32),uniformes=True):
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    novos=[{'id':k,'nome':n,'cidade':c} for t in lotes for k,n,c in t['novos']]
    db=table_dir(mundo)
    ocupados=set().union(*(index(db/(n+'.bin'),n) for n in ('Player','PlayerAssignment')))
    livres=[b for b in faixa_atletas if ocupados.isdisjoint(range(b,b+23))]
    tecnicos=index(db/'Coach.bin','Coach')
    taticas=set(index(db/'Tactics.bin','Tactics'))
    taticas.update(struct.unpack_from('<I',row)[0] for row in index(db/'TacticsFormation.bin','TacticsFormation').values())
    indices=[i for i in range(indice,4096) if 275000+i not in tecnicos and
             taticas.isdisjoint((48000+2*i,48001+2*i))]
    check(len(livres)>=len(novos),'Não há blocos livres para os novos elencos')
    check(len(indices)>=len(novos),'Não há chaves livres de técnicos e táticas para os novos elencos')
    atletas={tid:lista for t in lotes for tid,lista in t.get('atletas',{}).items()}
    nomes=('Competition','CompetitionRegulation','CompetitionEntry')
    if novos:
        montar_cadastros(mundo,candidata/'FL26 Mod Studio/FL26ModStudio.exe',palco,novos,
            {t['id']:{'atletas':atletas.get(t['id'],[])} for t in novos},pais=151,modelo=73564,rotulo=rotulo,
            bases_atletas={t['id']:(b,b) for t,b in zip(novos,livres[:len(novos)],strict=True)},
            indices_cadastro={t['id']:i for t,i in zip(novos,indices[:len(novos)],strict=True)},
            federacao='LINFA / Copa Perú 2026',uniformes=uniformes)
    else:
        palco.mkdir()
        table_dir(palco).mkdir(parents=True)
        for nome in (*nomes,'Team'):
            shutil.copy2(db/(nome+'.bin'),table_dir(palco)/(nome+'.bin'))
        shutil.copy2(mundo/'fl26world.txt',palco/'fl26world.txt')
        (palco/'Conferencia').mkdir()
    db=table_dir(palco)
    comps,regs,entradas=[index(db/(n+'.bin'),n) for n in nomes]
    modelo=next(r for r in entradas.values() if cid(r,8,11)==833)
    for t in lotes:
        c,r,n=t['cid'],t['rid'],len(t['campo'])
        check(c not in comps and r not in regs,'CID ou RID já ocupado')
        row=bytearray(comps[833]);row[5],row[7]=c&255,c>>8
        codigo=t.get('codigo','PERU_DEP_'+t['nome'].upper().replace(' ','_'))
        check(len(codigo)<=len(row)-8,'Código de competição longo')
        row[8:]=codigo.encode('ascii').ljust(len(row)-8,b'\0')
        comps[c]=bytes(row)
        row=bytearray(regs[63015]);struct.pack_into('<4H',row,0,0,r,0,0)
        row[8],row[2320]=c&255,c>>8;row[11]=(row[11]&192)|n
        tipo='Distrital' if any(k in t for k in ('distrital','distrital_final')) else (
             'Provincial' if 'provincial' in t else 'Departamental')
        nome=f'Copa Perú {tipo} · {t["nome"]}'.encode('utf8').ljust(115,b'\0')
        row[20:135]=nome
        regs[r]=bytes(row)
        if ((any(k in t for k in ('chave','grupos')) or t.get('direto')) and
            (not t.get('grupo_final') or t.get('desempate_grupo'))):
            check(r+1024 not in regs,'RID da chave já ocupado')
            row=bytearray(regs[64039]);struct.pack_into('<4H',row,0,0,r+1024,0,0)
            row[8],row[2320]=c&255,c>>8;row[11]=(row[11]&192)|n
            row[20:135]=nome;regs[r+1024]=bytes(row)
        if t.get('liga_final'):
            liga=t['liga_final']
            check(liga not in regs,'RID da liga final já ocupado')
            row=bytearray(regs[r]);struct.pack_into('<H',row,2,liga)
            row[11]=(row[11]&192)|(3 if len(t['rodadas_finais'])==3 else 4)
            regs[liga]=bytes(row)
        for fase in t.get('etapas_grupos',())[1:]:
            rid=fase['rid']
            check(rid not in regs,'RID da fase de grupos já ocupado')
            row=bytearray(regs[r]);struct.pack_into('<H',row,2,rid)
            row[11]=(row[11]&192)|len(fase['campo'])
            regs[rid]=bytes(row)
        for fase in t.get('etapas_grupos',()):
            if 'chaves' not in fase: continue
            rid=fase['rid']+1024
            check(rid not in regs,'RID das eliminatórias já ocupado')
            row=bytearray(regs[64039]);struct.pack_into('<4H',row,0,0,rid,0,0)
            row[8],row[2320]=c&255,c>>8;row[11]=(row[11]&192)|len(fase['campo'])
            row[20:135]=nome
            regs[rid]=bytes(row)
        base=max(entradas)
        for p,tid in enumerate(t['campo'],1):
            row=bytearray(modelo);row[8],row[9],row[11]=c&255,p,c>>8
            struct.pack_into('<II',row,0,tid,base+p);entradas[base+p]=bytes(row)
    for n,t in zip(nomes,(comps,regs,entradas),strict=True):
        p=db/(n+'.bin');p.write_bytes(empacotar(p,[t[k] for k in sorted(t)]))
    p=palco/'fl26world.txt';p.write_bytes(receita_banco(p.read_bytes(),lotes)[0])


def testar(candidata,palco,fonte,join,lotes=LOTES):
    s=candidata/'SiderAddons';m=s/'livecpk/_FL26Brasil'
    raw=(palco/'fl26world.txt').read_bytes()
    base=(m/'fl26world.txt').read_bytes()
    novo,blocos,grades,etapas=receita(base,lotes)
    check(set(novo.splitlines())-set(base.splitlines())<=set(raw.splitlines()),
          'Receita departamental fora do lote revisado')
    banco=validate(m,palco)
    dll=fonte/'fl26brasil.dll'
    for v,t in zip(blocos,etapas,strict=True):
        check(ler_blocos(join,palco,[v],s/'modules/brasil_config.lua')[0][6:]==t['campo'],'Campo relido diverge')
    from copa_peru_carreira import leitor
    loader=leitor((s/'modules/brasil_config.lua').read_bytes())
    testar_leitor(loader)
    from lupa.luajit21 import LuaRuntime
    lua=LuaRuntime();mod=lua.execute(loader)
    parse=lua.eval('function(m,s) return m.parse(s:gmatch("[^\\r\\n]+")) end')
    cfg=parse(mod,raw.decode('utf8'))
    rotas=[list(t[2].values()) for t in cfg['swiss'].values() if t[1]=='fl26_swiss_peru_etapa']
    check(rotas[-len(etapas):]==[t['rota'] for t in etapas],'As rotas relidas divergem do lote')
    passagens=[g['passagem'] for e in etapas for g in e.get('sequencia',()) if 'passagem' in g]
    if passagens:
        relidas=[list(t[2].values()) for t in cfg['swiss'].values() if t[1]=='fl26_swiss_peru_grupos']
        check(relidas[-len(passagens):]==passagens,'As passagens entre grupos divergem do lote')
    with TemporaryDirectory(dir=palco.parent) as tmp:
        exe=Path(tmp)/'grade.exe'
        subprocess.run([ZIG,'cc','-O2','-I',fonte,DIR/'prova_peru.c','-o',exe],check=True)
        for g in grades:
            subprocess.run([exe,str(g[0])],input=' '.join(map(str,g)),encoding='utf8',check=True)
    anterior=candidata/'Conferencia/ordem2/copa-peru-tabelas.json'
    anteriores=json.loads(anterior.read_bytes()) if anterior.is_file() else {}
    todas=[*anteriores.get('etapas',()),*etapas]
    rel={'lotes':[*anteriores.get('lotes',()),*lotes],'etapas':todas,'leitura':conferir(dll,raw),'banco':banco['registros'],
         'replay':testar_rotas(fonte,todas),'sha256_receita':sha256(raw).hexdigest(),
         'sha256_dll':sha256(dll.read_bytes()).hexdigest(),
         'projecoes':['Mariscal Nieto–Enersur é gerado na carreira. O placar de controle 0–0 serve só ao ensaio.',
                      'A chave agrupa em 25/07 as duas voltas das semifinais de Madre de Dios; uma ocorreu em 26/07.',
                      'La Perla usa os dez clubes, os cinco confrontos da sexta rodada e os dois classificados documentados. '
                      'O restante dos mandos e das datas é projetado. A bancada usa placares simulados nessas rodadas.',
                      'Os demais campos distritais e provinciais exigem bases, programas e resultados locais.']}
    if LIBERTAD in lotes:
        rel['projecoes'].append('La Libertad gera os dois jogos que não ocorreram historicamente. '
                                'A bancada usa 0–0 de controle. Os dois jogos só envolvem equipes sem vaga nas semifinais.')
    if SAN_MARTIN in lotes:
        rel['projecoes'].append('San Martín usa a primeira data publicada de cada rodada como data nominal, '
                                'e o desempate de Real Piscoyacu–Estudiantes em 3–2 nos pênaltis.')
    for lote in lotes:
        rel['projecoes'].extend(lote.get('projecoes',()))
    rel['projecoes']=list(dict.fromkeys([*anteriores.get('projecoes',()),*rel['projecoes']]))
    pasta=palco/'Conferencia'
    shutil.copy2(DIR/'copa_peru_inventario_2026.json',pasta/'copa-peru-inventario-2026.json')
    (pasta/'copa-peru-tabelas.json').write_text(json.dumps(rel,ensure_ascii=False,indent=2)+'\n','utf8')
    antigo=json.loads((candidata/'Conferencia/ordem2/copa-peru-departamentos.json').read_bytes())
    antigo['sha256_receita']=rel['sha256_receita'];antigo['sha256_dll']=rel['sha256_dll']
    (pasta/'copa-peru-departamentos.json').write_text(json.dumps(antigo,ensure_ascii=False,indent=2)+'\n','utf8')
    for nome in ('referencia-selecoes-2026.json','encadeamento-selecoes-2026.json'):
        referencia=candidata/'Conferencia/ordem2'/nome
        if referencia.is_file():
            regional=json.loads(referencia.read_bytes())
            regional['sha256_receita']=rel['sha256_receita']
            if 'sha256_dll' in regional: regional['sha256_dll']=rel['sha256_dll']
            (pasta/nome).write_text(json.dumps(regional,ensure_ascii=False,indent=1)+'\n','utf8')
    return rel


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('candidata','palco','fonte','join'):
        p.add_argument(arg,type=Path)
    p.add_argument('--publicar',type=Path,metavar='FONTE_ANTERIOR');p.add_argument('--conferir',action='store_true')
    p.add_argument('--completar-jazan',action='store_true')
    p.add_argument('--completar-finalistas-lambayeque',type=Path,metavar='FONTES')
    lote=p.add_mutually_exclusive_group()
    lote.add_argument('--segundo-lote',action='store_true')
    lote.add_argument('--terceiro-lote',action='store_true')
    lote.add_argument('--ica',action='store_true')
    lote.add_argument('--ligas-finais',action='store_true')
    lote.add_argument('--quadrangulares',action='store_true')
    lote.add_argument('--ancash',action='store_true')
    lote.add_argument('--huancavelica',action='store_true')
    lote.add_argument('--tumbes',action='store_true')
    lote.add_argument('--cajamarca',action='store_true')
    lote.add_argument('--huanuco',action='store_true')
    lote.add_argument('--bongara',action='store_true')
    lote.add_argument('--amazonas-local',action='store_true')
    lote.add_argument('--cusco',action='store_true')
    lote.add_argument('--piura',action='store_true')
    lote.add_argument('--loreto',action='store_true')
    lote.add_argument('--lima',action='store_true')
    lote.add_argument('--junin',action='store_true')
    lote.add_argument('--puno',action='store_true')
    lote.add_argument('--bagua',action='store_true')
    lote.add_argument('--mendoza',action='store_true')
    lote.add_argument('--luya',action='store_true')
    lote.add_argument('--luya-huambo',action='store_true')
    lote.add_argument('--jazan',action='store_true')
    lote.add_argument('--san-nicolas',action='store_true')
    lote.add_argument('--copallin',action='store_true')
    lote.add_argument('--florida',action='store_true')
    lote.add_argument('--lambayeque',action='store_true')
    lote.add_argument('--nasca',action='store_true')
    lote.add_argument('--utcubamba',action='store_true')
    lote.add_argument('--lamud',action='store_true')
    lote.add_argument('--huanuco-provincial',type=Path)
    p.add_argument('--elencos-lambayeque',type=Path)
    a=p.parse_args();c,b,f,j=(getattr(a,k).resolve() for k in ('candidata','palco','fonte','join'))
    if a.completar_jazan:
        print(completar_jazan(c,b))
    elif a.completar_finalistas_lambayeque:
        print(completar_finalistas_lambayeque(c,b,json.loads(a.completar_finalistas_lambayeque.read_bytes())))
    elif a.publicar:
        print(publicar(c,b,f,a.publicar.resolve(strict=True)))
    else:
        lotes,rotulo,indice=LOTES,'clubes-copa-peru-tabelas',1940
        if a.segundo_lote:
            lotes,rotulo,indice=(LIBERTAD,SAN_MARTIN),'clubes-copa-peru-grupos',1966
        if a.terceiro_lote:
            lotes,rotulo,indice=(AMAZONAS,),'clubes-copa-peru-fase3',1996
        if a.ica:
            lotes,rotulo,indice=(ICA,),'clubes-copa-peru-ica',2006
        if a.ligas_finais:
            lotes,rotulo,indice=(PASCO,UCAYALI),'clubes-copa-peru-ligas-finais',2016
        if a.quadrangulares:
            lotes,rotulo,indice=(AREQUIPA,APURIMAC),'clubes-copa-peru-quadrangulares',2026
        if a.ancash:
            lotes,rotulo,indice=(ancash(),),'clubes-copa-peru-ancash',2050
        if a.huancavelica:
            lotes,rotulo,indice=(HUANCAVELICA,),'clubes-copa-peru-huancavelica',2080
        if a.tumbes:
            lotes,rotulo,indice=(TUMBES,),'clubes-copa-peru-tumbes',2083
        if a.cajamarca:
            lotes,rotulo,indice=(CAJAMARCA,),'clubes-copa-peru-cajamarca',2089
        if a.huanuco:
            lotes,rotulo,indice=(HUANUCO,),'clubes-copa-peru-huanuco',2115
        if a.bongara:
            lotes,rotulo,indice=(BONGARA,),'clubes-copa-peru-bongara',2137
        if a.amazonas_local:
            lotes,rotulo,indice=(BONGARA,CHACHAPOYAS),'clubes-copa-peru-amazonas-local',2137
        if a.cusco:
            lotes,rotulo,indice=(cusco(),),'clubes-copa-peru-cusco',2144
        if a.piura:
            lotes,rotulo,indice=(piura(),),'clubes-copa-peru-piura',2164
        if a.loreto:
            lotes,rotulo,indice=(LORETO,),'clubes-copa-peru-loreto',2186
        if a.lima:
            lotes,rotulo,indice=(LIMA,),'clubes-copa-peru-lima',2198
        if a.junin:
            lotes,rotulo,indice=(junin(),),'clubes-copa-peru-junin',2218
        if a.puno:
            lotes,rotulo,indice=(puno(),),'clubes-copa-peru-puno',2236
        if a.bagua:
            lotes,rotulo,indice=(BAGUA,),'clubes-copa-peru-bagua',2254
        if a.mendoza:
            lotes=(MENDOZA,)
        if a.luya:
            lotes=(LUYA,)
        if a.luya_huambo:
            lotes,rotulo,indice=(LUYA,HUAMBO),'clubes-copa-peru-huambo',2293
        if a.jazan:
            lotes,rotulo,indice=(JAZAN,),'clubes-copa-peru-jazan',2258
        if a.san_nicolas:
            lotes,rotulo,indice=(SAN_NICOLAS,),'clubes-copa-peru-san-nicolas',2262
        if a.copallin:
            lotes,rotulo,indice=(COPALLIN,),'clubes-copa-peru-copallin',2266
        if a.florida:
            lotes,rotulo,indice=(FLORIDA,),'clubes-copa-peru-florida',2272
        if a.lambayeque:
            elencos=json.loads(a.elencos_lambayeque.read_bytes()) if a.elencos_lambayeque else {}
            lotes,rotulo,indice=(lambayeque(elencos),),'clubes-copa-peru-lambayeque',2275
        if a.nasca:
            conf=c/'Conferencia/ordem2'
            prov,dist=(json.loads((conf/('nasca-'+etapa+'-2026.json')).read_bytes())
                       for etapa in ('provincial','distrital'))
            lotes,rotulo,indice=nasca(prov,dist),'clubes-copa-peru-nasca',2296
        if a.utcubamba:
            lotes,rotulo,indice=(UTCUBAMBA,),'clubes-copa-peru-utcubamba',2318
        if a.lamud:
            lotes,rotulo,indice=(LAMUD,),'clubes-copa-peru-lamud',2318
        if a.huanuco_provincial:
            h=huanuco_provincial(json.loads(a.huanuco_provincial.read_bytes()))
            lotes,rotulo,indice=(h,),'clubes-copa-peru-huanuco-provincial',2318
        if not a.conferir:
            montar(c,b,lotes,rotulo,indice)
        print(testar(c,b,f,j,lotes)['leitura'])
