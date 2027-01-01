"""Compõe a Segunda División chilena a partir dos confrontos publicados."""
import argparse
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys

from abertura import PROJECT, check, cid, index, table_dir, validate
from caliente_integrar import DIR, ZIG, dia
from caliente_publicar import conferir, gravar
from chile_segunda import EDICAO, apurar
from pacena import empacotar

CID=225
BASE=339
RIDS=(1363,2387,3411,4435)
CHAVE=5459


def campos():
    return dict(EDICAO['campos'], **apurar()['classificados'])


def cabecalho():
    def nums(v):
        return '{'+','.join(map(str,v))+'}'
    edicao=campos()
    linhas=['static const uint32_t ch3_abertura[2][7]={',
            *(nums(t<<14 for t in edicao[l])+',' for l in 'NS'),'};',
            'static const uint8_t ch3_calendario[4][42][3]={']
    for l in 'NSCD':
        v=edicao[l]
        jogos=sorted((r,v.index(a),v.index(b)) for r,_,a,b,*_ in EDICAO['partidas'][l])
        linhas.append('  '+nums(nums(j) for j in jogos)+',')
    return '\n'.join((*linhas,'};',''))


def compor(anterior,saida):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    shutil.copy2(DIR/'chile_segunda_runtime.h',saida/'chile_segunda_runtime.h')
    (saida/'chile_segunda_2026.h').write_text(cabecalho(),'utf8')
    for nome,a,b in (
        ('brasil_regional.h','#include "recopa_peru.h"','#include "recopa_peru.h"\n#include "chile_segunda_runtime.h"'),
        ('brasil_regional.h','  recopa_peru_tick(year,day);','  recopa_peru_tick(year,day);\n  ch3_tick(year,day);'),
        ('brasil_grid.h','value==1252','value==1363 || value==2387 || value==3411 || value==4435 || value==1252'),
        ('copa_venezuela.h','(turno==3 ? 306u : 153u) :','(turno==3 ? 306u : 153u) :\n    (!turno && n==7 && (reg==1363 || reg==2387 || reg==3411 || reg==4435)) ? 42u :'),
        ('fl26swiss.c','static int pe1_ativo(void);','static int ch3_ativo(void);\nstatic uint32_t ch3_campeao(int ano);\nstatic int pe1_ativo(void);'),
        ('fl26swiss.c','  if (reg==226 && pe1_ativo()) return pe1_campeao(orc_cal_year());',
         '  if (reg==226 && pe1_ativo()) return pe1_campeao(orc_cal_year());\n'
         '  if (reg==339 && ch3_ativo()) return ch3_campeao(orc_cal_year());'),
        ('fl26swiss.c','  if (liga3_proprio((uint16_t)reg) && reg!=liga3_registrando) return 0;',
         '  if (liga3_proprio((uint16_t)reg) && reg!=liga3_registrando) return 0;\n'
         '  if (ch3_proprio((uint16_t)reg) && reg!=ch3_registrando) return 0;'),
     ):
        p=saida/nome
        s=p.read_text('utf8')
        check(s.count(a)==1,'Ponto de composição divergente '+a)
        p.write_text(s.replace(a,b),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=saida,check=True)


def compor_join(anterior,saida):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    shutil.copy2(DIR/'primera_bc_join.h',saida/'primera_bc_join.h')
    p=saida/'fl26join.c'
    s=p.read_text('utf8')
    a='    int metro=p->up==335 && p->low==56320 && p->n==2;'
    b='''    uint32_t segunda[3], ascenso[16];
    int chile=0;
    if ((p->up==338 && p->low==339) || (p->up==339 && p->low==325)) {
      HMODULE layer=GetModuleHandleA("fl26brasil.dll");
      typedef int (*ch_read_fn)(int,uint32_t*,int);
      ch_read_fn ler=layer?(ch_read_fn)(void*)GetProcAddress(layer,"fl26_swiss_ch3_fechamento"):NULL;
      int year=calendar_closing_year(game_date())-1;
      int situacao=ler?ler(year,segunda,3):-1;
      if (situacao>=0) {
        /* A candidatura e a licença da ANFA precisam ser aplicadas antes da troca inferior. */
        if (p->low==325 || p->n!=1 || situacao!=3) continue;
        ch_read_fn topo=(ch_read_fn)(void*)GetProcAddress(layer,"fl26_swiss_ch_ascenso_order");
        if (!topo || topo(year,ascenso,16)!=16) continue;
        chile=1;
      }
    }
'''
    check(s.count(a)==1,'Ponto da virada divergente')
    s=s.replace(a,b+a)
    a='    if (metro || peru) {'
    b='''    if (chile) {
      if (na!=16 || nb!=14) continue;
      r=cal_swap_selected(la,na,lb,nb,ascenso+15,segunda,down,up,1);
    } else if (metro || peru) {'''
    check(s.count(a)==1,'Apuração na virada divergente')
    p.write_text(s.replace(a,b).replace('!metro && !peru','!metro && !peru && !chile'),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26join.dll',
                    'fl26join.c','-lkernel32'],cwd=saida,check=True)


def receita(raw):
    linhas=raw.decode('utf8').splitlines()
    idx,=[i for i,l in enumerate(linhas) if l.startswith('league 339 ')]
    check(' kickoff=200 ' in linhas[idx],'Calendário anterior divergente')
    linhas[idx]=linhas[idx].replace(' kickoff=200 ',' kickoff=79 ')
    calendario,=[i for i,l in enumerate(linhas) if l.startswith('xline fl26_swiss_br_dates ')]
    partida,=[i for i,l in enumerate(linhas) if l.startswith('xline fl26_swiss_br_fixture_days 2026 ')]
    for fase,rid in zip('NSCD',RIDS,strict=True):
        jogos=EDICAO['partidas'][fase]
        dias={r:min(dia(j[1]) for j in jogos if j[0]==r) for r in range(1,15)}
        linhas[calendario]+=' '+' '.join(map(str,(rid,14,*dias.values())))
        for r,data,a,b,*_ in jogos:
            if dias[r]!=dia(data):
                linhas[partida]+=' '+' '.join(map(str,(rid,a,b,dias[r],dia(data))))
    labels=('Zona Norte','Zona Sur','Liguilla por el Campeonato','Liguilla de Permanencia','Definiciones')
    for rid,nome in zip((*RIDS,CHAVE),labels,strict=True):
        linhas.extend((f'lphase {BASE} {rid} {2 if rid==CHAVE else 5}',f'lpname {rid} {nome}'))
    sep='\r\n' if b'\r\n' in raw else '\n'
    return (sep.join(linhas)+sep).encode()


def montar(mundo,palco):
    db=table_dir(mundo)
    destino=table_dir(palco)
    destino.mkdir(parents=True)
    regs=index(db/'CompetitionRegulation.bin','CompetitionRegulation')
    entradas=index(db/'CompetitionEntry.bin','CompetitionEntry')
    ids=[struct.unpack_from('<I',r)[0] for r in entradas.values() if cid(r,8,11)==CID]
    check(set(ids)==set(EDICAO['clubes'].values()) and len(ids)==14,'Campo físico da Segunda divergente')
    check(not set((*RIDS,CHAVE))&regs.keys() and cid(regs[BASE],8,2320)==CID,'RID ocupado ou base divergente')
    for rid,label in zip((*RIDS,CHAVE),('Zona Norte','Zona Sur','Liguilla Campeonato','Liguilla Permanencia','Definiciones'),strict=True):
        r=bytearray(regs[1744 if rid==CHAVE else BASE])
        r[:8]=struct.pack('<4H',0,rid,0,0)
        r[8],r[2320]=CID&255,CID>>8
        r[11]=(r[11]&192)|(2 if rid==CHAVE else 7)
        r[20:135]=label.encode().ljust(115,b'\0')
        regs[rid]=bytes(r)
    for p in db.glob('*.bin'):
        if p.name=='CompetitionRegulation.bin':
            (destino/p.name).write_bytes(empacotar(p,[regs[k] for k in sorted(regs)]))
        else:
            shutil.copy2(p,destino/p.name)
    (palco/'fl26world.txt').write_bytes(receita((mundo/'fl26world.txt').read_bytes()))
    validate(mundo,palco)
    rel={'cid':CID,'rids':(*RIDS,CHAVE),'resultados':apurar(),'fontes':EDICAO['fontes'],
         'edicao':EDICAO['observacoes']}
    (palco/'chile-segunda.json').write_text(json.dumps(rel,indent=2,ensure_ascii=False)+'\n','utf8')
    return rel


def publicar(candidata,palco,fontes,anterior,join,join_anterior):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),
          'Use a candidata portátil de desenvolvimento')
    base=candidata/'SiderAddons'
    mundo=base/'livecpk/_FL26Brasil'
    receitas=(base/'modules/fl26world.txt',mundo/'fl26world.txt')
    antes=receitas[0].read_bytes()
    rec=(palco/'fl26world.txt').read_bytes()
    check(receitas[1].read_bytes()==antes and receita(antes)==rec,'Receita anterior ou candidata divergente')
    validate(mundo,palco)
    mutacoes=dict.fromkeys(receitas,rec)
    hashes={}
    for nome,origem,destino in (('fl26brasil.dll',anterior,fontes),('fl26join.dll',join_anterior,join)):
        copias=(base/'modules'/nome,candidata/'FL26 Mod Studio/pack/modules'/nome)
        original=(origem/nome).read_bytes()
        check(all(p.read_bytes()==original for p in copias),'Composição anterior divergente: '+nome)
        novo=(destino/nome).read_bytes()
        hashes[nome]=sha256(novo).hexdigest()
        mutacoes.update(dict.fromkeys(copias,novo))
    verificacoes=conferir(fontes/'fl26brasil.dll',rec)
    from _ctypes import FreeLibrary
    lib=ctypes.CDLL(str(fontes/'fl26brasil.dll'))
    linhas=rec.decode().splitlines()
    try:
        for export in ('fl26_swiss_br_dates','fl26_swiss_br_fixture_days'):
            fn=getattr(lib,export)
            fn.argtypes=(ctypes.POINTER(ctypes.c_uint32),ctypes.c_int)
            l,=[l for l in linhas if l.startswith(f'xline {export} ')]
            args=list(map(int,l.split()[2:]))
            valor=fn((ctypes.c_uint32*len(args))(*args),len(args))
            check(valor>0,f'Diretiva recusada: {export}')
            verificacoes[export]=valor
        fases=[int(n) for l in linhas if l.startswith('lphase ') for n in l.split()[1:]]
        n=lib.fl26_swiss_lphase((ctypes.c_uint32*len(fases))(*fases),len(fases))
        check(n==len(fases)//3,'Fases recusadas')
        verificacoes['fl26_swiss_lphase']=n
        getattr(lib,'fl26_swiss_ch3_fechamento')
    finally:
        FreeLibrary(lib._handle)
    teste=subprocess.run([sys.executable,'-X','utf8','-B',DIR/'test_chile_segunda.py',fontes],
                         text=True,encoding='utf8',capture_output=True,check=True)
    nome='CompetitionRegulation.bin'
    mutacoes[table_dir(mundo)/nome]=(table_dir(palco)/nome).read_bytes()
    rel=json.loads((palco/'chile-segunda.json').read_bytes())
    rel.update(sha256=dict(hashes,receita=sha256(rec).hexdigest()),validacao=verificacoes,
               replay=teste.stdout.splitlines(),pendencias=[
                   'Virada com a Tercera A aguarda campo e licença da ANFA.',
                   'Grades e zonas de 2027 usam a referência de 2026 até publicação. Os recém-chegados preenchem lugares vagos.',
                   'Dias futuros, desempates por cartões e apresentação em jogo aguardam conferência.',
                   'Sanções da edição real constam da apuração histórica. A simulação joga os confrontos normalmente.',
               ])
    mutacoes[candidata/'Conferencia/ordem2/chile-segunda.json']=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(mutacoes,{p:p.read_bytes() if p.exists() else None for p in mutacoes}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('anterior',type=Path)
    p.add_argument('saida',type=Path)
    p.add_argument('--banco',action='store_true')
    p.add_argument('--join',action='store_true')
    a=p.parse_args()
    if a.banco:print(montar(a.anterior.resolve(strict=True),a.saida.resolve()))
    elif a.join:compor_join(a.anterior.resolve(strict=True),a.saida.resolve())
    else:compor(a.anterior.resolve(strict=True),a.saida.resolve())
