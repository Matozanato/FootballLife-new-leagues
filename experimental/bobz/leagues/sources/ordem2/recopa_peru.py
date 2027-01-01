"""Instala a Recopa peruana com os resultados da Liga1 e da Copa Caliente."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

from abertura import PROJECT, check, cid, index, table_dir, validate
from caliente_integrar import DIR, ZIG
from caliente_publicar import conferir, gravar
from pacena import empacotar

CID=834
RID=64014


def compor(anterior,saida):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    shutil.copy2(DIR/'recopa_peru.h',saida/'recopa_peru.h')
    for nome,a,b in (
        ('brasil_regional.h','#include "liga1_runtime.h"','#include "liga1_runtime.h"\n#include "recopa_peru.h"'),
        ('brasil_regional.h','  pe1_tick(year,day);','  pe1_tick(year,day);\n  recopa_peru_tick(year,day);'),
        ('fl26swiss.c','  if (reg==PE1_CHAVE && pe1_ativo()) return 0;',
         '  if ((reg==PE1_CHAVE && pe1_ativo()) || (reg==PE1_RECOPA && recopa_peru_ativa())) return 0;'),
    ):
        p=saida/nome
        s=p.read_text('utf8')
        check(s.count(a)==1,'Ponto de composição divergente '+a)
        p.write_text(s.replace(a,b),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=saida,check=True)


def publicar(candidata,fonte,anterior):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),
          'Use a candidata portátil de desenvolvimento')
    base=candidata/'SiderAddons'
    mundo=base/'livecpk/_FL26Brasil'
    mod=base/'modules'
    dll='fl26brasil.dll'
    copias=(mod/dll,candidata/'FL26 Mod Studio/pack/modules'/dll)
    check(all(p.read_bytes()==(anterior/dll).read_bytes() for p in copias),'Composição anterior divergente')
    caminhos=(mod/'fl26world.txt',mundo/'fl26world.txt')
    raw=caminhos[0].read_bytes()
    check(raw==caminhos[1].read_bytes(),'Receitas divergentes')
    linhas=raw.decode('utf8').splitlines()
    idx,=[i for i,l in enumerate(linhas) if l.startswith('league 226 ')]
    check(' cup=543 ' in linhas[idx] and ' scup=' not in linhas[idx],'Regra da Recopa divergente')
    linhas[idx]=linhas[idx].replace(' cup=543 ',f' cup=543 scup={RID} ')
    linhas.append(f'dates {RID} like=23 days=23')
    sep='\r\n' if b'\r\n' in raw else '\n'
    rec=(sep.join(linhas)+sep).encode()
    banco=table_dir(mundo)
    nomes=('Competition','CompetitionRegulation','CompetitionEntry')
    paths=[banco/(n+'.bin') for n in nomes]
    comps,regs,entradas=[index(p,n) for p,n in zip(paths,nomes,strict=True)]
    check(CID not in comps and RID not in regs and 62990 not in regs,'Reserva da Recopa ocupada')
    modelo=regs[542]
    dono=cid(modelo,8,2320)
    cp=bytearray(comps[dono]);cp[5],cp[7]=CID&255,CID>>8
    cp[3]=comps[441][3]
    cp[8:]=b'PERU_RECOPA_DE_LA_LIGA'.ljust(len(cp)-8,b'\0')
    comps[CID]=bytes(cp)
    r=bytearray(modelo);r[8],r[2320]=CID&255,CID>>8
    r[:8]=struct.pack('<4H',0,RID,0,0);r[11]=(r[11]&192)|2
    r[20:135]=b'Recopa de la Liga'.ljust(115,b'\0')
    regs[RID]=bytes(r)
    modelo=next(row for row in entradas.values() if cid(row,8,11)==232)
    # Sporting Cristal e o finalista direto da Liga1 no campo de edição.
    # A carreira substitui os dois pela decisão anterior.
    clubes=(2216,2287)
    max_id=max(entradas)
    for i,tid in enumerate(clubes,1):
        row=bytearray(modelo);row[8],row[9],row[11]=CID&255,i,CID>>8
        struct.pack_into('<II',row,0,tid,max_id+i)
        entradas[max_id+i]=bytes(row)
    dados=dict.fromkeys(copias,(fonte/dll).read_bytes())
    dados.update(dict.fromkeys(caminhos,rec))
    with TemporaryDirectory(dir=fonte.parent) as tmp:
        etapa=Path(tmp)
        db=table_dir(etapa)
        db.mkdir(parents=True)
        for p,tab in zip(paths,(comps,regs,entradas),strict=True):
            n=empacotar(p,[tab[k] for k in sorted(tab)])
            dados[p]=n
            (db/p.name).write_bytes(n)
        for p in banco.glob('*.bin'):
            if p not in paths:shutil.copy2(p,db/p.name)
        (etapa/'fl26world.txt').write_bytes(rec)
        validate(mundo,etapa)
    conferir(fonte/dll,rec)
    subprocess.run([sys.executable,'-X','utf8','-B',DIR/'test_liga1.py',fonte],check=True)
    rel={'cid':CID,'rid':RID,'campo_provisorio':clubes,'dia_projetado':'24 de janeiro',
         'fontes':['https://fpf.org.pe/wp-content/uploads/2026/06/Reglamento-Copa-Caliente-de-la-Liga-2026-1.pdf',
                   'https://www.eldiez.com.pe/futbol-peruano/supercopa-peruana-se-jugaria-en-el-extranjero-pais-y-fecha-tentativa-para-disputarla-estados-unidos-sporting-cristal-noticia/'],
         'sha256':{'recopa':sha256(rec).hexdigest(),'dll':sha256(dados[copias[0]]).hexdigest()},
         'pendencias':['Data, sede e formato oficiais da LFPP','Inscrição em save anterior sem resultados retidos']}
    p=candidata/'Conferencia/ordem2/recopa-peru.json'
    dados[p]=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados})


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('anterior',type=Path)
    p.add_argument('saida',type=Path)
    p.add_argument('--publicar',type=Path)
    a=p.parse_args()
    antes=a.anterior.resolve(strict=True)
    if a.publicar:print([p.name for p in publicar(a.publicar.resolve(strict=True),a.saida.resolve(strict=True),antes)])
    else:compor(antes,a.saida.resolve())
