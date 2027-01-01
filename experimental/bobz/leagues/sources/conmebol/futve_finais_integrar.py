"""Compõe os cinco regulamentos da fase final da elite da Liga FUTVE."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

from futve_finais import DIR, EDICAO, RIDS, apurar, configurar
from futve import DATAS, DESVIOS, PROJECT, campeonato, check, index, table_dir
from equador import conferir
from expandir import cid, validate
from pacena import ZIG, empacotar

sys.path.insert(0,str(DIR.parent/'brasil'))
from adesao_paulista import gravar

CID=236
NOMES=('Cuadrangulares del Apertura','Cuadrangulares del Clausura','Final del Apertura',
       'Final del Clausura','Final Absoluta')


def cabecalho():
    turnos=configurar()
    def c(seq):
        return '{'+','.join(map(str,seq))+'}'
    linhas=['static const uint8_t ven_elite_sorteio[2][8]={'+','.join(c(r[0]) for r in turnos)+'};',
            'static const uint16_t ven_elite_datas[2][7]={',
            '  '+c((121,128,131,134,142,149,157))+',',
            '  '+c((296,299,303,307,311,325,332))+',',
            '};','static const uint8_t ven_elite_2026[2][24][3]={']
    for _,campo,jogos,_ in turnos:
        linhas.append('  {'+','.join(c((r,campo.index(a),campo.index(b))) for r,_,a,b,_,_ in jogos)+'},')
    return '\n'.join((*linhas,'};',''))


def compor(anterior,fonte):
    shutil.copytree(anterior,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    shutil.copy2(DIR/'futve_finais_runtime.h',fonte/'futve_finais_runtime.h')
    (fonte/'futve_finais_edicao.h').write_text(cabecalho(),'utf8')
    mudancas={
        'brasil_grid.h': [('|| value==4637 || value==5661', '|| value==4637 || value==5661 || value==1252 || value==2276')],
        'copa_venezuela.h': [
            ('int apertura,br_row_t* rows', 'int turno,br_row_t* rows'),
            ('if (apertura && p->leg) continue;', 'if ((turno==1 && p->leg) || (turno==2 && !p->leg)) continue;'),
            ('if (remaining!=(apertura ? 91u : n==19 ? 54u : 60u)) return 0;',
             'if (remaining!=(turno==3 ? 182u : turno ? 91u : n==8 ? 24u : n==19 ? 54u : 60u)) return 0;'),
            ('if (!needed[h][a]) { if (apertura) continue; return 0; }',
             'if (!needed[h][a]) { if (turno==1 || turno==2) continue; return 0; }'),
        ],
        'brasil_regional.h': [
            ('#include "apf_copa_runtime.h"', '#include "apf_copa_runtime.h"\n#include "futve_finais_runtime.h"'),
            ('  apf_copa_tick(year,day);', '  apf_copa_tick(year,day);\n  ven_elite_tick(year,day);'),
        ],
        'fl26swiss.c': [
            ('  if (apf_copa_proprio((uint16_t)reg) && reg!=apf_tri_registrando) return 0;',
             '  if (apf_copa_proprio((uint16_t)reg) && reg!=apf_tri_registrando) return 0;\n'
             '  if (ven_elite_reg((uint16_t)reg) && reg!=ven_elite_registrando) return 0;'),
        ],
    }
    for nome,trocas in mudancas.items():
        p=fonte/nome
        s=p.read_text('utf8')
        for a,b in trocas:
            check(s.count(a)==1,'Composição FUTVE diverge em '+a)
            s=s.replace(a,b)
        p.write_text(s,'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


def receita(raw,clubes):
    _,datas_antigas,desvios_antigos=campeonato(clubes,20)
    _,datas_novas,desvios_novos=campeonato(clubes)
    linhas=raw.decode('utf8').splitlines()
    p,=[i for i,l in enumerate(linhas) if l.startswith('rcal 228 ')]
    check(linhas[p]=='rcal 228 20 290 0 0 32 2','Calendário da elite de origem diverge')
    linhas[p]=linhas[p].replace('228 20 ','228 21 ',1)
    def substituir(prefixo,largura,antes,depois):
        p,=[i for i,l in enumerate(linhas) if l.startswith(prefixo)]
        vals=list(map(int,linhas[p][len(prefixo):].split()))
        out=[];antigos=[]
        if largura==5:
            check(vals[0]==2026 and (len(vals)-1)%5==0,'Formato de remarcações inválido')
            out.append(vals.pop(0))
        i=0
        while i<len(vals):
            j=i+(largura or 2+vals[i+1])
            (antigos if vals[i]==228 else out).extend(vals[i:j])
            i=j
        check(antigos==antes and i==len(vals),'Receita anterior divergente em '+prefixo)
        linhas[p]=prefixo+' '.join(map(str,(*out,*depois)))
        return p
    d=substituir(DATAS,0,datas_antigas,datas_novas)
    a=substituir(DESVIOS,5,desvios_antigos,desvios_novos)
    for rid,(_,_,jogos,_) in zip(RIDS[:2],configurar(),strict=True):
        cal=[];desvios=[]
        for rd in range(1,7):
            rodada=[(dia,h,v) for r,dia,h,v,_,_ in jogos if r==rd]
            nominal=min(dia for dia,_,_ in rodada)
            cal.append(nominal)
            for dia,h,v in rodada:
                if dia!=nominal:
                    desvios.extend((rid,h,v,nominal,dia))
        linhas[d]+=' '+' '.join(map(str,(rid,6,*cal)))
        if desvios:
            linhas[a]+=' '+' '.join(map(str,desvios))
    for i,(rid,nome) in enumerate(zip(RIDS,NOMES,strict=True)):
        linhas.extend((f'lphase 228 {rid} {5 if i<2 else 2}',f'lpname {rid} {nome}'))
    sep='\r\n' if b'\r\n' in raw else '\n'
    return (sep.join(linhas)+sep).encode()


def publicar(candidata,fonte,anterior):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),
          'Identifique a candidata portátil da Ordem 2')
    mod=candidata/'SiderAddons/modules'
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    editor=candidata/'FL26 Mod Studio/pack/modules'
    nomes=(mod/'fl26world.txt',mundo/'fl26world.txt')
    raw=nomes[0].read_bytes()
    check(raw==nomes[1].read_bytes(),'Receitas da candidata divergem')
    dll='fl26brasil.dll'
    antes=(anterior/dll).read_bytes()
    check(all((d/dll).read_bytes()==antes for d in (mod,editor)),'Origem da DLL diverge')
    dados=dict.fromkeys((mod/dll,editor/dll),(fonte/dll).read_bytes())
    db=table_dir(mundo)
    banco=db/'CompetitionRegulation.bin'
    registros=index(banco,'CompetitionRegulation')
    check(not set(RIDS)&registros.keys() and cid(registros[228],8,2320)==CID,'Família de RIDs da Liga FUTVE ocupada')
    from integrar_piramides import campo
    _,clubes=campo(index(db/'CompetitionEntry.bin','CompetitionEntry').values(),CID)
    nova=receita(raw,clubes)
    conferir(fonte/dll,nova)
    for i,(rid,nome) in enumerate(zip(RIDS,NOMES,strict=True)):
        reg=bytearray(registros[228 if i<2 else 541]);reg[8],reg[2320]=CID&255,CID>>8
        reg[11]=(reg[11]&192)|(8 if i<4 else 2)
        reg[:8]=struct.pack('<4H',0,rid,0,0)
        reg[20:135]=nome.encode().ljust(115,b'\0')
        registros[rid]=bytes(reg)
    dados[banco]=empacotar(banco,[registros[k] for k in sorted(registros)])
    with TemporaryDirectory(dir=fonte.parent) as tmp:
        p=Path(tmp)
        destino=table_dir(p)
        destino.mkdir(parents=True)
        for arq in db.glob('*.bin'):
            alvo=destino/arq.name
            if arq==banco:
                alvo.write_bytes(dados[banco])
            else:
                shutil.copy2(arq,alvo)
        (p/'fl26world.txt').write_bytes(nova)
        validate(p)
        regs=index(destino/banco.name,'CompetitionRegulation')
        check(all(cid(regs[r],8,2320)==CID for r in RIDS),'Releitura da inscrição diverge')
        teste=Path(__file__).with_name('test_futve_finais.py')
        replay=subprocess.run([sys.executable,'-X','utf8','-B',teste,fonte],check=True,capture_output=True,text=True,
                              encoding='utf8',errors='replace').stdout.strip()
    dados.update(dict.fromkeys(nomes,nova))
    rel={'cid':CID,'rids':dict(zip(NOMES,RIDS,strict=True)),
         'clubes':clubes,'quadrangulares_2026':48,'resultados_alternativos':[apurar(t) for t in EDICAO['clausura']['final'][1:3]],
         'fontes':EDICAO['fontes'],'replay':replay.splitlines(),
         'projecoes':['Calendário começa em 22/01/2027 conforme o anúncio social oficial. O site cita 21/01, que cai numa quinta.',
                      'A ordem do mando da Final Absoluta de 2026 segue o tempo efetivo publicado para Táchira–Carabobo. Outras duplas de 2026 usam a acumulada.',
                      'A chave por posições e as datas de 2027 são provisórias. Ida e volta e o mando da volta seguem o anúncio.'],
         'sha256':{'receita':sha256(nova).hexdigest(),'dll':sha256(dados[mod/dll]).hexdigest()}}
    p=candidata/'Conferencia/ordem2/finais-liga-futve.json'
    dados[p]=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados})


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('anterior',type=Path)
    p.add_argument('fonte',type=Path)
    p.add_argument('--publicar',type=Path,metavar='CANDIDATA')
    a=p.parse_args()
    if a.publicar:
        print([p.name for p in publicar(a.publicar.resolve(strict=True),a.fonte.resolve(strict=True),
                                       a.anterior.resolve(strict=True))])
    else:
        compor(a.anterior.resolve(strict=True),a.fonte.resolve())
