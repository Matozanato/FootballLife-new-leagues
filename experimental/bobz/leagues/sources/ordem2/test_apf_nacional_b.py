"""Reexecuta os 98 jogos da UFI e a série projetada em ano ímpar."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from apf_nacional_b_integrar import DIR, EDICAO, FASES, IDS, PROJECT, RIDS, ZIG, dia

sys.path.insert(0,str(DIR/'uruguai'))
from test_nativo import preparar_fonte


def testar(fonte,pasta):
    src=pasta/'fonte'
    preparar_fonte(fonte,src,{
        'fl26swiss.c':{'static int rec_day(unsigned char* blk, uint16_t id)':'return id<=qtd?(int)datas[id]:-1;'},
        'apf_nacional_b_runtime.h':{
            'static void apf_nb_listar(uint16_t r,const uint32_t* campo,unsigned n)':'listar(r,campo,n);return;',
            'static uint32_t apf_nb_vice_metropolitana(int ano)':'return 73531u<<14;',
        },
        'brasil_engine.h':{
            'static int br_make_kind_dates(uint16_t reg, uint8_t kind, uint32_t* cl, unsigned n, uint16_t d1, uint16_t d2,\n'
            '                              const uint16_t dates[][2], const char* what)':'return cadastrar(reg,kind,cl,n,dates);'},
    })
    exe=pasta/'nacional-b.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',src,DIR/'test_apf_nacional_b.c','-o',exe,'-lkernel32'],check=True)
    nums=[]
    for rid,f in zip(RIDS[:5],FASES,strict=True):
        for r,a,b,d,x,y in f['jogos']:nums.extend((rid,0,r,IDS[a],IDS[b],dia(d),x,y,0,0))
    for nome,k in [('semis',53),('final',54)]:
        for a,b,d,x,y,*p in EDICAO[nome]:nums.extend((64019,k,0,IDS[a],IDS[b],dia(d),x,y,*(p or [0,0])))
    for v in range(3):
        subprocess.run([exe],input=' '.join(map(str,[v,*nums])),text=True,check=True,cwd=pasta)


if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/paraguai') as tmp:
        testar(Path(sys.argv[1]).resolve(strict=True),Path(tmp))
