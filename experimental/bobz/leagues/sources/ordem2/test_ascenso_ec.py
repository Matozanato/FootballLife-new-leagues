"""Reexecuta o calendário e as três fases do Ascenso Nacional na fonte composta."""
from collections import defaultdict
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from ascenso_ec_integrar import DIR, FASES, IDS, PROJECT, ZIG, campos, dia

sys.path.insert(0,str(DIR/'uruguai'))
from test_nativo import preparar_fonte


def testar(fonte,pasta):
    src=pasta/'fonte'
    preparar_fonte(fonte,src,{
        'fl26swiss.c':{'static int rec_day(unsigned char* blk, uint16_t id)':'return id<=qtd?(int)datas[id]:-1;'},
        'brasil_regional.h':{
            '__declspec(dllexport) int fl26_swiss_ec_table(uint16_t reg, int year, uint32_t* out, uint8_t* played, int capacity)':
            'if (reg==341 && year==2026 && capacity>=12) {out[11]=73495u<<14;out[10]=73490u<<14;return 12;}'},
        'ascenso_ec_runtime.h':{'static void asc_ec_listar(uint16_t r,const uint32_t* campo,unsigned n)':
                               'listar(r,campo,n);return;'},
    })
    exe=pasta/'ascenso.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',src,DIR/'test_ascenso_ec.c','-o',exe,'-lkernel32'],check=True)
    for v in range(2):
        entrada=[*(IDS[t] for t in campos()[2]),*(IDS[t] for t in campos()[3])]
        ordem=campos()[3][::1 if not v else -1];pontos=defaultdict(lambda:[0,0,0])
        contagem=0
        for f,fase in enumerate(FASES):
            for g in fase:
                for r,a,b,d,x,y in g['jogos']:
                    if x is None:
                        assert f==3
                        x,y=(3,0) if ordem.index(a)<ordem.index(b) else (0,3)
                        contagem+=1
                    if f==3:
                        for t,ga,gf in ((a,y,x),(b,x,y)):
                            p=pontos[t];p[0]+=3*(gf>ga)+(gf==ga);p[1]+=gf-ga;p[2]+=gf
                    entrada.extend((f,r,IDS[a],IDS[b],dia(d),x,y))
        assert contagem==9
        top=sorted(pontos,key=pontos.get,reverse=True)[:2]
        entrada.extend(IDS[t] for t in top)
        subprocess.run([exe],input=' '.join(map(str,entrada)),text=True,check=True,cwd=pasta)


if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/equador-2027') as tmp:
        testar(Path(sys.argv[1]).resolve(strict=True),Path(tmp))
