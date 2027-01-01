"""Vincula os três acessos da Intermedia nos anos pares e o campo anual da UFI."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from apf_inferiores import DIR, EDICAO, PROJECT, ZIG, check
from caliente_publicar import conferir, gravar
from promocional_virada import grade_circular, validate

FONTES=[
    'https://www.apf.org.py/noticias/finaliza-la-intermedia-con-triunfo-capiateno',
    'https://www.apf.org.py/noticias/atlantida-es-vicecampeon-y-sube-a-la-intermedia',
    'https://www.apf.org.py/noticias/15-de-mayo-de-itape-sera-parte-de-la-division-intermedia-2027',
    'https://sistema.apf.org.py/laravel-filemanager/files/69/6244c97287d56.pdf',
    'https://www.abc.com.py/deportes/futbol/ascenso/2026/11/23/el-vacio-del-futbol-apf-lo-llenara-el-nacional-interligas/',
]


def compor(antes,alvo,join,novo_join):
    for a,b in ((antes,alvo),(join,novo_join)):
        shutil.copytree(a,b,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    shutil.copy2(DIR/'apf_intermedia_runtime.h',alvo)
    shutil.copy2(DIR/'apf_intermedia_join.h',novo_join)
    for p,mudancas in (
        (alvo/'brasil_regional.h',[
            ('#include "apf_profissionais_runtime.h"','#include "apf_profissionais_runtime.h"\n#include "apf_intermedia_runtime.h"',1),
            ('  apf_prof_tick(year,day);','  apf_prof_tick(year,day);\n  apf_intermedia_tick(year,day);',1)]),
        (alvo/'apf_copa_runtime.h',[
            ('  uint32_t metro[18];\n  if (!apf_copa_campo(343,18,metro)) return 0;',
             '  unsigned char* mr=get_rec(343);unsigned nm=mr?rec_count(mr):0;\n'
             '  uint32_t metro[19];\n  if (nm<16 || nm>19 || !apf_copa_campo(343,nm,metro)) return 0;',1),
            ('while (j<18 && has_club','while (j<nm && has_club',1),('    if (j==18)','    if (j==nm)',1)]),
        (alvo/'apf_nacional_b_runtime.h',[
            ('static int apf_nb_campo(unsigned grupo,int ano,uint32_t* campo)\n{',
             'static int apf_ufi_campo(int ano,unsigned grupo,uint32_t* campo);\n'
             'static int apf_nb_campo(unsigned grupo,int ano,uint32_t* campo)\n{\n'
             '  if (ano>2026 && apf_ufi_campo(ano,grupo,campo)) return 1;',1),
            ('n<17 || n>18','n<16 || n>19',1),('br_row_t m[18]','br_row_t m[19]',1)]),
        (alvo/'apf_bc_runtime.h',[
            ('n<17 || n>18','n<16 || n>19',1),('base[18],campanha[37]','base[19],campanha[39]',1),
            ('br_row_t linhas[18]','br_row_t linhas[19]',1),('pts[18],j[18],ix[18]','pts[19],j[19],ix[19]',1)]),
        (novo_join/'apf_bc_join.h',[('nb<17 || nb>18','nb<16 || nb>19',1)]),
        (novo_join/'fl26join.c',[
            ('apf_bc_moved, pa_moved;','apf_bc_moved, pa_moved, apf_int_moved;',1),
            ('  if (pa_moved &&','  if (apf_int_moved && (id==342 || id==343)) return 1;\n  if (pa_moved &&',1),
            ('#include "promocional_join.h"','#include "promocional_join.h"\n#include "apf_intermedia_join.h"',1),
            ('pa_moved=0;','pa_moved=0;apf_int_moved=0;',2),
            ('apf_bc_exchange();pa_exchange();','apf_bc_exchange();apf_int_exchange();pa_exchange();',1),
            ('    if (p->up==225 && p->low==342',
             '    if (p->up==342 && p->low==343) {\n'
             '      HMODULE layer=GetModuleHandleA("fl26brasil.dll");\n'
             '      typedef int (*apf_read_fn)(int,uint32_t*,int);\n'
             '      apf_read_fn read=layer?(apf_read_fn)(void*)GetProcAddress(layer,"fl26_swiss_apf_intermedia_fechamento"):NULL;\n'
             '      if (read && read(calendar_closing_year(game_date())-1,NULL,0)>=0) continue;\n'
             '    }\n    if (p->up==225 && p->low==342',1)]),
    ):
        s=p.read_text('utf8')
        for a,b,n in mudancas:
            check(s.count(a)==n,'Composição da Intermedia divergente '+a);s=s.replace(a,b)
        p.write_text(s,'utf8')
    for p,n,src in ((alvo,'fl26brasil','fl26swiss'),(novo_join,'fl26join','fl26join')):
        subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o',n+'.dll',src+'.c','-lkernel32'],
                       cwd=p,check=True)


def grades():
    base=EDICAO['b']['campo']
    for campo in (base[:16],base+[73512,73517]):
        g=grade_circular(343,campo);n=g[2]
        yield g,[99+216*i//(n-1) for i in range(n)]


def receita(raw):
    ls=raw.decode().splitlines()
    i,=[i for i,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_dates ')]
    for g,datas in grades():
        ls[i]+=' '+' '.join(map(str,(g[0],len(datas),*datas)))
        ls.append('xline fl26_swiss_brgrid '+' '.join(map(str,g)))
    nl='\r\n' if b'\r\n' in raw else '\n'
    return (nl.join(ls)+nl).encode()


def publicar(candidata,antes,alvo,join,novo_join):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),'Use a candidata de desenvolvimento')
    s=candidata/'SiderAddons';m=s/'livecpk/_FL26Brasil';editor=candidata/'FL26 Mod Studio/pack/modules'
    cfg=(s/'modules/fl26world.txt',m/'fl26world.txt');raw=cfg[0].read_bytes();novo=receita(raw)
    check(raw==cfg[1].read_bytes(),'Receita anterior divergente')
    dados=dict.fromkeys(cfg,novo)
    for n,a,b in [('fl26brasil.dll',antes,alvo),('fl26join.dll',join,novo_join)]:
        ps=(s/'modules'/n,editor/n)
        check(all(p.read_bytes()==(a/n).read_bytes() for p in ps),'DLL de origem divergente '+n)
        dados.update(dict.fromkeys(ps,(b/n).read_bytes()))
    controles=conferir(alvo/'fl26brasil.dll',novo)
    with TemporaryDirectory(dir=alvo.parent) as tmp:
        p=Path(tmp);(p/'fl26world.txt').write_bytes(novo);validate(m,p)
    teste=subprocess.check_output([sys.executable,'-X','utf8','-B',DIR/'test_apf_intermedia.py',alvo,novo_join],encoding='utf8')
    rel={'rids':[342,343,62995,62996,62997,62998],'fonte_join':str(novo_join.relative_to(PROJECT)),
         'teste':teste.splitlines(),'fontes':FONTES,'controles':controles,
         'limites':['A transferência simultânea usa os três acessos da edição par. A repescagem ímpar já é apurada. A admissão do clube indicado pela Interligas precisa ser registrada para fechar esse caminho.',
                    'A Nacional B mantém 14 vagas na projeção. Dois rebaixados destinados à UFI ou uma vaga sem suplente elegível aguardam a inscrição anual. As larguras 16 e 19 da B usam rodízio projetado.'],
         'sha256':{str(p.relative_to(candidata)):sha256(v).hexdigest() for p,v in dados.items()}}
    dados[candidata/'Conferencia/ordem2/virada-paraguai-intermedia-inferiores.json']=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('antes','alvo','join','novo_join'):p.add_argument(n,type=Path)
    p.add_argument('--publicar',type=Path)
    a=p.parse_args();c=(a.antes.resolve(),a.alvo.resolve(),a.join.resolve(),a.novo_join.resolve())
    if a.publicar:print(publicar(a.publicar.resolve(strict=True),*c))
    else:compor(*c)
