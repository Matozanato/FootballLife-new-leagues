"""Reproduz a fase de grupos e o mata-mata no agendador da DLL."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from caliente_integrar import DIR, EDICAO, IDS, PROJECT, RIDS, ZIG, dia, fases

sys.path.insert(0,str(DIR/'uruguai'))
from test_nativo import preparar_fonte


def testar(fonte, destino):
    src=destino/'fonte'
    preparar_fonte(fonte,src,{
        'fl26swiss.c':{
            'static void orc_list(uint16_t reg, const uint32_t* cl, unsigned n)':'lista(reg,cl,n);return;',
            'static int rec_day(unsigned char* blk, uint16_t id)':'return id<=qtd?(int)dates[id]:-1;'},
        'brasil_engine.h':{
            'static int br_make_kind_dates(uint16_t reg, uint8_t kind, uint32_t* cl, unsigned n, uint16_t d1, uint16_t d2,\n'
            '                              const uint16_t dates[][2], const char* what)':
            'return cadastrar(reg,kind,cl,n,dates);'},
        'caliente_runtime.h':{
            'static void caliente_listar(uint16_t r,const uint32_t* lista)':
            'caliente_grupos_teste(r,lista);return;'},
    })
    exe=destino/'caliente.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',src,DIR/'test_caliente.c','-o',exe,'-lkernel32'],check=True)
    nums=[]
    for g,grupo in EDICAO['grupos'].items():
        rid=RIDS[g in 'FGHIJ']
        for rodada,d,a,b,x,y,_ in grupo['jogos']:
            nums.extend((rid,0,rodada,dia(d),IDS[a],IDS[b],x,y,0,0))
    o,q,s,f=fases()
    for kind,jogos in ((50,o),(51,q),(52,[j for par in s for j in par]),(54,f)):
        for d,a,b,x,y,p1,p2,*_ in jogos:
            if kind==54 and IDS[a]!=2216:
                a,b,x,y,p1,p2=b,a,y,x,p2,p1
            nums.extend((543,kind,0,dia(d),IDS[a],IDS[b],x,y,p1 or 0,p2 or 0))
    for variante in range(2):
        subprocess.run([exe,str(variante)],input=' '.join(map(str,nums)),text=True,cwd=destino,check=True)


if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/peru-liga3') as tmp:
        testar(Path(sys.argv[1]).resolve(strict=True),Path(tmp))
