"""Monta e confere a provincial de Arequipa 2026 na bancada."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
from tempfile import TemporaryDirectory

from abertura import PROJECT, check, cid, index, table_dir, validate
from bezinha.montar import bits, normalizar, texto
from cadastros_piramides import montar_cadastros
from caliente_integrar import DIR, ZIG, dia
from caliente_publicar import conferir, testar as ler_blocos
from copa_peru_departamentos import publicar
from copa_peru_arequipa_2026 import AREQUIPA
from copa_peru_carreira import leitor, preparar_fonte, testar_leitor
from test_campos_seriados import testar_carga
from pacena import empacotar

CID, A, B, HEX, CHAVE = 888, 63078, 63079, 63080, 64102
NOME = 'Copa Perú Provincial · Arequipa'
ROTULO = 'clubes-copa-peru-arequipa-provincial'
TABELAS = ('Competition', 'CompetitionRegulation', 'CompetitionEntry')
ABERTURAS = ('2026-05-02', '2026-05-06', '2026-05-09')
DATAS_2 = tuple(('2026-05-16' if i==1 else '2026-05-17',
                 '2026-05-23' if i in (3,7) else '2026-05-24') for i in range(10))
DATAS_3 = ('2026-05-30', '2026-05-30', '2026-05-31', '2026-05-31', '2026-05-31')
ROTA = [2026,2,1,HEX,HEX,15,6,63029,3,0,154,12]
PROGRAMACAO = {
    'grupos_1':'https://www.futbolperuano.com/copa-peru/noticias/programacion-de-la-fecha-1-de-la-liga-provincial-de-arequipa-2026-581558',
    'grupos_3':'https://hbanoticias.pe/copa-peru-2026-asi-se-jugara-la-fecha-3-de-la-etapa-provincial-de-arequipa/',
    'volta':'https://diarioelpueblo.com.pe/2026/05/22/expectativa-por-los-partidos-de-vuelta-segunda-fase-de-la-etapa-provincial/',
}


def campos(edicao, conciliacao):
    grupos=list(edicao['grupos'].values())
    distritos={n:d for g in grupos for n,d in g['origens_distritais'].items()}
    ids=conciliacao['clubes_reaproveitaveis'].copy()
    novos=[]
    for nome in sorted(distritos.keys()-ids.keys()):
        tid=80404+len(novos)
        ids[nome]=tid
        novos.append({'id':tid,'nome':nome,'cidade':distritos[nome]})
    inscritos=[ids[n] for g in grupos for n in g['clubes']]
    check(len(novos)==37 and len(set(inscritos))==40,'Campo de Arequipa inválido')
    return ids,novos,grupos,distritos,inscritos


def dadostemporada(edicao, conciliacao):
    ids,novos,grupos,distritos,inscritos=campos(edicao,conciliacao)
    clas=[ids[n] for s in edicao['segunda_fase'] for n in (s['ida'][0],s['ida'][3])]
    terceira=[ids[n] for a,_,_,b in edicao['terceira_fase']['jogos'] for n in (a,b)]
    seis=[ids[r['clube']] for r in edicao['liguilla_final']['tabela']]
    district={d:i for i,d in enumerate(sorted(set(distritos.values())))}
    origens=[district[distritos[clube]] for g in grupos for clube in g['clubes']]
    hexs=[(seis.index(ids[a]),seis.index(ids[b]))
          for _,rodada in edicao['liguilla_final']['rodadas'] for a,_,_,b in rodada]
    check(len(district)==20 and len(clas)==len(set(clas))==20 and len(terceira)==len(set(terceira))==10,
          'Chaves da edição divergentes')
    d2=[tuple(map(dia,d)) for d in DATAS_2]
    d3=[(dia(d),0) for d in DATAS_3]
    return {'ids':ids,'novos':novos,'grupos':grupos,'inscritos':inscritos,'origens':origens,
            'chave2':clas,'chave3':terceira,'hex':seis,'hex_mandos':hexs,'d2':d2,'d3':d3}


def compor(origem, fonte, dados):
    shutil.copytree(origem,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.exe','*.o'))
    for n in ('copa_peru_locais_runtime.h','copa_peru_arequipa_runtime.h','copa_peru_sorteio.h',
              'copa_peru_lambayeque_motor.h'):
        shutil.copy2(DIR/n,fonte/n)
    partes=[]
    for k in ('inscritos','origens','chave2','chave3','hex'):
        elementos=dados[k]
        if k=='inscritos': elementos=[x<<14 for x in elementos]
        tipo='uint8_t' if k=='origens' else 'uint32_t'
        partes.append('static const '+tipo+' pe_areq_'+('distritos' if k=='origens' else k)+'[]={'+
                      ','.join(map(str,elementos))+'};')
    for k in ('hex_mandos','d2','d3'):
        partes.append('static const uint16_t pe_areq_'+k+'[][2]={'+
                      ','.join('{'+','.join(map(str,r))+'}' for r in dados[k])+'};')
    (fonte/'copa_peru_arequipa_campo.h').write_text('\n'.join(partes)+'\n','utf8')
    r=fonte/'brasil_regional.h';s=r.read_text('utf8')
    antigo='|| v[0]==63059) && v[1]==v[0]'
    check(s.count(antigo)==1,'Ponto do leitor de grupos da Copa Perú divergente')
    r.write_text('#define PE_AREQUIPA_PROVINCIAL\n'+s.replace(antigo,
        '|| v[0]==63059 || v[0]==63078 || v[0]==63079) && v[1]==v[0]'),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


def grades(edicao,dados):
    ids=dados['ids']
    blocos=[[CID,2026,A,1,20,40],[CID,2026,B,21,20,40]]
    regs,vetores,cal=[],[],[]
    for i,r in enumerate((A,B)):
        grupos=dados['grupos'][5*i:5*i+5]
        g=[r,256|20,3,30]
        for j in range(3):
            for grupo in grupos:
                for a,_,_,b in grupo['rodadas'][j]:
                    g.extend((j+1,ids[a],ids[b]))
        vetores.append(g)
        cal.extend((r,3,*map(dia,ABERTURAS)))
        regs.append([r,r,2026,6,dia(ABERTURAS[0]),30,5,0,*
                     (x for grupo in grupos for x in (4,*(ids[t] for t in grupo['clubes'])))])
    final=[HEX,256|6,5,15]
    rodadas=edicao['liguilla_final']['rodadas']
    for i,(_,jogos) in enumerate(rodadas,1):
        final.extend(x for a,_,_,b in jogos for x in (i,ids[a],ids[b]))
    vetores.append(final)
    cal.extend((HEX,5,*(dia(d) for d,_ in rodadas)))
    return blocos,regs,vetores,cal


def calendario_grupos(linhas, dados):
    idx,=(i for i,l in enumerate(linhas) if l.startswith('xline fl26_swiss_br_fixture_days 2026 '))
    sabado={0:frozenset(('Deportivo Wander’s','FBC Santa Ana')),
            2:frozenset(('Sport Pampino','Salsa Brava'))}
    datas=[]
    for g,grupo in enumerate(dados['grupos']):
        for rodada,dupla in sabado.items():
            nominal=dia(ABERTURAS[rodada])
            for a,_,_,b in grupo['rodadas'][rodada]:
                if frozenset((a,b))!=dupla:
                    datas.extend((A+g//5,dados['ids'][a],dados['ids'][b],nominal,nominal+1))
    check(len(datas)==38*5,'Programação de fim de semana incompleta')
    registrados=[int(r) for r in linhas[idx].split()[3::5] if r in (str(A),str(B))]
    if registrados:
        check(linhas[idx].endswith(' '+' '.join(map(str,datas))),'Dias locais de Arequipa divergentes')
    else:
        linhas[idx]+=' '+' '.join(map(str,datas))


def receita(raw, edicao, dados):
    linhas=raw.decode('utf8').splitlines()
    blocos,regs,vetores,cal=grades(edicao,dados)
    idx,=(i for i,l in enumerate(linhas) if l.startswith('xline fl26_swiss_br_dates '))
    linhas[idx]+=' '+' '.join(map(str,cal))
    calendario_grupos(linhas,dados)
    linhas.append(f'league {A} cid={CID} region=96 country=151 conf=4 slot=206 tier=4 promote=0 demote=0 '
                  f'clubs=20 legs=1 cal=1 kickoff={dia(ABERTURAS[0])} name={NOME}')
    for r,tipo,rotulo in ((A,5,'Grupos A–E'),(B,5,'Grupos F–J'),(CHAVE,2,'Eliminatorias'),(HEX,5,'Liguilla')):
        linhas.extend((f'lphase {A} {r} {tipo}',f'lpname {r} {NOME} · {rotulo}'))
    for nome,campos in (('fieldblock',blocos),('xline fl26_swiss_brregional',regs),
                       ('xline fl26_swiss_brgrid',vetores),('xline fl26_swiss_peru_etapa',(ROTA,))):
        linhas.extend(nome+' '+' '.join(map(str,v)) for v in campos)
    sep='\r\n' if b'\r\n' in raw else '\n'
    return (sep.join(linhas)+sep).encode('utf8')


def montar(candidata,palco,edicao,conciliacao,dados):
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    db=table_dir(mundo)
    times=index(db/'Team.bin','Team')
    antigos=conciliacao['clubes_reaproveitaveis']
    check(all(bits(times[t],562,9)==151 and
              normalizar(texto(times[t],368,70).split(' (')[0])==normalizar(n.removesuffix(' del Cercado'))
              for n,t in antigos.items()),'Cadastro anterior diverge de Arequipa')
    novos=dados['novos']
    check(not times.keys()&{t['id'] for t in novos},'IDs de clube de Arequipa ocupados')
    ocupados=set().union(*(index(db/(n+'.bin'),n) for n in ('Player','PlayerAssignment')))
    livres=[b for b in range(241640,262122,32) if ocupados.isdisjoint(range(b,b+23))]
    tecnicos=index(db/'Coach.bin','Coach')
    taticas=set(index(db/'Tactics.bin','Tactics'))
    taticas.update(struct.unpack_from('<I',row)[0] for row in index(db/'TacticsFormation.bin','TacticsFormation').values())
    indices=[i for i in range(2318,2500) if 275000+i not in tecnicos and
             taticas.isdisjoint((48000+2*i,48001+2*i))]
    check(len(livres)>=len(novos) and len(indices)>=len(novos),'Sem espaço para os elencos de Arequipa')
    fontes={t['id']:{'atletas':[{'nome':a['nome'],'posicao':None,'fonte':a['fonte']}
                              for a in conciliacao['atletas_em_jogo']
                              if a['clube']==t['nome'] and a['estado']=='livre para cadastro']} for t in novos}
    editor=candidata/'FL26 Mod Studio/FL26ModStudio.exe'
    montar_cadastros(mundo,editor,palco,novos,fontes,pais=151,modelo=73564,rotulo=ROTULO,
                     bases_atletas={t['id']:(b,b) for t,b in zip(novos,livres,strict=False)},
                     indices_cadastro={t['id']:i for t,i in zip(novos,indices,strict=False)},
                     federacao='LINFA / provincial de Arequipa 2026')
    banco=table_dir(palco)
    comps,regs,entradas=[index(banco/(n+'.bin'),n) for n in TABELAS]
    check(CID not in comps and not {A,B,HEX,CHAVE}&regs.keys(),'CID ou RID de Arequipa já ocupado')
    row=bytearray(comps[833])
    row[5],row[7]=CID&255,CID>>8
    row[8:]=b'PERU_PROV_AREQUIPA'.ljust(len(row)-8,b'\0')
    comps[CID]=bytes(row)
    for rid,modelo,n in ((A,63015,20),(B,63015,20),(HEX,63015,6),(CHAVE,64039,20)):
        row=bytearray(regs[modelo]);struct.pack_into('<4H',row,0,0,rid,0,0)
        row[8],row[2320]=CID&255,CID>>8;row[11]=(row[11]&192)|n
        row[20:135]=NOME.encode().ljust(115,b'\0')
        regs[rid]=bytes(row)
    modelo=next(r for r in entradas.values() if cid(r,8,11)==833)
    base=max(entradas)
    for i,tid in enumerate(dados['inscritos'],1):
        row=bytearray(modelo);row[8],row[9],row[11]=CID&255,i,CID>>8
        struct.pack_into('<II',row,0,tid,base+i);entradas[base+i]=bytes(row)
    for n,t in zip(TABELAS,(comps,regs,entradas),strict=True):
        p=banco/(n+'.bin');p.write_bytes(empacotar(p,[t[k] for k in sorted(t)]))
    p=palco/'fl26world.txt';p.write_bytes(receita(p.read_bytes(),edicao,dados))


def testar_cadeia(fonte,edicao,dados,anos=(2026,)):
    _,cfgs,vetores,_=grades(edicao,dados)
    nums=[]
    for i,v in enumerate(vetores):
        nums.extend((len(v),*v))
        if i<2: nums.extend((len(cfgs[i]),*cfgs[i]))
    nums.extend(AREQUIPA['campo'])
    ids=dados['ids']
    jogos=[j for grupo in dados['grupos'] for rodada in grupo['rodadas'] for j in rodada]
    jogos.extend(j for s in edicao['segunda_fase'] for j in (s['ida'],s['volta']))
    jogos.extend(edicao['terceira_fase']['jogos'])
    jogos.extend(j for _,rodada in edicao['liguilla_final']['rodadas'] for j in rodada)
    check(len(jogos)==100,'Replay completo de Arequipa ausente')
    nums.extend(x for a,xg,yg,b in jogos for x in (ids[a],ids[b],xg,yg))
    with TemporaryDirectory(dir=fonte.parent) as temp:
        t=Path(temp);src=t/'fonte';exe=t/'arequipa.exe'
        preparar_fonte(fonte,src,{
            'fl26swiss.c':{'static void orc_list(uint16_t reg, const uint32_t* cl, unsigned n)':
                           'lista(reg,cl,n);return;'},
            'copa_peru_runtime.h':{'static void cperu_listar(uint16_t r,const uint32_t* campo,unsigned n)':
                                   'lista(r,campo,n);return;'},
            'brasil_engine.h':{'static uint32_t br_registered_team(uint32_t id)':'return id<<14;'},
        })
        p=src/'brasil_engine.h';s=p.read_text('utf8')
        a=s.index('static int br_make_kind_dates(');b=s.index('static int br_make_kind(',a)
        gerador=s[a:b]
        for antigo,novo in (('(kc_create_fn)(uintptr_t)(g_base + CREATE_RVA)','criar_areq'),
                            ('((kc_sched_fn)(uintptr_t)(g_base + KC_SCHED_RVA))','agendar_areq'),
                            ('br_managed_field(reg, cl, n);','')):
            check(antigo in gerador,'Ponto do escritor de Arequipa divergente')
            gerador=gerador.replace(antigo,novo)
        p.write_text(s[:a]+gerador+s[b:],'utf8')
        subprocess.run([ZIG,'cc','-O2','-UNDEBUG','-fno-sanitize=undefined','-I',src,
                        DIR/'test_arequipa_provincial.c','-o',exe,'-lkernel32'],check=True)
        entrada=' '.join(map(str,nums))
        return '\n'.join(subprocess.check_output([exe,str(ano)],input=entrada,encoding='utf8',cwd=t).strip()
                         for ano in anos)


def validar(candidata,palco,fonte,join,edicao,dados):
    sider=candidata/'SiderAddons';tmp=palco/'Conferencia';conf=candidata/'Conferencia/ordem2'
    raw=(palco/'fl26world.txt').read_bytes()
    banco=validate(sider/'livecpk/_FL26Brasil',palco)
    blocos,_,vetores,_=grades(edicao,dados)
    lidos=ler_blocos(join,palco,blocos,sider/'modules/brasil_config.lua')
    check([t for r in lidos for t in r[6:]]==dados['inscritos'],'Campo da provincial relido diverge')
    dll=fonte/'fl26brasil.dll'
    raw_lua=leitor((sider/'modules/brasil_config.lua').read_bytes())
    testar_leitor(raw_lua)
    controle=conferir(dll,raw)
    with TemporaryDirectory(dir=palco.parent) as temp:
        t=Path(temp);exe=t/'mandos.exe'
        loader=t/'brasil_config.lua';loader.write_bytes(raw_lua)
        blocos_lidos=testar_carga(join,palco,loader,dll)
        check(blocos_lidos==sum(l.startswith(b'fieldblock ') for l in raw.splitlines()),
              'Leitor Lua da composição perdeu algum campo')
        subprocess.run([ZIG,'cc','-O2','-UNDEBUG','-I',fonte,DIR/'prova_peru.c','-o',exe],check=True)
        for v in vetores:
            subprocess.run([exe,str(v[0])],input=' '.join(map(str,v)),encoding='utf8',check=True)
    replay=testar_cadeia(fonte,edicao,dados)
    print(replay,flush=True)
    verificado={'edicao':2026,'cid':CID,'campos':blocos,'rids':[A,B,CHAVE,HEX],'replay':replay,
                'vagas':ROTA,'inscritos':dados['inscritos'],'fuentes':edicao['fontes'],
                'mandos_e_placares_de_referencia':100,'banco':banco['registros'],'leitura':controle,
                'blocos_lidos_pelo_lua':blocos_lidos,
                'fontes_da_programacao':PROGRAMACAO,
                'mandos_alternativos':'O sorteio de carreira usa as janelas da edição com mandos nominais.',
                'decisao_disciplinar':'A ida 1–3 e o 1–1 anterior à suspensão dão a mesma vaga a Carilsa '
                                      'no replay. O ato 008-2026-CDLPFA não vale para partidas novas.'}
    (tmp/'arequipa-provincial-integracao.json').write_text(json.dumps(verificado,ensure_ascii=False,indent=1)+'\n','utf8')
    hash_receita=sha256(raw).hexdigest();hash_dll=sha256(dll.read_bytes()).hexdigest()
    for nome in ('copa-peru-departamentos.json','copa-peru-tabelas.json','referencia-selecoes-2026.json'):
        rel=json.loads((conf/nome).read_bytes())
        rel['sha256_receita']=hash_receita
        if nome.startswith('copa-peru'): rel['sha256_dll']=hash_dll
        (tmp/nome).write_text(json.dumps(rel,ensure_ascii=False,indent=1)+'\n','utf8')
    return verificado


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for nome in ('candidata','palco','origem','fonte','join','evidencia'):
        p.add_argument(nome,type=lambda v:Path(v).resolve())
    p.add_argument('--publicar',action='store_true')
    p.add_argument('--conferir',action='store_true')
    p.add_argument('--so-fonte',action='store_true')
    p.add_argument('--refinar-calendario',action='store_true')
    a=p.parse_args()
    dados=[json.loads((a.evidencia/n).read_bytes()) for n in ('arequipa-provincial-2026.json','conciliacao-banco.json')]
    edicao,conciliacao=dados
    temporada=dadostemporada(*dados)
    if a.publicar:
        print(publicar(a.candidata,a.palco,a.fonte,a.origem))
    elif a.so_fonte:
        compor(a.origem,a.fonte,temporada)
    else:
        if not a.fonte.exists(): compor(a.origem,a.fonte,temporada)
        if not a.conferir: montar(a.candidata,a.palco,edicao,conciliacao,temporada)
        if a.refinar_calendario:
            f=a.palco/'fl26world.txt';raw=f.read_bytes()
            linhas=raw.decode('utf8').splitlines()
            calendario_grupos(linhas,temporada)
            sep='\r\n' if b'\r\n' in raw else '\n'
            f.write_bytes((sep.join(linhas)+sep).encode('utf8'))
        print(validar(a.candidata,a.palco,a.fonte,a.join,edicao,temporada))
        shutil.copy2(a.evidencia/'conciliacao-banco.json',
                     a.palco/'Conferencia/arequipa-provincial-conciliacao.json')
