"""Confere a Copa de la Liga desde a inscrição até o fechamento da carreira."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from copa_liga_ec_integrar import CAMPO, DIR, PROJECT, ZIG, diretivas

sys.path.insert(0,str(DIR/'uruguai'))
from test_nativo import preparar_fonte


def testar(fonte,pasta):
    src=pasta/'fonte'
    preparar_fonte(fonte,src,{
        'fl26swiss.c':{
            'static char start_stage(void* started, uint16_t id)':'return iniciar(id);',
            'static void orc_list(uint16_t reg, const uint32_t* cl, unsigned n)':'lista(reg,cl,n);return;',
            'static int rec_day(unsigned char* blk, uint16_t id)':'return id<=qtd?(int)dates[id]:-1;',
        },
        'brasil_engine.h':{'static uint32_t br_registered_team(uint32_t id)':'return id<<14;'},
    })
    p=src/'brasil_regional.h';s=p.read_text('utf8');i=s.index('static void brreg_tick(void)\n{')
    a='((regall_fn)(uintptr_t)(g_base + REGALL_RVA))(0, &list);'
    assert s[i:].count(a)==1
    p.write_text(s[:i]+s[i:].replace(a,'registrar(id);'),'utf8')
    exe=pasta/'copa-liga.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',src,DIR/'test_copa_liga_ec.c','-o',exe,'-lkernel32'],check=True)
    g,r=diretivas()
    entrada=[len(g),*g,len(r),*r,*(t for grupo in CAMPO for t in grupo)]
    subprocess.run([exe],input=' '.join(map(str,entrada)),text=True,check=True,cwd=pasta)


if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/equador-2027') as tmp:
        testar(Path(sys.argv[1]).resolve(strict=True),Path(tmp))
