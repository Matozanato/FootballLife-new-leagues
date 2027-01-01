"""Compara a carreira simulada com os grupos, mandos e chaves publicados."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from caliente_integrar import DIR, PROJECT, ZIG, dia
from copa_chile_nacional import EDICAO, apurar
from copa_chile_nacional_integrar import CHAVE, GRUPOS, QUARTAS

sys.path.insert(0,str(DIR/'uruguai'))
from test_nativo import preparar_fonte


def entrada(variante):
    a=apurar();troca={73445:73463} if variante else {}
    cima=[i for g in EDICAO['grupos'].values() for i in g[2:]]
    baixo=[i for g in EDICAO['grupos'].values() for i in g[:2]]
    final=[v[0][1] if variante else v[1][1] for v in a['semis']]
    nums=[2026+variante,final[variante],final[1-variante]]
    for i,j,c in zip(cima,baixo,a['sementes'].values(),strict=True):nums.extend((i,troca.get(j,j),c))
    for g,jogos in EDICAO['jogos'].items():
        for r,d,h,v,x,y in jogos:
            nums.extend((GRUPOS[g in 'EFGH'],0,r,dia(d),troca.get(h,h),troca.get(v,v),x,y,0,0))
    for fase,rids,k in ((a['oitavas'],[CHAVE]*8,50),(a['quartas'],(*QUARTAS,QUARTAS[-1]),51),
                        (a['semis'],[CHAVE]*2,52)):
        for rid,confronto in zip(rids,fase,strict=True):
            for i,(d,h,v,x,y) in enumerate(confronto):
                if x is None:
                    x,y=((2,0),(0,1))[i] if variante else ((0,1),(2,0))[i]
                p=EDICAO['penaltis'].get(f'{d}:{h}:{v}',(0,0))
                nums.extend((rid,k,0,dia(d),h,v,x,y,*p))
    nums.extend((CHAVE,54,0,dia(EDICAO['final_projetada']),*final,1,1,4-variante,3+variante))
    return ' '.join(map(str,nums))


def testar(fonte,pasta):
    src=pasta/'fonte'
    preparar_fonte(fonte,src,{
        'fl26swiss.c':{
            'static void orc_list(uint16_t reg, const uint32_t* cl, unsigned n)':'lista(reg,cl,n);return;',
            'static int rec_day(unsigned char* blk, uint16_t id)':'return id<=qtd?(int)dates[id]:-1;'},
        'brasil_engine.h':{
            'static int br_make_kind_dates(uint16_t reg, uint8_t kind, uint32_t* cl, unsigned n, uint16_t d1, uint16_t d2,\n'
            '                              const uint16_t dates[][2], const char* what)':
            'return cadastrar(reg,kind,cl,n,dates);'},
        'copa_chile_nacional_runtime.h':{
            'static void chcup_listar(uint16_t reg,const uint32_t* times)':'grupo(reg,times);return;'},
    })
    exe=pasta/'copa-chile.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',src,DIR/'test_copa_chile_nacional.c','-o',exe,'-lkernel32'],check=True)
    for variante in range(2):
        subprocess.run([exe],input=entrada(variante),text=True,cwd=pasta,check=True)


if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/chile-copa') as tmp:
        testar(Path(sys.argv[1]).resolve(strict=True),Path(tmp))
