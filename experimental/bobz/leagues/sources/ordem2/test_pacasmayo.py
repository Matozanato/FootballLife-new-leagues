"""Reproduz Pacasmayo em 2026 e testa a carreira projetada de 2027."""
from datetime import date
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from abertura import check
from caliente_integrar import DIR, ZIG
from copa_peru_pacasmayo import RECEITA, REFERENCIA
from selecoes_regionais_integrar import trocar


def trocar_arquivo(path,antigo,novo):
    path.write_text(trocar(path.read_text('utf8'),antigo,novo),'utf8')


def preparar_dados(world,path):
    regras=json.loads(RECEITA.read_bytes())
    historico=json.loads(REFERENCIA.read_bytes())
    clube=dict(zip((c[0] for c in historico['clubes']),regras['campo_fl26join'],strict=True))
    linhas=world.read_text('utf8').splitlines()
    def vetor(prefixo):
        [l]=[l.split()[2:] for l in linhas if l.startswith(prefixo+' ')]
        return list(map(int,l))
    pac_grade=vetor('xline fl26_swiss_brgrid 63084')
    lib_grade=vetor('xline fl26_swiss_brgrid 63021')
    lib_config=vetor('xline fl26_swiss_brregional 63021 64045 2026')
    lib_rota=vetor('xline fl26_swiss_peru_etapa 2026 3 2 63021')
    pac_rota=vetor('xline fl26_swiss_peru_etapa 2026 2 2 63084')
    pac_config=vetor('xline fl26_swiss_brregional 63084 64108 2026')
    for regra in (pac_rota,lib_rota):
        check('xline fl26_swiss_peru_etapa 2027 '+' '.join(map(str,regra[1:])) in linhas,'Rota 2027 ausente')
    for regra in (pac_config,lib_config):
        check('xline fl26_swiss_brregional '+' '.join(map(str,[*regra[:2],2027,*regra[3:]])) in linhas,
              'Regulamento 2027 ausente')
    def partida(jogo,data_nominal=None):
        d,a,b,x,y=jogo
        return [date.fromisoformat(d or data_nominal).timetuple().tm_yday-1,clube[a],clube[b],x,y]
    dados={
        'pac_campo':regras['campo_fl26join'],'pac_grade':pac_grade,
        'pac_grupo':[partida(j,r.get('data_nominal')) for r in historico['fase_inicial'] for j in r['jogos']],
        'pac_ordem':[clube[t[0]] for t in historico['tabela_final']],
        'pac_quartas':[partida(j) for serie in historico['quartas'] for j in serie['jogos']],
        'pac_finais':[partida(j) for serie in historico['finais'] for j in serie['jogos']],
        'pac_referencia':regras['vetor_ato_2026'],'pac_carreira':pac_config,'pac_rota':pac_rota,
        'lib_campo':[79128,79119,*range(79886,79900)],'lib_grade':lib_grade,
        'lib_config':lib_config,'lib_rota':lib_rota,
    }
    out=[f'#define {k} {v}u' for k,v in clube.items()]
    for nome,valores in dados.items():
        if isinstance(valores[0],list):
            jogos=','.join('{'+','.join(map(str,j))+'}' for j in valores)
            out.append(f'static const uint32_t {nome}[][5]={{{jogos}}};')
        else:
            out.append(f'static const uint32_t {nome}[]={{{','.join(map(str,valores))}}};')
    path.write_text('\n'.join(out)+'\n','utf8')


def preparar(fonte,src):
    shutil.copytree(fonte,src,dirs_exist_ok=True,ignore=shutil.ignore_patterns('*.dll','*.lib'))
    stubs={
        'fl26swiss.c':{
            'static unsigned char* get_rec(uint16_t id)':'return reg_test(id);',
            'static unsigned char* orc_blk(void)':'return block_test;',
            'static unsigned char* ko_round(uint16_t reg, uint32_t kind)':'return round_test(reg,kind);',
            'static unsigned char* ko_match(uint16_t id)':'return match_test(id);',
            'static unsigned char* team_array(uint32_t* n)':'*n=0;return NULL;',
            'static int orc_cal_year(void)':'return year_test;',
            'static int today(void)':'return day_test;',
            'static int abs_day(void)':'return year_test*365+day_test;',
            'static void sched_rebuild(const char* why)':'return;',
            'static void state_store(void)':'return;',
            'static void state_sync(void)':'return;',
            'static void orc_list(uint16_t reg, const uint32_t* cl, unsigned n)':'lista(reg,cl,n);return;',
        },
        'brasil_engine.h':{
            'static unsigned char* br_matches(uint32_t* cap)':'return matches_test(cap);',
            'static uint32_t br_registered_team(uint32_t id)':'return id<<14;',
            'static void br_managed_field(uint16_t reg, uint32_t* clubs, unsigned n)':'return;',
        },
        'brasil_regional.h':{
            'static void brreg_register(uint16_t reg, int year, const char* label)':'return;',
        },
        'copa_peru_runtime.h':{
            'static void cperu_listar(uint16_t r,const uint32_t* campo,unsigned n)':'lista(r,campo,n);return;',
        },
    }
    for nome,funcoes in stubs.items():
        p=src/nome
        for signature,body in funcoes.items():
            anchor=signature+(' {' if 'orc_cal_year' in signature else '\n{')
            trocar_arquivo(p,anchor,anchor+'\n  '+body)
    path=src/'brasil_engine.h'
    texto=path.read_text('utf8')
    a=texto.index('static int br_make_kind_dates(')
    b=texto.index('static int br_make_kind(',a)
    old=texto[a:b]
    new=old.replace('(kc_create_fn)(uintptr_t)(g_base + CREATE_RVA)','criar_pac').replace(
        '((kc_sched_fn)(uintptr_t)(g_base + KC_SCHED_RVA))','agendar_pac')
    assert new!=old
    trocar_arquivo(path,old,new)
    path=src/'brasil_regional.h'
    texto=path.read_text('utf8')
    a=texto.index('  for(int i=0;i<brreg_count;i++)',texto.index('static void brreg_tick(void)\n{'))
    b=texto.index('  for (int i = 0; i < brreg_count; i++) {',a)
    trocar_arquivo(path,texto[a:b],'  pe_local_tick(year,day);\n')

def testar(fonte,world):
    with TemporaryDirectory(dir=fonte.parent) as tmp:
        pasta=Path(tmp)
        preparar_dados(world,pasta/'pacasmayo_fixture.h')
        preparar(fonte,pasta)
        exe=pasta/'pacasmayo.exe'
        subprocess.run([ZIG,'cc','-O0','-UNDEBUG','-fno-sanitize=undefined','-I',pasta,
                        DIR/'test_pacasmayo.c','-o',exe,'-lkernel32'],check=True)
        return [subprocess.check_output([exe,str(ano),str(carreira)],encoding='utf8').strip()
                for ano,carreira in ((2026,0),(2026,1),(2027,1))]
