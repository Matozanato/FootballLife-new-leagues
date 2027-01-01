"""Composição offline da troca anual entre a Primera B e a Primera C."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess

from primera_c_carreira import DIR, PROJECT, check, conferir, gravar


def compor_join(pasta):
    path=pasta/'fl26join.c'
    s=path.read_text('utf8')
    for a,b in (
        ('#ifndef FL26_JOIN_TEST\nstatic int cal_eligible',
         '#include "primera_bc_join.h"\n\n#ifndef FL26_JOIN_TEST\nstatic int cal_eligible'),
        ('    if(ra<0)ra=cal_table(p->up,ta,pa);\n    if(rb<0)rb=cal_table(p->low,tb,pb);',
         '    int metro=p->up==335 && p->low==56320 && p->n==2;\n'
         '    if (!metro && ra<0) ra=cal_table(p->up,ta,pa);\n'
         '    if (!metro && rb<0) rb=cal_table(p->low,tb,pb);'),
        ('    if (ra <= 0 || rb <= 0 || na <= 0 || nb <= 0) {',
         '    if (na <= 0 || nb <= 0 || (!metro && (ra <= 0 || rb <= 0))) {'),
        ('    int r = cal_swap(ta, pa, ra, la, &na, tb, pb, rb, lb, &nb, p->n, eligible, down, up);',
         '    int r;\n'
         '    if (metro) {\n'
         '      HMODULE layer=GetModuleHandleA("fl26brasil.dll");\n'
         '      typedef int (*pc_acessos_fn)(int,uint32_t*,int);\n'
         '      pc_acessos_fn sobe=layer?(pc_acessos_fn)(void*)GetProcAddress(layer,"fl26_swiss_pc_promovidos"):NULL;\n'
         '      pc_acessos_fn desce=layer?(pc_acessos_fn)(void*)GetProcAddress(layer,"fl26_swiss_pb_descensos"):NULL;\n'
         '      uint32_t subiram[2],cairam[2];\n'
         '      int year=calendar_closing_year(game_date())-1;\n'
         '      if (na!=22 || nb!=28 || !sobe || !desce || sobe(year,subiram,2)!=2 || desce(year,cairam,2)!=2) continue;\n'
         '      r=cal_swap_ids(la,na,lb,nb,cairam,subiram,down,up);\n'
         '    } else r=cal_swap(ta,pa,ra,la,&na,tb,pb,rb,lb,&nb,p->n,eligible,down,up);'),
    ):
        check(s.count(a)==1,'Ponto de integração da virada divergente: '+a)
        s=s.replace(a,b)
    path.write_text(s,'utf8')
    shutil.copy2(DIR/'primera_bc_join.h',pasta/'primera_bc_join.h')


def publicar(candidata,anterior_brasil,anterior_join,nova_brasil,novo_join):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),
          'Selecione a candidata de desenvolvimento')
    mod=candidata/'SiderAddons/modules'
    editor=candidata/'FL26 Mod Studio/pack/modules'
    receita=candidata/'SiderAddons/livecpk/_FL26Brasil/fl26world.txt'
    conferir(nova_brasil/'fl26brasil.dll',True)
    dados={}
    shas={}
    for nome,antiga,nova in (('fl26brasil.dll',anterior_brasil,nova_brasil),('fl26join.dll',anterior_join,novo_join)):
        for dest in (mod,editor):
            check((dest/nome).read_bytes()==(antiga/nome).read_bytes(),'Composição anterior divergente em '+nome)
            dados[dest/nome]=(nova/nome).read_bytes()
        shas[nome]=sha256(dados[mod/nome]).hexdigest()
    raw=receita.read_bytes()
    check(raw==(mod/receita.name).read_bytes(),'Receitas divergentes')
    for rid,k,q in ((335,b'demote=0',b'demote=2'),(56320,b'promote=0',b'promote=2')):
        linha,=[v for v in raw.splitlines() if v.startswith(f'league {rid} '.encode())]
        check(linha.count(k)==1,'Quantidade antiga de acessos ou descensos divergente')
        raw=raw.replace(linha,linha.replace(k,q),1)
    dados.update(dict.fromkeys((receita,mod/receita.name),raw))
    rel={'rids':[335,56320],'troca':2,'sha256':shas,
         'limitacao':'Se há empate em pontos na última vaga de descenso, a troca aguarda o desempate.'}
    dados[candidata/'Conferencia/ordem2/virada-argentina-b-c.json']=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('join',type=Path)
    p.add_argument('--publicar',nargs=3,type=Path,metavar=('CANDIDATA','BRASIL_ANTERIOR','BRASIL_NOVA'))
    a=p.parse_args()
    base=PROJECT/'.work/ordem2-seis/field-join-01'
    saida=a.join.resolve()
    if a.publicar:
        alvo,anterior,nova=(q.resolve(strict=True) for q in a.publicar)
        print(publicar(alvo,anterior,base,nova,saida))
    else:
        shutil.copytree(base,saida,ignore=shutil.ignore_patterns('*.dll','*.exe','*.lib','*.o'))
        compor_join(saida)
        zig=PROJECT/'.work/zig-0.15.2/ziglang/zig.exe'
        subprocess.run([zig,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26join.dll',
                        'fl26join.c','-lkernel32'],cwd=saida,check=True)
