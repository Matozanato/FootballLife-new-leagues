"""Compõe a rotina do Interior e confere as quatro zonas com direitos do Regional e Federal A."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from abertura_argentina import conferir
from bancada_interior import ZONAS, apurar
from capacidade import DIR, PROJECT, check
from caliente_integrar import ZIG


def leitor_interior(raw):
    texto=raw.decode('utf8')
    a='    if cup == 1017 and phase == 51 then'
    sep='\r\n' if b'\r\n' in raw else '\n'
    regra=('    if cup == 64130 and (phase == 51 or phase == 52) then',
           '        penalties = 0',
           '    elseif cup == 64130 and phase == 54 then',
           '        if leg ~= 1 and leg ~= 2 then return end',
           '        penalties = leg == 2 and 1 or 0',
           '    elseif cup == 1017 and phase == 51 then')
    nova=sep.join(regra)
    if texto.count(nova)==1:
        return raw
    check(texto.count(a)==1,'Callback de desempate do Sider divergente')
    return texto.replace(a,nova).encode('utf8')


def testar_leitor(pasta, candidata):
    sys.path.insert(0,str(PROJECT/'.work/ordem2-brasil/lua_vm'))
    sys.path.insert(0,str(PROJECT/'expansao/brasil'))
    from lupa.luajit21 import LuaRuntime
    from test_desempate import conferir as conferir_desempate
    origem=candidata/'SiderAddons/modules/brasil_config.lua'
    raw=leitor_interior(origem.read_bytes())
    p=pasta/origem.name;p.write_bytes(raw)
    assert conferir_desempate(p,True)==26
    lua=LuaRuntime();mod=lua.execute(raw)
    for rid,fase,turno,pen in ((64130,51,1,0),(64130,51,2,0),(64130,52,1,0),(64130,52,2,0),
                              (64130,54,1,0),(64130,54,2,1),(64130,54,None,None),
                              (64130,53,2,None),(64129,54,2,None)):
        ctx=lua.table(tournament_id=rid,match_info=fase,match_leg=turno)
        opt=lua.table(extra_time=1,penalties=1,substitutions=5)
        saida=mod.desempate_regional(ctx,opt)
        if pen is None:
            assert saida is None and opt.extra_time==1 and opt.penalties==1
        else:
            assert saida.extra_time==0 and saida.penalties==pen and saida.substitutions==5
    print('Leitor Sider: nove contextos do Interior e 26 regressões de Copa Verde e Paulista.')


def compor(origem, destino):
    shutil.copytree(origem,destino,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    for nome in ('interior_runtime.h','interior_mov.h'):
        shutil.copy2(DIR/nome,destino)
    for nome,a,b in (
        ('brasil_regional.h','static void trfa_tick(int ano,int dia);',
         'static void trfa_tick(int ano,int dia);\nstatic void ti_tick(int ano,int dia);\nstatic int ti_ativo(void);'),
        ('brasil_regional.h','  trfa_tick(year,day);','  trfa_tick(year,day);\n  ti_tick(year,day);'),
        ('fl26swiss.c','#include "trfa_chaves.h"','#include "trfa_chaves.h"\n#include "interior_runtime.h"'),
        ('fl26swiss.c','  if (trfa_field(comp)) return &trfa_menu;',
         '  if (comp==TI_CID && ti_ativo() && br_reg_matches(TI_GRUPO,orc_cal_year(),NULL)) return &ti_menu;\n'
         '  if (trfa_field(comp)) return &trfa_menu;'),
        ('fl26swiss.c','  if (cfg==&trfa_menu) return trfa_tables();',
         '  if (cfg==&ti_menu) return ti_menu_tabelas(orc_cal_year());\n'
         '  if (cfg==&trfa_menu) return trfa_tables();'),
        ('fl26swiss.c','br_group_config==&pa_menu?"Zona %c"',
         '(br_group_config==&pa_menu || br_group_config==&ti_menu)?"Zona %c"'),
        ('fl26swiss.c','  if (apf_copa_proprio((uint16_t)reg) && reg!=apf_tri_registrando) return 0;',
         '  if (ti_proprio((uint16_t)reg) && reg!=ti_registrando) return 0;\n'
         '  if (apf_copa_proprio((uint16_t)reg) && reg!=apf_tri_registrando) return 0;'),
        ('brasil_engine.h','{64128,64128,64128}};','{64128,64128,64128},{64130,64130,64130}};'),
        ('brasil_engine.h','{54},{51,52,53}};','{54},{51,52,53},{51,52,54}};'),
        ('brasil_engine.h','  if (cp==BR_LOCAL_CP+32 && tc_ativa()) return TC_CHAVE;',
         '  if (cp==BR_LOCAL_CP+33 && ti_ativo()) return 64130;\n'
         '  if (cp==BR_LOCAL_CP+32 && tc_ativa()) return TC_CHAVE;'),
        ('brasil_engine.h','  if (reg==TC_CHAVE && tc_ativa()) return BR_LOCAL_CP+32;',
         '  if (reg==64130 && ti_ativo()) return BR_LOCAL_CP+33;\n'
         '  if (reg==TC_CHAVE && tc_ativa()) return BR_LOCAL_CP+32;'),
        ('brasil_engine.h','cp<=BR_LOCAL_CP+32','cp<=BR_LOCAL_CP+33'),
        ('brasil_engine.h',',2,1,6,1,3};',',2,1,6,1,3,3};'),
    ):
        p=destino/nome;s=p.read_text('utf8');check(s.count(a)==1,'Ponto do Interior divergente em '+nome)
        p.write_text(s.replace(a,b),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=destino,check=True)


def testar(candidata, fonte):
    dados=conferir(candidata,PROJECT/'.work/ordem2-raiz/regional/ensaio-02')
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/regional') as tmp:
        testar_leitor(Path(tmp),candidata)
        exe=Path(tmp)/'interior.exe'
        subprocess.run([ZIG,'cc','-O2','-UNDEBUG','-I',fonte,DIR/'test_interior_runtime.c','-o',exe],check=True)
        nativo=None
        if (fonte/'fl26swiss.c').is_file():
            sys.path.insert(0,str(DIR.parent/'uruguai'))
            from test_nativo import preparar_fonte
            p=Path(tmp)/'fonte';nativo=Path(tmp)/'interior-carreira.exe'
            preparar_fonte(fonte,p,{
                'fl26swiss.c':{
                    'static int rec_day(unsigned char* blk, uint16_t id)':'return id<=qtd?(int)dates[id]:-1;',
                    'static int game_date(void)':'return year_test*365+day_test;',
                    'static uint32_t state_user(void)':'return 71967u<<14;',
                    'static const char* state_path(void)':'return "interior.estado";',
                    'static void state_store(void)':'/* este ensaio usa um arquivo de estado isolado */',
                    'static void state_sync(void)':'/* este ensaio recarrega o arquivo de estado isolado */',
                },
                'brasil_engine.h':{
                    'static uint32_t br_registered_team(uint32_t id)':'return id<<14;',
                    'static int br_make_kind_dates(uint16_t reg, uint8_t kind, uint32_t* cl, unsigned n, uint16_t d1, uint16_t d2,\n'
                    '                              const uint16_t dates[][2], const char* what)':'return cadastrar(reg,kind,cl,n,dates);'},
                'trfa_chaves.h':{
                    '__declspec(dllexport) int fl26_swiss_trfa_abertura(int ano,uint32_t* out,int cap)':'return direitos(0,ano,out,cap);'},
                'federal_a_runtime.h':{
                    '__declspec(dllexport) int fl26_swiss_federal_movimentos(int ano,uint32_t* out,int cap)':'return direitos(1,ano,out,cap);'},
                'interior_runtime.h':{'static void ti_listar(uint16_t rid,uint32_t* v)':'montar(rid,v);return;'},
            })
            subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                            '-I',p,DIR/'test_interior_chaves.c','-o',nativo,'-lkernel32'],check=True)
        for i, c in enumerate(dados['cenarios']):
            zonas=c['zonas_projetadas_interior'];regioes=c['regioes_projetadas_interior']
            agrupados=[t for zona,par in zip(zonas,ZONAS,strict=True) for r in par for t in zona if regioes[t]==r]
            abertura={}
            for a,b,clubes in c['movimentos']:
                abertura.setdefault((a,b),clubes)
            rr=[*abertura['regional','federal_a'],*abertura['regional','interior']]
            ff=[*abertura['federal_a','nacional'],*abertura['federal_a','interior']]
            reg=c['campos']['regional']
            direitos=apurar(zonas,regioes,bool(i))
            ordenados=[t for g in zonas for t in sorted(g,reverse=bool(i))]
            qw=[j[i] for j in direitos['quartas']];ql=[j[1-i] for j in direitos['quartas']]
            entrada=[*agrupados,*rr,*ff,len(reg),*reg,*ordenados,*direitos['classificados'],
                     *direitos['descem_regional'],*qw,*ql]
            subprocess.run([exe],input=' '.join(map(str,entrada)),text=True,check=True)
            if nativo:
                wd=Path(tmp)/str(i);wd.mkdir()
                numeros=[i,*agrupados,*rr,*ff,len(reg),*reg]
                subprocess.run([nativo],cwd=wd,input=' '.join(map(str,numeros)),text=True,check=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('origem',type=Path);p.add_argument('destino',type=Path)
    p.add_argument('--teste',type=Path,help='candidata portátil')
    a=p.parse_args()
    if a.teste:
        testar(a.teste.resolve(strict=True),a.destino.resolve(strict=True))
    else:
        compor(a.origem.resolve(strict=True),a.destino.resolve())
