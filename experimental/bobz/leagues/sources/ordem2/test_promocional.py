"""Reproduz todos os jogos do Promocional, a desfiliação e a repescagem."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from promocional_integrar import DIR, EDICAO, IDS, PROJECT, ZIG, dia
from primera_c_clubes import IDS as C

sys.path.insert(0,str(DIR/'uruguai'))
from test_nativo import preparar_fonte


def testar(fonte,pasta):
    src=pasta/'fonte';preparar_fonte(fonte,src,{
        'fl26swiss.c':{'static int rec_day(unsigned char* blk, uint16_t id)':'return -1;'},
        'copa_chile_nacional_runtime.h':{
            'static void chcup_agendar(uint16_t reg,uint8_t k,int ano,int hoje,uint32_t* t,unsigned n,\n'
            '                         const uint16_t d[][2],int abre,int limite)':'replay_agendar(reg,k,hoje,t,n,d,abre,limite);return;'},
        'promocional_runtime.h':{'static int pa_c_ultimos(int ano,uint32_t* campo)':
            f'campo[0]={C[243]}u<<14;campo[1]={C[346]}u<<14;return ano==2026;'},
    })
    exe=pasta/'promocional.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',src,DIR/'test_promocional.c','-o',exe,'-lkernel32'],check=True)
    ids={**IDS,'Argentino de Rosario':C[243]}
    entrada=[ids[t] for z in EDICAO['zonas'] for t in z['campo']]
    for z in EDICAO['zonas']:
        entrada.extend(a for _,h,v,_,x,y in z['jogos'] for a in (ids[h],ids[v],x,y))
    entrada.extend(a for f,jogos in enumerate(EDICAO['fases'],50) for h,v,d,x,y,p,q in jogos
                   for a in (f,ids[h],ids[v],dia(d),x,y,p or 0,q or 0))
    entrada.extend((55,C[243],C[346],dia('2026-10-18'),0,0,5,3))
    entrada.extend((ids['Barrancas FC'],C[346],C[243],ids['Defensores de Glew']))
    for cenario in ('0','1','2'):
        subprocess.run([exe,cenario],input=' '.join(map(str,entrada)),text=True,check=True,cwd=pasta)


if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/promocional') as tmp:
        testar(Path(sys.argv[1]).resolve(strict=True),Path(tmp))
