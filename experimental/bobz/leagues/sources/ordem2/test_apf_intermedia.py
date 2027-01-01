"""Exercita os direitos de acesso e a virada das três listas paraguaias."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from apf_intermedia_virada import DIR, EDICAO, PROJECT, ZIG, grades
from apf_honor_integrar import grade
from apf_nacional_b_clubes import EDICAO as UFI, IDS

sys.path.insert(0,str(DIR/'uruguai'))
from test_nativo import preparar_fonte


def testar(fonte,join,pasta):
    src=pasta/'fonte';preparar_fonte(fonte,src,{'fl26swiss.c':{
        'static int rec_day(unsigned char* blk, uint16_t id)':'return -1;',
        'static int abs_day(void)':'return (year_test-2026)*365+day_test;'}})
    exe=pasta/'virada.exe';mandos=pasta/'mandos.exe'
    odd=['-DAPF_IMPAR_QA'] if 'fl26_swiss_apf_intermedia_impar' in (fonte/'apf_intermedia_runtime.h').read_text('utf8') else []
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined','-I',src,'-I',join,
                    *odd,DIR/'test_apf_intermedia.c','-o',exe,'-lkernel32'],check=True)
    g,_,_=grade();b=EDICAO['b'];inter=EDICAO['intermedia']
    campo_ufi=[IDS[t] for grupo in UFI['grupos'] for t in grupo['campo']]
    entrada=[len(g),*g,*b['campo'],*inter['campo'],*campo_ufi]
    entrada.extend(v for _,a,b,_,x,y in b['jogos'] for v in (a,b,x,y))
    subprocess.run([exe],input=' '.join(map(str,entrada)),text=True,check=True,cwd=pasta)
    impar=pasta/'impar.exe'
    subprocess.run([ZIG,'cc','-O2','-UNDEBUG',DIR/'test_apf_intermedia_impar.c','-o',impar],check=True)
    subprocess.run([impar],input=' '.join(map(str,(*b['campo'],*inter['campo'],*campo_ufi))),
                   text=True,check=True,cwd=pasta)
    subprocess.run([ZIG,'cc','-O2','-I',fonte,DIR/'prova_peru.c','-o',mandos],check=True)
    for g,_ in grades():
        subprocess.run([mandos,'343'],input=' '.join(map(str,g)),text=True,check=True,cwd=pasta)
    if odd:
        from apf_impar_integrar import grades as ampliadas
        for g,_ in ampliadas():
            subprocess.run([mandos,'343'],input=' '.join(map(str,g)),text=True,check=True,cwd=pasta)


if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/paraguai') as temp:
        testar(*(Path(p).resolve(strict=True) for p in sys.argv[1:]),Path(temp))
