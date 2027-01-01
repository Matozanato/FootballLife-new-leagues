"""Compõe as inscrições da Intermedia após a repescagem e o ato anual da UFI."""
import argparse
from ctypes import WinDLL, c_int, c_uint32, POINTER
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from apf_intermedia_virada import DIR, EDICAO, PROJECT, ZIG, check, grade_circular, validate
from caliente_publicar import conferir, gravar


def compor(antes,join,alvo,novo_join):
    for origem,destino in ((antes,alvo),(join,novo_join)):
        shutil.copytree(origem,destino,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    shutil.copy2(DIR/'apf_intermedia_runtime.h',alvo)
    for nome in ('apf_intermedia_impar.h','apf_intermedia_impar_join.h'):
        shutil.copy2(DIR/nome,novo_join)
    for p,alteracoes in (
        (alvo/'apf_intermedia_runtime.h',[('n>19','n>21'),('m[19]','m[21]')]),
        (alvo/'apf_copa_runtime.h',[('metro[19]','metro[21]'),('nm>19','nm>21')]),
        (alvo/'apf_nacional_b_runtime.h',[('n>19','n>21'),('m[19]','m[21]')]),
        (alvo/'apf_bc_runtime.h',[
            ('#define APF_B_HIST 65510u','#define APF_B_HIST 65510u\n#define APF_B_HIST_EXT 65497u'),
            ('    return;\n  }\n  if (ano>=2024',
             '    if (f->n==39) {\n      f=final_of(APF_B_HIST_EXT+ano%3u);\n'
             '      if (f && f->n && f->club[0]==(uint32_t)ano)\n'
             '        for(unsigned i=1;i+1<f->n;i+=2) if(f->club[i]==t) {\n'
             '          *pontos=f->club[i+1]>>8;*jogos=f->club[i+1]&255u;return;\n'
             '        }\n    }\n    return;\n  }\n  if (ano>=2024'),
            ('n>19','n>21'),('base[19],campanha[39]','base[21],campanha[43]'),
            ('linhas[19]','linhas[21]'),('pts[19],j[19],ix[19]','pts[21],j[21],ix[21]'),
            ('  chsc_reter(APF_B_HIST+ano%3u,campanha,1+n*2);',
             '  chsc_reter(APF_B_HIST+ano%3u,campanha,1+(n>19?19:n)*2);\n'
             '  if (n>19) {\n    uint32_t extra[5]={(uint32_t)ano};\n'
             '    memcpy(extra+1,campanha+39,(n-19)*2*sizeof *extra);\n'
             '    chsc_reter(APF_B_HIST_EXT+ano%3u,extra,1+(n-19)*2);\n  }'),
        ]),
        (alvo/'fl26swiss.c',[('((rid>=65500 && rid<=65505) ||','((rid>=65497 && rid<=65505) ||')]),
        (novo_join/'apf_intermedia_join.h',[('*n>19','*n>21'),('*n==19','*n==21')]),
        (novo_join/'apf_bc_join.h',[('nb>19','nb>21')]),
        (novo_join/'fl26join.c',[
            ('#include "apf_intermedia_join.h"',
             '#include "apf_intermedia_join.h"\n#include "apf_intermedia_impar_join.h"'),
            ('apf_int_exchange();pa_exchange();','apf_int_exchange();apf_impar_exchange();pa_exchange();'),
        ]),
    ):
        s=p.read_text('utf8')
        for a,b in alteracoes:
            check(s.count(a)==1,'Composição do Paraguai divergente em '+p.name+': '+a)
            s=s.replace(a,b)
        p.write_text(s,'utf8')
    for p,dll,src in ((alvo,'fl26brasil.dll','fl26swiss.c'),(novo_join,'fl26join.dll','fl26join.c')):
        subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o',dll,src,'-lkernel32'],cwd=p,check=True)


def grades():
    base=EDICAO['b']['campo']
    for extras in ((73512,73517,73526),(73512,73517,73526,73505)):
        g=grade_circular(343,[*base,*extras]);n=g[2]
        yield g,[99+216*i//(n-1) for i in range(n)]


def receita(raw):
    linhas=raw.decode('utf8').splitlines()
    i,=[i for i,l in enumerate(linhas) if l.startswith('xline fl26_swiss_br_dates ')]
    for g,dias in grades():
        if len(dias)!=38:
            linhas[i]+=' '+' '.join(map(str,(343,len(dias),*dias)))
        linhas.append('xline fl26_swiss_brgrid '+' '.join(map(str,g)))
    sep='\r\n' if b'\r\n' in raw else '\n'
    return (sep.join(linhas)+sep).encode('utf8')


def publicar(candidata,antes,join,alvo,novo_join):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),'Selecione a candidata')
    sider=candidata/'SiderAddons';m=sider/'livecpk/_FL26Brasil';mods=sider/'modules'
    editor=candidata/'FL26 Mod Studio/pack/modules';conf=candidata/'Conferencia/ordem2'
    recibo=conf/'virada-paraguai-impar.json'
    check(not recibo.exists(),'A virada ímpar já foi publicada')
    old={};novos={}
    for n,a,b in (('fl26brasil.dll',antes,alvo),('fl26join.dll',join,novo_join)):
        arqs=(mods/n,editor/n)
        old.update({p:p.read_bytes() for p in arqs})
        check(old[arqs[0]]==old[arqs[1]]==(a/n).read_bytes(),'DLL de origem divergente '+n)
        novos.update(dict.fromkeys(arqs,(b/n).read_bytes()))
    w=(m/'fl26world.txt',mods/'fl26world.txt');old.update({p:p.read_bytes() for p in w})
    check(old[w[0]]==old[w[1]],'Receitas anteriores divergem')
    raw=old[w[0]]
    interior=conf/'interior-argentina.json'
    if interior.is_file():
        sys.path.insert(0,str(DIR/'regional'))
        from interior_publicar import datas
        raw=datas(raw)
        old[interior]=interior.read_bytes();r=json.loads(old[interior])
        r['calendario_de_referencia']=list(range(91,266,6))
        r['sha256_receita_atual']=sha256(receita(raw)).hexdigest()
        novos[interior]=(json.dumps(r,ensure_ascii=False,indent=2)+'\n').encode()
    raw=receita(raw);novos.update(dict.fromkeys(w,raw))
    with TemporaryDirectory(dir=alvo.parent) as tmp:
        prova=Path(tmp);(prova/w[0].name).write_bytes(raw);validate(m,prova)
    replay=subprocess.check_output([sys.executable,'-X','utf8','-B',DIR/'test_apf_intermedia.py',alvo,novo_join],
                                   text=True,encoding='utf8',cwd=PROJECT)
    p=WinDLL(str(novo_join/'fl26join.dll')).fl26_join_apf_interligas
    p.argtypes=[POINTER(c_uint32),c_int];p.restype=c_int
    ato=(c_uint32*20)(2028,78745,0,73512,73517,73526,*range(79600,79614))
    check(p(ato,19)==0 and p(ato,20)==20,'O leitor de admissão do Join diverge')
    old[recibo]=None
    r={'fonte_join':str(novo_join.relative_to(PROJECT)),'controles':conferir(alvo/'fl26brasil.dll',raw),
       'replay':replay.splitlines(),'sha256_receita':sha256(raw).hexdigest(),
       'configuracao':'jline fl26_join_apf_interligas <ano par> <Team ID licenciado> <máscara de destinos UFI> '
                      '<3 rebaixados na ordem do fechamento> <14 Team IDs da Nacional B>',
       'fontes':['https://www.apf.org.py/noticias/3-de-noviembre-es-nuevo-equipo-de-la-intermedia',
                 'https://www.apf.org.py/noticias/arbitros-para-el-inicio-de-la-division-intermedia-2026',
                 'https://sistema.apf.org.py/laravel-filemanager/files/69/63eb998e4e17b.pdf'],
       'limite':'A licença e a lista da UFI foram simuladas no ensaio. A receita não ativa o ato de 2028. '
                'B de 20 e 21 clubes usa as janelas de referência.'}
    novos[recibo]=(json.dumps(r,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(novos,old))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('antes','join','alvo','novo_join'):
        p.add_argument(k,type=Path)
    p.add_argument('--publicar',type=Path)
    a=p.parse_args()
    paths=tuple(getattr(a,k).resolve() for k in ('antes','join','alvo','novo_join'))
    if a.publicar:
        print(publicar(a.publicar.resolve(strict=True),*paths))
    else:
        compor(*paths)
