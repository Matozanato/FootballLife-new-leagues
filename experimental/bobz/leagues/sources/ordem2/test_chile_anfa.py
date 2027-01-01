"""Reproduz a edição da ANFA na fonte compilada da candidata."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from caliente_integrar import DIR, PROJECT, ZIG, dia
from chile_anfa import EDICAO, apurar, virada
from chile_anfa_integrar import diretivas

sys.path.insert(0,str(DIR/'uruguai'))
from test_nativo import preparar_fonte


def testar(fonte,pasta):
    src=pasta/'fonte'
    preparar_fonte(fonte,src,{
        'fl26swiss.c':{'static int rec_day(unsigned char* blk, uint16_t id)':'return id<=qtd?(int)dates[id]:-1;'},
        'brasil_engine.h':{
            'static int br_make_kind_dates(uint16_t reg, uint8_t kind, uint32_t* cl, unsigned n, uint16_t d1, uint16_t d2,\n'
            '                              const uint16_t dates[][2], const char* what)':
            'return cadastrar(reg,kind,cl,n,dates);'},
    })
    exe=pasta/'anfa.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',src,DIR/'test_chile_anfa.c','-o',exe,'-lkernel32'],check=True)
    historico=apurar()
    segunda=(73455,73456)
    campo=virada(segunda,(*historico['A_acessos'],*segunda),[])
    assert len(campo['A'])==16 and campo['B_vagas']==6 and len(campo['B'])==22
    restrito=virada(segunda,historico['A_acessos'],range(80000,80006))
    assert len(restrito['A'])==14 and restrito['B_vagas']==0 and len(restrito['B'])==28
    valores=[*(j[0] for j in reversed(EDICAO['tabelas']['A'])),
             *(j[0] for g in 'SN' for j in reversed(EDICAO['tabelas'][g]))]
    grade=diretivas(427,'NS')[0]
    valores.extend((len(grade),*grade))
    for g in 'ANS':
        for _,d,a,b,x,y in EDICAO['jogos'][g]:
            valores.extend((325 if g=='A' else 427,0,dia(d),a,b,x,y,0,0))
    for fase,rids in (('A_semifinais',[1349]*4),('A_final',[1349]),('B_titulo',[1451]*2),
                      ('B_desempate',[5547]),('B_acesso',[2475]*2+[3499]*2),('promocao',[1349]*4)):
        kind={'A_semifinais':52,'A_final':54,'B_titulo':54,'B_desempate':52,'B_acesso':51,'promocao':53}[fase]
        for rid,(d,a,b,x,y,p,q) in zip(rids,EDICAO['mata_mata'][fase],strict=True):
            valores.extend((rid,kind,dia(d),a,b,x,y,p,q))
    subprocess.run([exe],input=' '.join(map(str,valores)),text=True,cwd=pasta,check=True)


if __name__=='__main__':
    with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/chile-anfa') as tmp:
        testar(Path(sys.argv[1]).resolve(strict=True),Path(tmp))
