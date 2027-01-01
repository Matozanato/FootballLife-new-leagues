"""Reproduz a temporada e o fechamento no módulo compilado para a candidata."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from caliente_integrar import DIR, PROJECT, ZIG, dia
from chile_segunda import EDICAO, apurar
from chile_segunda_integrar import CHAVE, RIDS

sys.path.insert(0,str(DIR/'uruguai'))
from test_nativo import preparar_fonte


def entrada(variante):
    ap = apurar()
    velho, novo = (73463,73449) if variante==2 else (0,0)
    ida, volta = ap['repescagem']
    troca = {ida:volta,volta:ida} if variante==3 else {}
    campeao = 73461 if variante==1 else novo if variante==2 else ida if variante==3 else ap['campeao']
    ids = sorted(EDICAO['clubes'].values(),reverse=True)
    valores=[variante,2027 if variante==2 else 2026,campeao,*ap['descensos'],73463,73461,
             *(novo if i==velho else i for i in ids)]
    for fase,rid in zip('NSCDR',(*RIDS,CHAVE),strict=True):
        for rodada,d,a,b,x,y in EDICAO['partidas'][fase]:
            if x is None:x=y=1
            if variante==1 and fase=='C' and (a,b)==(73454,73463):x,y=1,0
            if variante==3 and fase=='R' and rodada==2:x,y=0,1
            if fase in 'CD':a,b=troca.get(a,a),troca.get(b,b)
            valores.extend((rid,dia(d),rodada,novo if a==velho else a,novo if b==velho else b,x,y))
    return ' '.join(map(str,valores))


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
        'brasil_regional.h':{
            'static int brreg_schedule(uint16_t reg, uint8_t kind, uint32_t* field, unsigned ties,\n'
            '                          int year, int today_idx, int first, int second, int latest, const char* label)':
            'return brreg_schedule_dates(reg,kind,field,ties,year,today_idx,first,second,latest,label,NULL);'},
        'chile_segunda_runtime.h':{'static void ch3_listar(uint16_t reg,const uint32_t* times)':'grupo(reg,times);return;'},
    })
    exe=pasta/'chile-segunda.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',src,'-I',DIR,DIR/'test_chile_segunda.c','-o',exe,'-lkernel32'],check=True)
    for variante in range(4):
        subprocess.run([exe],input=entrada(variante),text=True,cwd=pasta,check=True)


if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/chile-segunda') as tmp:
        testar(Path(sys.argv[1]).resolve(strict=True),Path(tmp))
