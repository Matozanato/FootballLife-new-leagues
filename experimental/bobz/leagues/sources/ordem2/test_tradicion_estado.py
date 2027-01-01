"""Testa a retenção de outubro a dezembro com o leitor nativo da candidata."""
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from abertura import PROJECT
from tradicion_copera import EDICAO, apurar, cabecalho, classificar, conferir, simular
from tradicion_copera_clubes import IDS

DIR=Path(__file__).resolve().parent
sys.path.insert(0,str(DIR/'uruguai'))
from test_nativo import preparar_fonte, ZIG


def testar(fonte,pasta):
    src=pasta/'fontes'
    preparar_fonte(fonte,src,{'fl26swiss.c':{
        'static int abs_day(void)':'return year_test*365+day_test+ajuste;',
        'static int game_date(void)':'return year_test*365+day_test;',
        'static uint32_t state_user(void)':'return 79720u<<14;',
        'static const char* state_path(void)':'return "tradicion.estado";',
        'static void state_store(void)':'/* usa a escrita real no diretório temporário */',
        'static void state_sync(void)':'/* usa a leitura real no diretório temporário */',
    },'brasil_regional.h':{
        'static int brreg_schedule_dates(uint16_t reg, uint8_t kind, uint32_t* field, unsigned ties,\n'
        '                          int year, int today_idx, int first, int second, int latest, const char* label,\n'
        '                          const uint16_t requested[][2])':
        'return agendar_test(reg,kind,field,ties,year,today_idx,first,second,latest,requested);',
    }})
    ids=IDS
    (src/'tradicion_dados.h').write_text(cabecalho(ids),'utf8')
    shutil.copy2(DIR/'tradicion_estado.h',src)
    h=(DIR/'tradicion_runtime.h').read_text('utf8')
    a='static void tc_listar(uint16_t rid,const uint32_t* campo,unsigned n)\n{'
    assert h.count(a)==1
    (src/'tradicion_runtime.h').write_text(h.replace(a,a+'\n  inscricao_test(rid,campo,n);return;'),'utf8')
    exe=pasta/'tradicion-estado.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',src,DIR/'test_tradicion_estado.c','-o',exe,'-lkernel32'],check=True)
    conferir()
    for variante in range(2):
        proj=simular(EDICAO['jogos'],variante)
        placares=[v for _,g,d,a,b,x,y,_ in proj for v in (g,ids[a],ids[b],x,y)]
        anterior=apurar(EDICAO['grupos'],[j for j in proj if j[2][:4]=='2026'])
        final=apurar(EDICAO['grupos'],proj)
        totais=[v for t in ids for etapa in (anterior,final) for v in etapa[t]]
        grupo=classificar(EDICAO['grupos'],final)
        esperado=[ids[t] for times in grupo['quartas'] for t in times]
        esperado.extend(ids[t] for t in grupo['retornos_liga_origem'])
        sessao=pasta/str(variante)
        sessao.mkdir()
        subprocess.run([exe,str(variante)],input=' '.join(map(str,placares+totais+esperado)),
                       text=True,cwd=sessao,check=True)


if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/peru-tradicion') as tmp:
        testar(Path(sys.argv[1]).resolve(strict=True),Path(tmp))
