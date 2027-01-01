"""Confere a retenção da virada peruana e a formação dos campos em C."""
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from abertura import PROJECT
from caliente_integrar import DIR, ZIG
from copa_peru_clubes import IDS as COPA
from liga2_carreira import IDS as LIGA2, configurar
from liga3_banco import grupos
from liga3_clubes import IDS as LIGA3
from peru_inferiores import conferir
from tradicion_copera_clubes import IDS as TRADICION

sys.path.insert(0,str(DIR/'uruguai'))
from test_nativo import preparar_fonte


def testar(fonte,pasta):
    src=pasta/'fontes'
    preparar_fonte(fonte,src,{
        'fl26swiss.c':{
            'static int abs_day(void)':'return year_test*365+day_test;',
            'static int game_date(void)':'return year_test*365+day_test;',
            'static uint32_t state_user(void)':'return 73564u<<14;',
            'static const char* state_path(void)':'return "peru.estado";',
            'static void state_store(void)':'/* ensaio com gravação em diretório isolado */',
            'static void state_sync(void)':'/* ensaio com leitura de disco */',
            'static void orc_list(uint16_t reg, const uint32_t* cl, unsigned n)':'pe_test_store(reg,cl,n);return;',
        },
        'brasil_engine.h':{'static uint32_t br_registered_team(uint32_t id)':'return pe_test_handle(id);'},
        'liga2_finais.h':{'__declspec(dllexport) int fl26_swiss_pe2_fechamento(int ano,uint32_t* ids,int cap)':
                         'return pe_test_read(0,ano,ids,cap);'},
        'liga3_runtime.h':{'__declspec(dllexport) int fl26_swiss_liga3_movimentos(int ano,uint32_t* out,int cap)':
                           'return pe_test_read(1,ano,out,cap);'},
        'copa_peru_runtime.h':{'__declspec(dllexport) int fl26_swiss_copa_peru_acessos(int ano,uint32_t* out,int cap)':
                              'return pe_test_read(2,ano,out,cap);'},
    })
    for n in ('peru_inferiores_runtime.h','peru_inferiores_mov.h'):
        shutil.copy2(DIR/n,src)
    exe=pasta/'peru-inferiores.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',src,DIR/'test_peru_inferiores.c','-o',exe,'-lkernel32'],check=True)
    dados=conferir()
    l2=sum(configurar()[0],[])
    l3=sum(grupos(),[])
    for i,(a,b,c,d,e) in enumerate((
        ('Deportivo Ucrania','ADA Cajabamba','Viargoca FC','UNMSM','Municipal de Chacos'),
        ('Pacífico FC SMP','Viargoca FC','ADA Cajabamba','Barranco City','Deportivo Maristas'),
    )):
        v=[*dados['descensos_2026_liga2'],LIGA3[a],*dados['descensos_2026_liga3'],COPA[b],COPA[c]]
        t=[TRADICION[d],TRADICION[e],TRADICION['Chosica FC'],TRADICION['Regatas Lima']]
        ce=dados['cenarios'][i]
        s=pasta/str(i);s.mkdir()
        reserva=iter(dados['descensos_2026_liga3'])
        copa=[next(reserva) if j in v[11:] else j for j in COPA.values()]
        tradicao=[next(reserva) if j==t[0] else j for j in TRADICION.values()]
        elite=[73544,73545,2287,73547,73554,73546,73551,73552,73548,73549,73553,73555,73556,73557,73550,2216,2215,73558]
        entrada=[*l2,*l3,*v,*t,*ce['liga2'],*ce['liga3'],2027,*copa,*tradicao,*elite]
        subprocess.run([exe],input=' '.join(map(str,entrada)),cwd=s,text=True,check=True)


if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/peru-tradicion') as tmp:
        testar(Path(sys.argv[1]).resolve(strict=True),Path(tmp))
