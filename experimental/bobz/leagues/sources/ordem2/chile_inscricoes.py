"""Aplica atos de admissão da ANFA aos direitos esportivos fechados no save."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from abertura import PROJECT, check
from caliente_integrar import DIR, ZIG
from caliente_publicar import conferir, gravar
from chile_anfa import EDICAO, apurar, virada
from chile_segunda import EDICAO as SEGUNDA

BASE = PROJECT/'.work/ordem2-raiz/chile-anfa'


def ensaio(join):
    with TemporaryDirectory(dir=BASE) as tmp:
        exe=Path(tmp)/'anfa.exe'
        subprocess.run([ZIG,'cc','-O2','-UNDEBUG','-I',join,DIR/'test_chile_inscricoes.c','-o',exe],check=True)
        resultado=apurar()
        ligas=EDICAO['tabelas']
        antigo={k:[v[0] for v in ligas[k]] for k in 'ANS'}
        seg=[73463,73462,73460]
        seg_campo=[t if t!=seg[0] else 73445 for t in SEGUNDA['clubes'].values()]
        origem=[[j[1],j[2]] for j in EDICAO['mata_mata']['promocao'][::2]]
        provas=[]
        for i in range(2):
            vencedores=resultado['promocao'][:]
            if i:
                vencedores[0],=set(origem[0])-{vencedores[0]}
            perdedores=[next(t for t in par if t!=v) for par,v in zip(origem,vencedores,strict=True)]
            ativos={**resultado,'promocao':vencedores}
            # Os números externos substituem licenças ainda não emitidas. Só a bancada os recebe.
            convidados=list(range(79801+8*i,79807+8*i))
            esperado=virada(seg[1:],(*resultado['A_acessos'],*seg[1:]),convidados,ativos)
            b=set(esperado['B']);zonas=[[t for t in antigo[k] if t in b] for k in 'NS']
            novos=iter(sorted(b-set(antigo['N']+antigo['S'])))
            for z in zonas:
                z.extend(next(novos) for _ in range(14-len(z)))
            ato=[2027,*resultado['A_acessos'],*seg[1:],*zonas[0],*zonas[1]]
            direitos=[*resultado['A_acessos'],*resultado['A_descensos'],*vencedores,*perdedores,
                      *resultado['B_acessos'],*resultado['B_descensos'],resultado['B_titulo']]
            entrada=[*seg_campo,*antigo['A'],*antigo['N'],*antigo['S'],*seg,*direitos,*ato,*esperado['A']]
            log=subprocess.check_output([exe],input=' '.join(map(str,entrada)),text=True,encoding='utf8')
            provas.append({'cenario':i,'resultado':esperado,'total_em_b':28,'replay':log.strip()})
        return provas


def compor(origem,join,saida,novo_join):
    def trocar(p,a,b,n=1):
        s=p.read_text('utf8');check(s.count(a)==n,'Ponto da inscrição ANFA divergente em '+p.name)
        p.write_text(s.replace(a,b),'utf8')

    for src,dst in ((origem,saida),(join,novo_join)):
        shutil.copytree(src,dst,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    shutil.copy2(DIR/'chile_inscricoes_join.h',novo_join)
    shutil.copy2(DIR/'chile_inscricoes_swiss.h',saida)
    p=novo_join/'fl26join.c'
    a='static int simon_moved, colombia_moved, lpf_moved, asc_ec_moved, apf_bc_moved, pa_moved, apf_int_moved;'
    trocar(p,a,a+'\nstatic int anfa_moved;')
    a='  if (apf_int_moved && (id==342 || id==343)) return 1;'
    trocar(p,a,'  if (anfa_moved && (id==325 || id==339 || id==427)) return 1;\n'+a)
    a='#include "apf_intermedia_join.h"';trocar(p,a,a+'\n#include "chile_inscricoes_join.h"')
    trocar(p,'apf_int_moved=0;','apf_int_moved=0;anfa_moved=0;',2)
    trocar(p,'apf_int_exchange();pa_exchange();','apf_int_exchange();pa_exchange();anfa_exchange();')
    h=saida/'chile_anfa_runtime.h'
    a='static int anfa_proprio(uint16_t r)';trocar(h,a,'#include "chile_inscricoes_swiss.h"\n\n'+a)
    a='  if (!rec || rec_count(rec)!=28) return 0;'
    trocar(h,a,a+'\n  uint32_t nova[28];\n  if (anfa_b_abertura(orc_cal_year(),nova)) {\n'
           '    for (unsigned i=0;i<28;i++) if (!has_club(rec_clubs(rec),28,nova[i]<<14)) return 0;\n'
           '    memcpy(times,nova,sizeof nova);return 1;\n  }')
    a='static char brazil_layer_gen(void* ctx, uint64_t reg, uint64_t flag)\n{'
    trocar(saida/'fl26swiss.c',a,a+'\n  if (reg==427 && anfa_ativa() && !anfa_b_grade_atual(orc_cal_year())) return 0;')
    for dst,dll,src in ((saida,'fl26brasil.dll','fl26swiss.c'),(novo_join,'fl26join.dll','fl26join.c')):
        subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o',dll,src,'-lkernel32'],cwd=dst,check=True)


def receita(raw):
    linhas=raw.decode().splitlines()
    i,=[i for i,l in enumerate(linhas) if l.startswith('xline fl26_swiss_br_dates ')]
    linhas[i]+=' 325 30 '+' '.join(str(99+182*j//29) for j in range(30))
    sep='\r\n' if b'\r\n' in raw else '\n'
    return (sep.join(linhas)+sep).encode()


def publicar(candidata,anterior,join,fonte,novo_join):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),'Selecione a candidata')
    s=candidata/'SiderAddons';m=s/'livecpk/_FL26Brasil';editor=candidata/'FL26 Mod Studio/pack/modules'
    dados={};antes={}
    for n,orig,dest in (('fl26brasil.dll',anterior,fonte),('fl26join.dll',join,novo_join)):
        for p in (s/'modules'/n,editor/n):
            antes[p]=p.read_bytes()
            check(antes[p]==(orig/n).read_bytes(),'Composição anterior divergente '+n)
            dados[p]=(dest/n).read_bytes()
    cfg=(m/'fl26world.txt',s/'modules/fl26world.txt')
    antes.update({p:p.read_bytes() for p in cfg})
    check(antes[cfg[0]]==antes[cfg[1]],'Receitas anteriores divergentes')
    nova=receita(antes[cfg[0]])
    dados.update(dict.fromkeys(cfg,nova))
    rel={
        'fonte_join':str(novo_join.relative_to(PROJECT)),
        'configuracao':'jline fl26_join_anfa_admissoes 2027 <2 promovidos> <2 admitidos da Segunda> <14 Team IDs do Norte> <14 do Sul>',
        'regulamento':EDICAO['fontes'],'testes':ensaio(novo_join),'controles':conferir(fonte/'fl26brasil.dll',nova),
        'sha256_receita':sha256(nova).hexdigest(),
        'limite':'Seis admissões simuladas no teste. A candidata aguarda a lista da ANFA. A projeção da Tercera A de 16 usa 30 datas na janela da edição anterior.',
    }
    conf=candidata/'Conferencia/ordem2/chile-inscricoes.json'
    check(not conf.exists(),'Inscrições da ANFA já publicadas')
    dados[conf]=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(dados,{**antes,conf:None}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for nome in ('origem','join','saida','novo_join'):
        p.add_argument(nome,type=Path)
    p.add_argument('--publicar',type=Path);p.add_argument('--teste',action='store_true')
    a=p.parse_args()
    if a.teste:
        print(json.dumps(ensaio(a.novo_join.resolve(strict=True)),ensure_ascii=False,indent=2))
    elif a.publicar:
        print(publicar(a.publicar.resolve(strict=True),*(p.resolve(strict=True) for p in (a.origem,a.join,a.saida,a.novo_join))))
    else:
        compor(a.origem.resolve(strict=True),a.join.resolve(strict=True),a.saida.resolve(),a.novo_join.resolve())
