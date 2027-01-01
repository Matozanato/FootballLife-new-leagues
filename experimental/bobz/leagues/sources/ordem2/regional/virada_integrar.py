"""Grava as inscrições da virada argentina após conferir os direitos de cada divisão."""
import argparse
from ctypes import WinDLL, c_int, c_uint32, POINTER
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from abertura_argentina import conferir
from capacidade import DIR, PROJECT, check
from caliente_integrar import ZIG
from caliente_publicar import gravar
from metro_capacidade import leitor, testar_leitor
from promocional_clubes import IDS as PROMOCIONAL

DIVISOES=('liga_profesional','nacional','primera_b','primera_c','federal_a','interior','regional','promocional')
ORDENS=(1,2,1,1,4,4,8,2)


def compor(swiss,join,novo_swiss,novo_join):
    for origem,destino in ((swiss,novo_swiss),(join,novo_join)):
        shutil.copytree(origem,destino,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
        shutil.copy2(DIR/'virada_argentina.h',destino)
    shutil.copy2(DIR/'virada_swiss.h',novo_swiss)
    for nome in ('virada_campos.h','virada_join.h'):
        shutil.copy2(DIR/nome,novo_join)
    p=novo_swiss/'fl26swiss.c';s=p.read_text('utf8');a='#include "interior_runtime.h"'
    check(s.count(a)==1,'Inclusão da virada argentina divergente')
    p.write_text(s.replace(a,a+'\n#include "virada_swiss.h"'),'utf8')
    p=novo_join/'fl26join.c';s=p.read_text('utf8')
    for a,b,n in (
        ('static int anfa_moved;','static int anfa_moved, ar_moved;',1),
        ('static int cal_exchanged(uint16_t id)\n{',
         'static int ar_exchanged(uint16_t id)\n{\n'
         '  return ar_moved && (id==30 || (id>=333 && id<=335) || id==56320 || id==63000 || id==63001);\n}\n'
         'static int cal_exchanged(uint16_t id)\n{\n  if (ar_exchanged(id)) return 1;',1),
        ('#include "campos_seriados.h"','#include "campos_seriados.h"\n#include "virada_join.h"',1),
        ('if (!has_up || !has_low || g_cpair_done[i]) continue;',
         'if (!has_up || !has_low || g_cpair_done[i] || ar_exchanged(p->up) || ar_exchanged(p->low)) continue;',1),
        ('lpf_moved=0;','lpf_moved=0;ar_moved=0;',2),
        ('  if (newyear) lpf_exchange();','  if (newyear) {ar_exchange();if (!ar_moved) lpf_exchange();}',1),
        ('apf_impar_exchange();pa_exchange();','apf_impar_exchange();if (!ar_moved) pa_exchange();',1),
    ):
        check(s.count(a)==n,'Ponto da virada argentina divergente: '+a);s=s.replace(a,b)
    p.write_text(s,'utf8')
    for p,arq,dll in ((novo_swiss,'fl26swiss.c','fl26brasil.dll'),(novo_join,'fl26join.c','fl26join.dll')):
        subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o',dll,arq,'-lkernel32'],cwd=p,check=True)


def cortes(campos):
    result=[]
    for k,n in zip(DIVISOES,ORDENS,strict=True):
        t=sorted(campos[k]);q,r=divmod(len(t),n);ini=0
        for i in range(n):
            fim=ini+q+(i<r)
            result.append(t[ini:fim]);ini=fim
    return result


def referencias(candidata):
    banco=PROJECT/'.work/ordem2-raiz/regional/ensaio-02'
    dados=conferir(candidata,banco)
    prom=set(PROMOCIONAL.values())
    for i,c in enumerate(dados['cenarios']):
        fim={k:set(v) for k,v in c['campos'].items()};ini={k:set(v) for k,v in fim.items()}
        for origem,destino,t in reversed(c['movimentos']):
            ini[destino].difference_update(t);ini[origem].update(t)
        ini['promocional']=prom
        fim['promocional']=prom-ini['promocional'].intersection(fim['primera_c'])
        desafiante=PROMOCIONAL['Defensores de Glew']
        defensor=min(ini['primera_c']&fim['primera_c'])
        rep=[defensor,desafiante,(defensor,desafiante)[i]]
        if i:
            fim['primera_c'].remove(defensor);fim['primera_c'].add(desafiante)
            fim['promocional'].remove(desafiante);fim['promocional'].add(defensor)
        origens=cortes(ini)
        from interior_2027 import ZONAS
        regioes=c['regioes_projetadas_interior']
        zonas=[[t for r in par for t in z if regioes[t]==r]
               for z,par in zip(c['zonas_projetadas_interior'],ZONAS,strict=True)]
        caem=c['movimentos'][2][2]+c['movimentos'][3][2]
        for nmetro in ((3,0,1,2,4) if not i else (3,)):
            campos={k:set(v) for k,v in fim.items()}
            for k,grupo in (('primera_b',caem[:nmetro]),('federal_a',caem[nmetro:])):
                campos[k].difference_update(caem);campos[k].update(grupo)
            destinos=cortes(campos);destinos[9:13]=zonas
            a=[2027,nmetro,*caem,*c['movimentos'][-1][2]]
            a.extend(x for t in destinos for x in (len(t),*t))
            yield {'ato':a,'destinos':destinos,'origens':origens,'repescagem':rep,
                   'direitos':[t for _,_,clubs in c['movimentos'] for t in clubs]}


def testar(candidata,join):
    casos=list(referencias(candidata))
    fn=WinDLL(str(join/'fl26join.dll')).fl26_join_argentina_inscricoes
    fn.argtypes=[POINTER(c_uint32),c_int];fn.restype=c_int
    with TemporaryDirectory(dir=join.parent) as tmp:
        exe=Path(tmp)/'campos.exe'
        subprocess.run([ZIG,'cc','-O2','-UNDEBUG',DIR/'test_virada_campos.c','-o',exe],check=True)
        for c in casos:
            a=c['ato'];v=(c_uint32*len(a))(*a)
            check(fn(v,len(a)-1)==0 and fn(v,len(a))==len(a),'Leitura da edição argentina divergente')
            campo=[k for t in c['origens'] for k in (len(t),*t)]
            n=[*campo,*c['direitos'],*c['repescagem'],len(a),*a]
            c['replay']=subprocess.check_output([exe],input=' '.join(map(str,n)),text=True,encoding='utf8').strip()
            print(f"B com {20+a[1]} clubes. {c['replay']}")
    return casos


def publicar(candidata,swiss,join,novo_swiss,novo_join):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),'Selecione a candidata')
    s=candidata/'SiderAddons/modules';e=candidata/'FL26 Mod Studio/pack/modules'
    antes={};novos={}
    for nome,origem,novo in (('fl26brasil.dll',swiss,novo_swiss),('fl26join.dll',join,novo_join)):
        a=(s/nome,e/nome);antes.update({p:p.read_bytes() for p in a})
        check(antes[a[0]]==antes[a[1]]==(origem/nome).read_bytes(),'Origem divergente '+nome)
        novos.update(dict.fromkeys(a,(novo/nome).read_bytes()))
    a=(s/'brasil_config.lua',e/'brasil_config.lua');antes.update({p:p.read_bytes() for p in a})
    check(antes[a[0]]==antes[a[1]],'Leitores Lua divergentes')
    lua=leitor(antes[a[0]]);testar_leitor(lua);novos.update(dict.fromkeys(a,lua))
    r=candidata/'Conferencia/ordem2/virada-argentina-inscricoes.json'
    check(not r.exists(),'Virada já publicada')
    relatório={'fonte_join':str(novo_join.relative_to(PROJECT)),'fonte_swiss':str(novo_swiss.relative_to(PROJECT)),
               'sha256_dll':sha256(novos[s/'fl26brasil.dll']).hexdigest(),'manifestos_de_bancada':testar(candidata,novo_join),
               'limite':'Campos projetados no ensaio. A receita aguarda as listas da edição e os resultados fechados no save. '
                        'A geração futura do Regional precisa das zonas e regras correspondentes ao campo inscrito.'}
    antes[r]=None;novos[r]=(json.dumps(relatório,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(novos,antes))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('swiss','join','novo_swiss','novo_join'):
        p.add_argument(n,type=Path)
    p.add_argument('--publicar',type=Path);p.add_argument('--testar',type=Path)
    a=p.parse_args();ps=[getattr(a,n).resolve() for n in ('swiss','join','novo_swiss','novo_join')]
    if a.publicar:
        print(publicar(a.publicar.resolve(strict=True),*ps))
    elif a.testar:
        testar(a.testar.resolve(strict=True),ps[-1])
    else:
        compor(*ps)
