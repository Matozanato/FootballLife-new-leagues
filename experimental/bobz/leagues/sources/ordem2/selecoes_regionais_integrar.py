"""Integra as seleções regionais e testa a carga pelo leitor Lua da candidata."""
import argparse
from collections import defaultdict
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from abertura import PROJECT, check, index, table_dir
from brasil.adesao_paulista import gravar
from bezinha.montar import texto
from interligas import EDICAO as UFI
from procedurais import TAG

DIR=Path(__file__).resolve().parent
ZIG=PROJECT/'.work/zig-0.15.2/ziglang/zig.exe'


def trocar(raw, antes, depois):
    check(raw.count(antes)==1,'Composição regional encontrou uma âncora divergente')
    return raw.replace(antes,depois)


def compilar(origem,fonte):
    shutil.copytree(origem,fonte,ignore=shutil.ignore_patterns('*.dll','*.exe','*.lib','*.o'))
    for nome in ('selecoes_regionais_runtime.h','selecoes_regionais_elenco.h'):
        shutil.copy2(DIR/nome,fonte/nome)
    p=fonte/'brasil_engine.h'
    s=p.read_text('utf8')
    p.write_text(trocar(s,'static void brasil_tick(void)\n{',
        '#include "selecoes_regionais_runtime.h"\n\nstatic void brasil_tick(void)\n{\n  sr_tick();'),'utf8')
    separar_estado(fonte)
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


def separar_estado(fonte):
    p=fonte/'fl26swiss.c'
    s=p.read_text('utf8')
    guarda='if (an - day < 120 && !(built >= 0 && best[k].gdate >= built))'
    p.write_text(trocar(s,guarda,guarda.replace('if (','if (!sr_estado(best[k].reg) && ',1)),'utf8')


def dia(s):
    d=date.fromisoformat(s)
    return (d-date(d.year,1,1)).days


def configuracao(mapa,ofi,ufi):
    competicoes=mapa['competitions']
    o,p=(competicoes[k]['teams'] for k in ('ofi','ufi'))
    mandos_ofi=[o['Salto Capital'],o['Maldonado Capital'],dia('2026-04-11'),dia('2026-04-18')]
    mandos_ufi=[[p[a],p[b],dia(x),dia(y)] for _,a,b,x,y,*_ in UFI['series']]
    afiliados=defaultdict(list)
    for row in ofi['clubes']:
        afiliados[o[row['setor']]].append(row['team_id'])
    for row in ufi['clubes_com_filiacao_documentada']:
        liga=row.get('nome_na_chave')
        if liga in p:
            afiliados[p[liga]].append(row['team_id'])
    # A fase fica em referência enquanto faltarem elegibilidade e resultados de fases anteriores.
    fases=[[878,64093,2026,54,0,1,*mandos_ofi],
           [879,64091,2026,50,0,16,*(v for linha in mandos_ufi for v in linha)]]
    filiacoes=[[tid,len(afiliados[tid]),*sorted(afiliados[tid])] for tid in sorted(mapa['nopool'])]
    return filiacoes,fases


def preparar(candidata,registro,palco,ofi,ufi):
    shutil.copytree(registro,palco)
    mapa=json.loads((registro/'selecoes-regionais.json').read_bytes())
    filiacoes,fases=configuracao(mapa,json.loads(ofi.read_bytes()),json.loads(ufi.read_bytes()))
    world=palco/'fl26world.txt'
    raw=world.read_bytes()
    sep=b'\r\n' if b'\r\n' in raw else b'\n'
    banco=table_dir(candidata/'SiderAddons/livecpk/_FL26Brasil')
    marcados=sorted(pid for pid,row in index(banco/'Player.bin','Player').items() if texto(row,68,61).endswith(TAG))
    procedurais=[marcados[i:i+512] for i in range(0,len(marcados),512)]
    linhas=[('xline fl26_swiss_sr_'+nome+' '+' '.join(map(str,v))).encode()
            for nome,vetores in (('procedurais',procedurais),('filiacao',filiacoes),('fase',fases)) for v in vetores]
    world.write_bytes(raw.rstrip(b'\r\n')+sep+sep.join(linhas)+sep)
    m=candidata/'SiderAddons/modules/brasil_config.lua'
    lua=m.read_bytes()
    lua_nl=b'\r\n' if b'\r\n' in lua else b'\n'
    lua=trocar(lua,b'local swiss_exports = {'+lua_nl,
               b'local swiss_exports = {'+lua_nl+
               b'    fl26_swiss_sr_filiacao = true, fl26_swiss_sr_fase = true, fl26_swiss_sr_procedurais = true,'+lua_nl)
    lua=trocar(lua,b'            local key = symbol'+lua_nl,b'            local key = symbol'+lua_nl+
               b'            if symbol:match("^fl26_swiss_sr_") then key = symbol .. ":" .. data[1] end'+lua_nl)
    (palco/'brasil_config.lua').write_bytes(lua)
    mapa['squads']={'filiacoes':filiacoes,'procedurais_com_marcador':len(marcados),
                    'ato':'Projeção offline. Ativações das duas fases ficam desabilitadas.'}
    mapa['fixtures']={'vetores':fases,'total':34,'ofi':'Final de referência de 11 e 18 de abril de 2026.',
                     'ufi':'Primeira rodada interdepartamental de 2026/27, incluindo as divergências do dossiê.',
                     'fonte_final_ofi':'https://www.youtube.com/watch?v=KOL3GJxEAFg'}
    (palco/'selecoes-regionais.json').write_text(json.dumps(mapa,ensure_ascii=False,indent=2)+'\n','utf8')
    return mapa


def conferir(candidata,palco,fonte,join):
    sys.path.insert(0,str(PROJECT/'expansao/piramides'))
    from test_campos_seriados import testar_carga
    mapas=json.loads((palco/'selecoes-regionais.json').read_bytes())
    blocos=testar_carga(join,palco,palco/'brasil_config.lua',fonte/'fl26brasil.dll')
    check(blocos==98,'Total de blocos da composição regional divergente')
    testar_nativo(mapas,fonte)
    origem=table_dir(candidata/'SiderAddons/livecpk/_FL26Brasil')
    db=table_dir(palco)
    pids=index(origem/'Player.bin','Player')
    for n in ('Player.bin','PlayerAssignment.bin'):
        if (db/n).is_file(): check((db/n).read_bytes()==(origem/n).read_bytes(),n+' mudou')
    check(not set(mapas['nopool'])&{t for t,row in index(db/'Team.bin','Team').items() if row[83]&128},
          'Seleção da OFI/UFI entrou no cadastro FIFA')
    check(set(range(65360,65427)).isdisjoint(index(db/'CompetitionRegulation.bin','CompetitionRegulation')),
          'Faixa privada das convocações ocupada por um torneio')
    check(len(pids)>0,'Banco de atletas ausente')
    return blocos


def testar_nativo(mapas,fonte,eliminatorias=None):
    vetores=mapas['fixtures']['vetores']
    entrada=' '.join(str(k) for v in vetores for k in (len(v),*v))
    if eliminatorias is not None:
        ids = mapas['competitions']['ofi']['teams']
        jogos=eliminatorias['jogos']
        series=[]
        for a,b in zip(jogos[::2],jogos[1::2],strict=True):
            check((a['mandante'],a['visitante'])==(b['visitante'],b['mandante']) and a['data']<b['data'],
                  'Mandos ou datas da eliminatória OFI fora de ordem')
            series.append((ids[a['mandante']],ids[a['visitante']],dia(a['data']),dia(b['data'])))
        entrada+=' '+str(len(series))+' '+' '.join(str(x) for s in series for x in s)
    with TemporaryDirectory(dir=PROJECT/'.work') as temp:
        laboratorio=Path(temp)
        motor=(fonte/'brasil_engine.h').read_text('utf8')
        a=motor.index('static int br_round_legs(')
        b=motor.index('static int br_round_complete(',a)
        c=motor.index('static int br_make_kind_dates(')
        d=motor.index('static int br_make_kind(',c)
        (laboratorio/'agenda_regional_prova.h').write_text(motor[a:b]+motor[c:d],'utf8')
        copa=(fonte/'copa_chile_nacional_runtime.h').read_text('utf8')
        a=copa.index('static void chcup_agendar(')
        b=copa.index('static uint32_t chcup_campeao(',a)
        (laboratorio/'agendador_regional_prova.h').write_text(copa[a:b],'utf8')
        agenda=[laboratorio/'estado.bin',*(['ofi'] if eliminatorias is not None else [])]
        for nome,args,dados in (('runtime',[],None),('agenda',agenda,entrada)):
            executavel=laboratorio/(nome+'.exe')
            subprocess.run([ZIG,'cc','-O2','-UNDEBUG','-I',laboratorio,
                            DIR/f'test_selecoes_regionais_{nome}.c','-o',executavel],check=True)
            subprocess.run([executavel,*args],input=dados,encoding='utf8',check=True)


def conferir_series_ofi(cal, mapa, fonte):
    ofi=mapa['competitions']['ofi']
    grupos={g['rid']:g for g in ofi['groups']}
    check(cal['cid']==ofi['cid'] and cal['edicao']==2026 and
          {g['rid'] for g in cal['grupos']}==grupos.keys() and len(cal['grupos'])==9,
          'Séries OFI não correspondem às inscrições')
    grades,wo=[],0
    for g in cal['grupos']:
        r=g['rid']
        campo={ofi['teams'][n] for n in g['setores']}
        check(campo==set(grupos[r]['teams']),'Mandos fora do campo OFI')
        n=len(campo)
        turnos=g['turnos']
        rodadas=turnos*(n-1+n%2)
        jogos=g['jogos']
        flags=256|(512 if turnos==2 else 0)|(1024 if n%2 else 0)
        grade=[r,flags|n,rodadas,len(jogos)]
        check(len(jogos)==turnos*n*(n-1)//2,'Série OFI tem campo incompleto')
        for j in jogos:
            a,b=j['tid_mandante'],j['tid_visitante']
            marcado=j['situacao']!='disputado'
            check(a in campo and b in campo and j['dia']==dia(j['data']) and
                  j['ofi']['data']==j['data'] and (j['data_jogada'] is None)==marcado,
                  'Data, mando ou decisão administrativa OFI divergente')
            wo+=marcado
            grade.extend((j['rodada'],a,b))
        grades.append(grade)
    check(sum(g[3] for g in grades)==94 and wo==1,'Cobertura de jogos OFI divergente')
    with TemporaryDirectory(dir=PROJECT/'.work') as temp:
        exe=Path(temp)/'grade.exe'
        subprocess.run([ZIG,'cc','-O2','-UNDEBUG','-I',fonte,DIR/'prova_peru.c','-o',exe],check=True)
        for g in grades:
            subprocess.run([exe,str(g[0])],input=' '.join(map(str,g)),encoding='utf8',check=True)
    return '94 confrontos, nove séries, 93 disputados e um W.O. de referência'


def publicar(candidata,palco,origem,fonte):
    s=candidata/'SiderAddons'
    m=s/'livecpk/_FL26Brasil'
    mod=s/'modules'
    pack=candidata/'FL26 Mod Studio/pack/modules'
    conf=candidata/'Conferencia/ordem2'
    rel=conf/'selecoes-regionais.json'
    check(candidata.name.startswith('Ordem 2') and not rel.exists(),'Selecione a candidata anterior às seleções')
    anterior=(origem/'fl26brasil.dll').read_bytes()
    check((mod/'fl26brasil.dll').read_bytes()==(pack/'fl26brasil.dll').read_bytes()==anterior,
          'Mudança concorrente na DLL de origem')
    banco=table_dir(palco)
    arquivos={table_dir(m)/p.name:p.read_bytes() for p in banco.glob('*.bin')}
    raw=(palco/'fl26world.txt').read_bytes()
    arquivos.update(dict.fromkeys((m/'fl26world.txt', mod/'fl26world.txt'),raw))
    arquivos.update(dict.fromkeys((mod/'brasil_config.lua',pack/'brasil_config.lua'),
                                   (palco/'brasil_config.lua').read_bytes()))
    dll=(fonte/'fl26brasil.dll').read_bytes()
    arquivos.update(dict.fromkeys((mod/'fl26brasil.dll',pack/'fl26brasil.dll'),dll))
    for nome in ('copa-peru-departamentos','copa-peru-tabelas'):
        r=conf/(nome+'.json')
        info=json.loads(r.read_bytes())
        info['sha256_receita']=sha256(raw).hexdigest()
        info['sha256_dll']=sha256(dll).hexdigest()
        arquivos[r]=(json.dumps(info,ensure_ascii=False,indent=2)+'\n').encode()
    arquivos[rel]=(palco/rel.name).read_bytes()
    return len(gravar(arquivos,{p:p.read_bytes() if p.is_file() else None for p in arquivos}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for nome in ('candidata','registro','palco','origem','fonte','join','ofi','ufi'):
        p.add_argument(nome,type=Path)
    p.add_argument('--publicar',action='store_true')
    a=p.parse_args()
    if not (a.fonte/'fl26brasil.dll').is_file():
        compilar(a.origem.resolve(),a.fonte.resolve())
    if not a.palco.is_dir():
        preparar(a.candidata,a.registro,a.palco,a.ofi,a.ufi)
    print(f'{conferir(a.candidata,a.palco,a.fonte,a.join)} blocos de inscrição na carga composta.')
    if a.publicar:
        print(f'{publicar(a.candidata,a.palco,a.origem,a.fonte)} arquivos aplicados.')
