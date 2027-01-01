"""Conecta a classificação da Liga2 à virada da Liga1 peruana."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess

from liga2_fases import ORIGEM,PROJECT,check,conferir,gravar


def compor(origem,brasil,join):
    shutil.copytree(origem,brasil,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    shutil.copy2(ORIGEM/'liga2_finais.h',brasil/'liga2_finais.h')
    anterior=PROJECT/'.work/ordem2-raiz/primera-c/join-virada-01'
    shutil.copytree(anterior,join,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    shutil.copy2(ORIGEM/'primera_bc_join.h',join/'primera_bc_join.h')
    path=join/'fl26join.c'
    s=path.read_text('utf8')
    for a,b in (
        ('    int metro=p->up==335 && p->low==56320 && p->n==2;',
         '    int metro=p->up==335 && p->low==56320 && p->n==2;\n'
         '    int peru=p->up==226 && p->low==344 && p->n==2;'),
        ('!metro && ra<0','!metro && !peru && ra<0'),
        ('!metro && rb<0','!metro && !peru && rb<0'),
        ('!metro && (ra <= 0 || rb <= 0)','!metro && !peru && (ra <= 0 || rb <= 0)'),
        ('    if (metro) {','    if (metro || peru) {'),
        ('GetProcAddress(layer,"fl26_swiss_pc_promovidos")','GetProcAddress(layer,peru?"fl26_swiss_pe2_fechamento":"fl26_swiss_pc_promovidos")'),
        ('GetProcAddress(layer,"fl26_swiss_pb_descensos")','GetProcAddress(layer,peru?"fl26_swiss_pe1_descensos":"fl26_swiss_pb_descensos")'),
        ('uint32_t subiram[2],cairam[2];','uint32_t subiram[4],cairam[2];'),
        ('if (!sobe || !desce || sobe(year,subiram,2)!=2 || desce(year,cairam,2)!=2) continue;',
         'int entradas=peru?4:2;\n'
         '      if (na!=(peru?18:22) || nb!=(peru?18:28) || !sobe || !desce ||\n'
         '          sobe(year,subiram,entradas)!=entradas || desce(year,cairam,2)!=2) continue;'),
        ('cal_pc_swap(la,na,lb,nb,cairam,subiram,down,up)','cal_swap_ids(la,na,lb,nb,cairam,subiram,down,up)'),
    ):
        check(s.count(a)==1,'Ponto de integração divergente: '+a)
        s=s.replace(a,b)
    path.write_text(s,'utf8')
    zig=PROJECT/'.work/zig-0.15.2/ziglang/zig.exe'
    for pasta,src,dll in ((brasil,'fl26swiss.c','fl26brasil.dll'),(join,'fl26join.c','fl26join.dll')):
        subprocess.run([zig,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o',dll,src,'-lkernel32'],cwd=pasta,check=True)


def publicar(candidata,origem,brasil,join):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),'Use a candidata de desenvolvimento')
    mod=candidata/'SiderAddons/modules'
    editor=candidata/'FL26 Mod Studio/pack/modules'
    anterior=PROJECT/'.work/ordem2-raiz/primera-c/join-virada-01'
    receita=(mod/'fl26world.txt').read_bytes()
    check(receita==(candidata/'SiderAddons/livecpk/_FL26Brasil/fl26world.txt').read_bytes(),'Receitas divergentes')
    for rid,termo in ((226,b' demote=2 '),(344,b' above=226 promote=2 ')):
        l,=[l for l in receita.splitlines() if l.startswith(f'league {rid} '.encode())]
        check(termo in l,'Troca Liga1/Liga2 ausente da receita')
    conferir(brasil/'fl26brasil.dll',receita)
    dados={}
    shas={}
    for pasta,antiga,dll in ((brasil,origem,'fl26brasil.dll'),(join,anterior,'fl26join.dll')):
        for p in (mod,editor):
            check((p/dll).read_bytes()==(antiga/dll).read_bytes(),'Composição anterior divergente em '+dll)
            dados[p/dll]=(pasta/dll).read_bytes()
        shas[dll]=sha256(dados[mod/dll]).hexdigest()
    rel={'rids':[226,344],'trocas':2,'sha256':shas,'promovidos':'Art. 9.1 a 9.3 da Liga2',
         'dependencia':'A troca com Liga3 ainda depende do cadastro e da sua classificação final.'}
    p=candidata/'Conferencia/ordem2/virada-peru-liga1-liga2.json'
    dados[p]=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('origem','brasil','join'):
        p.add_argument(k,type=Path)
    p.add_argument('--publicar',type=Path)
    a=p.parse_args()
    origem=a.origem.resolve(strict=True)
    brasil=a.brasil.resolve()
    join=a.join.resolve()
    if a.publicar:
        print(publicar(a.publicar.resolve(strict=True),origem,brasil,join))
    else:
        compor(origem,brasil,join)
