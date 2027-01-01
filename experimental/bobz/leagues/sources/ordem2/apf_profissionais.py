"""Liga a Honor e a Intermedia pela tabela anual e pelo promedio."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys

from abertura import PROJECT, check
from apf_honor_integrar import EDICAO as HONOR
from apf_inferiores import EDICAO
from caliente_integrar import ZIG
from caliente_publicar import gravar

DIR=Path(__file__).resolve().parent
FONTES_PROMEDIO=[
    'https://statics-maker.llt-services.com/apf/documents/2026/04/07/0762f514-4f06-4e63-9e7f-e7c12b84b6ef-95.pdf',
    'https://www.abc.com.py/deportes/futbol/2026/07/20/hoja-de-ruta-del-campeonato-clausura-2026/?outputType=amp',
    'https://www.abc.com.py/deportes/futbol/2026/11/10/que-resta-definir-en-la-temporada-2026-del-futbol-paraguayo/',
]
HONOR_PREV={1261:(80,59),1260:(74,85),2198:(74,70),73503:(66,83),73504:(55,60),
            73510:(46,67),73506:(65,51),73507:(56,48),73502:(0,59),73508:(61,47),
            73505:(0,0),73509:(0,0)}


def historia():
    jogos=Counter();pts=Counter()
    for _,a,b,_,x,y in HONOR['partidas']:
        if x is not None:
            jogos.update((a,b));pts[a]+=3*(x>y)+(x==y);pts[b]+=3*(y>x)+(x==y)
    h=[(t,a,44 if a else 0,b,44 if b else 0,pts[t],jogos[t]) for t,(a,b) in HONOR_PREV.items()]
    i=[(t,a,30 if a else 0,b,30 if b else 0,c,30) for t,_,pj,a,b,c in EDICAO['intermedia']['promedios']]
    for row,s in zip(i,EDICAO['intermedia']['promedios'],strict=True):check(sum(row[2::2])==s[2],'Média da Intermedia divergente')
    check(set(HONOR_PREV)==set(HONOR['clubes'].values()),'Campo da Honor divergente')
    def v(rows):return '{\n'+''.join('  {'+','.join(map(str,r))+'},\n' for r in rows)+'}'
    return 'static const uint32_t apf_prof_oficial[2][16][7]={\n'+v(h)+',\n'+v(i)+'\n};\n'


def compor(antes,alvo,join,novo_join):
    for a,b in ((antes,alvo),(join,novo_join)):
        shutil.copytree(a,b,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    for n in ('apf_bc_runtime.h','apf_profissionais_runtime.h'):
        shutil.copy2(DIR/n,alvo)
    (alvo/'apf_profissionais_historico.h').write_text(historia(),'utf8')
    for p,mudancas in (
        (alvo/'brasil_regional.h',[
            ('#include "apf_bc_runtime.h"','#include "apf_bc_runtime.h"\n#include "apf_profissionais_runtime.h"',1),
            ('  apf_bc_tick(year,day);','  apf_bc_tick(year,day);\n  apf_prof_tick(year,day);',1)]),
        (alvo/'fl26swiss.c',[
            ('static const char STATE_MAGIC[8]',
             'static int state_final_age(uint16_t rid)\n{\n'
             '  return ((rid>=65500 && rid<=65505) || (rid>=65510 && rid<=65512))?1100:STATE_AGE;\n}\n'
             'static const char STATE_MAGIC[8]',1),
            ('    if (age < 0 || age > STATE_AGE || !n || n > FINAL_MAX || nw >= STATE_MAXREC) continue;\n'
             '    state_rec_t* r = &want[nw++];\n    memset(r, 0, sizeof *r);\n'
             '    r->user = u; r->gdate = gn - age; r->kind = (uint8_t)!fin;',
             '    if (age < 0 || age > (fin?state_final_age(g_final[i].reg):STATE_AGE) ||\n'
             '        !n || n > FINAL_MAX || nw >= STATE_MAXREC) continue;\n'
             '    state_rec_t* r = &want[nw++];\n    memset(r, 0, sizeof *r);\n'
             '    r->user = u; r->gdate = gn - age; r->kind = (uint8_t)!fin;',1),
            ('gn - r.gdate > STATE_AGE ||','gn - r.gdate > (r.kind==0?state_final_age(r.reg):STATE_AGE) ||',1)]),
        (novo_join/'fl26join.c',[
            ('    int ra=-1, rb=-1;','    int ra=-1, rb=-1, apf_prof=0;\n    uint32_t apf_fecho[4];',1),
            ('    if (p->up==224 && p->low==341) {',
             '    if (p->up==225 && p->low==342 && p->n==2) {\n'
             '      HMODULE layer=GetModuleHandleA("fl26brasil.dll");\n'
             '      typedef int (*apf_read_fn)(int,uint32_t*,int);\n'
             '      apf_read_fn read=layer?(apf_read_fn)(void*)GetProcAddress(layer,"fl26_swiss_apf_prof_fechamento"):NULL;\n'
             '      if (read) {\n'
             '        if (read(calendar_closing_year(game_date())-1,apf_fecho,4)!=4) continue;\n'
             '        apf_prof=1;\n      }\n    }\n    if (p->up==224 && p->low==341) {',1),
            ('!uruguai && !metro && !peru && !chile','!uruguai && !metro && !peru && !chile && !apf_prof',3),
            ('    if (chile) {\n      if (na!=16',
             '    if (apf_prof) {\n      if (na!=12 || nb!=16) continue;\n'
             '      r=cal_swap_selected(la,na,lb,nb,apf_fecho+2,apf_fecho,down,up,2);\n'
             '    } else if (chile) {\n      if (na!=16',1)]),
    ):
        s=p.read_text('utf8')
        for a,b,n in mudancas:
            check(s.count(a)==n,'Composição da promoção APF divergente '+a)
            s=s.replace(a,b)
        p.write_text(s,'utf8')
    for p,n,src in ((alvo,'fl26brasil','fl26swiss'),(novo_join,'fl26join','fl26join')):
        subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o',n+'.dll',
                        src+'.c','-lkernel32'],cwd=p,check=True)


def publicar(d,antes,alvo,join,novo_join):
    check(d.parent==PROJECT/'entregas' and d.name.startswith('Ordem 2'),'Use a candidata de desenvolvimento')
    dados={}
    for n,a,b in [('fl26brasil.dll',antes,alvo),('fl26join.dll',join,novo_join)]:
        ps=(d/'SiderAddons/modules'/n,d/'FL26 Mod Studio/pack/modules'/n)
        check(all(p.read_bytes()==(a/n).read_bytes() for p in ps),'DLL de origem divergente '+n)
        dados.update(dict.fromkeys(ps,(b/n).read_bytes()))
    teste=subprocess.run([sys.executable,'-X','utf8','-B',DIR/'test_apf_profissionais.py',alvo,novo_join],text=True,
                         encoding='utf8',capture_output=True,check=True)
    rel={'rids':[225,342],'teste':teste.stdout.splitlines(),'fonte_join':str(novo_join.relative_to(PROJECT)),
         'fontes':[*FONTES_PROMEDIO,*HONOR['fontes'],*EDICAO['fontes']],
         'sha256':{str(p.relative_to(d)):sha256(v).hexdigest() for p,v in dados.items()},
         'limites':['Os 10 placares da Honor em aberto no corte são simulados na bancada. A abertura sem histórico retido usa os pontos já publicados. As campanhas guardam o ano da competição e podem ser relidas por até 1100 dias.',
                    'Empates na fronteira de promoção ou descenso aguardam resolução. Os três descensos da Intermedia já são apurados e ainda precisam da distribuição entre Metropolitana e UFI.']}
    dados[d/'Conferencia/ordem2/virada-paraguai-honor-intermedia.json']=(json.dumps(rel,indent=2,ensure_ascii=False)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('antes','alvo','join','novo_join'):p.add_argument(n,type=Path)
    p.add_argument('--publicar',type=Path)
    a=p.parse_args();caminhos=(a.antes.resolve(),a.alvo.resolve(),a.join.resolve(),a.novo_join.resolve())
    if a.publicar:print(publicar(a.publicar.resolve(strict=True),*caminhos))
    else:compor(*caminhos)
