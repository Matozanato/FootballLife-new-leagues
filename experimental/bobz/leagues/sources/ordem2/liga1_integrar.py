"""Integra o playoff da Liga1 do Peru e o bônus anual da Copa Caliente."""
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


def compor(anterior,saida):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    for arq in ('liga1_runtime.h','caliente_runtime.h'):
        shutil.copy2(DIR/arq,saida/arq)
    alteracoes={
        'copa_venezuela.h':[
            ('  if (remaining!=(turno==3 ? 182u : turno ? 91u : n==17 ? 21u : n==8 ? 24u : n==19 ? 54u : 60u)) return 0;',
             '  unsigned esperado=reg==226 ? (turno==3 ? 306u : 153u) :\n'
             '    (turno==3 ? 182u : turno ? 91u : n==17 ? 21u : n==8 ? 24u : n==19 ? 54u : 60u);\n'
             '  if (remaining!=esperado) return 0;')],
        'liga2_finais.h':[
            ('#define PE2_LIGA 344u','static void caliente_bonus(br_row_t*,unsigned,int);\n\n#define PE2_LIGA 344u'),
            ('      br_count(acumulada,18,regs,6,ano,0,NULL,0,1);',
             '      br_count(acumulada,18,regs,6,ano,0,NULL,0,1);\n      caliente_bonus(acumulada,18,ano);'),
            ('  for (unsigned i=0;i<18;i++) if (tabela[i].played!=34) return 0;',
             '  for (unsigned i=0;i<18;i++) if (tabela[i].played!=34) return 0;\n  caliente_bonus(tabela,18,ano);')],
        'brasil_regional.h':[
            ('#include "liga2_finais.h"','#include "liga2_finais.h"\n#include "liga1_runtime.h"'),
            ('  caliente_tick(year,day);','  caliente_tick(year,day);\n  pe1_tick(year,day);')],
        'fl26swiss.c':[
            ('static uint32_t caliente_campeao(int ano);','static uint32_t caliente_campeao(int ano);\n'
             'static int pe1_ativo(void);\nstatic uint32_t pe1_campeao(int ano);'),
            ('  if (reg==543 && caliente_ativo()) return caliente_campeao(orc_cal_year());',
             '  if (reg==543 && caliente_ativo()) return caliente_campeao(orc_cal_year());\n'
             '  if (reg==226 && pe1_ativo()) return pe1_campeao(orc_cal_year());'),
            ('  if (cperu_proprio((uint16_t)reg) && reg!=cperu_registrando) return 0;',
             '  if (cperu_proprio((uint16_t)reg) && reg!=cperu_registrando) return 0;\n'
             '  if (reg==PE1_CHAVE && pe1_ativo()) return 0;')]}
    for nome,trocas in alteracoes.items():
        p=saida/nome
        s=p.read_text('utf8')
        for a,b in trocas:
            check(s.count(a)==1,'Ponto de composição divergente '+a)
            s=s.replace(a,b)
        p.write_text(s,'utf8')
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
    receita=caminhos[0].read_bytes()
    check(receita==caminhos[1].read_bytes(),'Receitas divergentes')
    nl=b'\r\n' if b'\r\n' in receita else b'\n'
    receita+=nl.join((b'lphase 226 1250 2',b'lpname 1250 Play-Offs Liga1',b''))
    banco=table_dir(mundo)
    p=banco/'CompetitionRegulation.bin'
    regs=index(p,'CompetitionRegulation')
    check(1250 not in regs and cid(regs[226],8,2320)==232,'Reserva de playoffs da Liga1 divergente')
    reg=bytearray(regs[543]);reg[8],reg[2320]=232,0
    reg[:8]=struct.pack('<4H',0,1250,0,0)
    reg[11]=(reg[11]&192)|4
    reg[20:135]=b'Play-Offs Liga1'.ljust(115,b'\0')
    regs[1250]=bytes(reg)
    novo=empacotar(p,[regs[k] for k in sorted(regs)])
    with TemporaryDirectory(dir=fonte.parent) as tmp:
        bancada=Path(tmp)
        db=table_dir(bancada)
        db.mkdir(parents=True)
        for arq in banco.glob('*.bin'):
            if arq!=p:shutil.copy2(arq,db/arq.name)
        (db/p.name).write_bytes(novo)
        (bancada/'fl26world.txt').write_bytes(receita)
        validate(mundo,bancada)
    conferir(fonte/dll,receita)
    for teste in ('test_liga1.py','test_caliente.py','test_liga2_fases.py'):
        subprocess.run([sys.executable,'-X','utf8','-B',DIR/teste,fonte],check=True)
    dados=dict.fromkeys(copias,(fonte/dll).read_bytes())
    dados.update(dict.fromkeys(caminhos,receita))
    dados[p]=novo
    rel={'cid':232,'rid':1250,'sha256':{'receita':sha256(receita).hexdigest(),'dll':sha256(dados[copias[0]]).hexdigest()},
         'fontes':['https://liga1.pe/wp-content/uploads/2026/03/Reglamento-Liga1-Te-Apuesto-2026.pdf',
                   'https://liga1.pe/tag/club-3/',
                   'https://fpf.org.pe/wp-content/uploads/2026/06/Reglamento-Copa-Caliente-de-la-Liga-2026-1.pdf'],
         'limites':['Final usa janela projetada', 'Empates integrais dependem de fair play',
                    'Bônus usado nos leitores da acumulada para a decisão e os acessos e descensos',
                    'Recopa e visualização do bônus nas páginas originais seguem pendentes']}
    p=candidata/'Conferencia/ordem2/liga1-playoffs.json'
    dados[p]=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados})


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('anterior',type=Path)
    p.add_argument('saida',type=Path)
    p.add_argument('--publicar',type=Path)
    a=p.parse_args()
    antes=a.anterior.resolve(strict=True)
    if a.publicar:
        print([p.name for p in publicar(a.publicar.resolve(strict=True),a.saida.resolve(strict=True),antes)])
    else:
        compor(antes,a.saida.resolve())
