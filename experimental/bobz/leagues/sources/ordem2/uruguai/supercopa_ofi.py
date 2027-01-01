"""Publica a Supercopa entre campeões das divisões A e B da OFI."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys

from integrar_d import PROJECT, check, cid, index, table_dir, u32, validate
from ofi import classificar
from test_nativo import ZIG

DIR=Path(__file__).resolve().parent
sys.path.insert(0,str(PROJECT/'expansao/ordem2'))
from caliente_publicar import conferir, gravar
from pacena import empacotar

CID,RID=843,64127
FONTES=[
    'https://ofi.org.uy/news/images/actas/ACTA2526_34.pdf',
    'https://www.eltelegrafo.com/2026/05/polancos-de-nueva-palmira-se-quedo-con-la-supercopa-de-ofi/',
    'https://ofi.com.uy/news/images/circulares/2824_Calendario_de_Competencias_OFI_2027.pdf',
    'https://ofi.org.uy/news/index.php/component/k2/item/23323-juanico-empato-y-se-quedo-con-el-titulo-de-clubes-b',
    'https://cadenadelmar.uy/deporte/libertad-supercopa-ofi-2027-enfrentara-a-juanico-por-el-titulo-23587',
]


def receita(raw):
    nl='\r\n' if b'\r\n' in raw else '\n'
    return raw+(nl.join((f'lphase {RID} {RID} 2',f'lpname {RID} Supercopa de Clubes de OFI'))+nl).encode()


def montar(mundo,palco):
    db=table_dir(mundo);dest=table_dir(palco);dest.mkdir(parents=True)
    tabs={n:index(db/(n+'.bin'),n) for n in ('Competition','CompetitionRegulation','CompetitionEntry')}
    co,r,e=tabs.values();ranks=classificar();campo=[ranks[z]['campeao'] for z in ('A','B')]
    check(CID not in co and RID not in r and set(campo)<=index(db/'Team.bin','Team').keys(),'Supercopa ocupada ou campeão ausente')
    row=bytearray(co[443]);row[5],row[7]=CID&255,CID>>8
    row[8:]=b'UY_OFI_SUPERCOPA'.ljust(len(row)-8,b'\0');co[CID]=bytes(row)
    row=bytearray(r[545]);row[:8]=struct.pack('<4H',0,RID,0,0)
    row[8],row[2320]=CID&255,CID>>8;row[11]=(row[11]&192)|2
    row[20:135]=b'Supercopa de Clubes de OFI'.ljust(115,b'\0');r[RID]=bytes(row)
    maior=max(e);ref=next(v for v in e.values() if cid(v,8,11)==443)
    for i,t in enumerate(campo,1):
        row=bytearray(ref);struct.pack_into('<II',row,0,t,maior+i)
        row[8],row[11],row[9]=CID&255,CID>>8,i;e[maior+i]=bytes(row)
    for p in db.glob('*.bin'):
        if p.stem in tabs: (dest/p.name).write_bytes(empacotar(p,[tabs[p.stem][i] for i in sorted(tabs[p.stem])]))
        else: shutil.copy2(p,dest/p.name)
    (palco/'fl26world.txt').write_bytes(receita((mundo/'fl26world.txt').read_bytes()))
    validate(mundo,palco)


def compor(anterior,saida):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.o','*.lib','*.exe'))
    shutil.copy2(DIR/'supercopa_ofi_runtime.h',saida)
    for n,a,b in (
        ('brasil_regional.h','#include "apf_intermedia_runtime.h"','#include "apf_intermedia_runtime.h"\n#include "supercopa_ofi_runtime.h"'),
        ('brasil_regional.h','  ofib_tick(year,day);','  ofib_tick(year,day);\n  ofi_super_tick(year,day);'),
        ('brasil_engine.h','{64024,64024,64024,64024,64024,64024}};','{64024,64024,64024,64024,64024,64024},{64127}};'),
        ('brasil_engine.h','{50,51,52,53,55,54}}','{50,51,52,53,55,54},{54}}'),
        ('brasil_engine.h','  if (cp==BR_LOCAL_CP+30','  if (cp==BR_LOCAL_CP+31 && ofi_super_ativa()) return OFI_SUPER;\n  if (cp==BR_LOCAL_CP+30'),
        ('brasil_engine.h','  if (reg==PA_KO','  if (reg==OFI_SUPER && ofi_super_ativa()) return BR_LOCAL_CP+31;\n  if (reg==PA_KO'),
        ('brasil_engine.h','cp<=BR_LOCAL_CP+30','cp<=BR_LOCAL_CP+31'),
        ('brasil_engine.h','1,3,4,8,1,1,2,1,6};','1,3,4,8,1,1,2,1,6,1};'),
        ('fl26swiss.c','static int apf_honor_ativa(void);','static int ofi_super_ativa(void);\n'
         'static uint32_t ofi_super_campeao(int ano);\nstatic int apf_honor_ativa(void);'),
        ('fl26swiss.c','  if (reg==542 && apf_honor_ativa())',
         '  if (reg==64127 && ofi_super_ativa()) return ofi_super_campeao(orc_cal_year());\n  if (reg==542 && apf_honor_ativa())'),
        ('fl26swiss.c','  if (apf_nb_propria((uint16_t)reg)',
         '  if (reg==OFI_SUPER && ofi_super_ativa()) return 0;\n  if (apf_nb_propria((uint16_t)reg)'),
    ):
        p=saida/n;s=p.read_text('utf8')
        check(s.count(a)==1,'Composição Supercopa OFI divergente '+a);p.write_text(s.replace(a,b),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=saida,check=True)


def publicar(candidata,palco,fonte,anterior):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),'Use a candidata de desenvolvimento')
    s=candidata/'SiderAddons';m=s/'livecpk/_FL26Brasil';cfg=(s/'modules/fl26world.txt',m/'fl26world.txt')
    raw=cfg[0].read_bytes();novo=(palco/'fl26world.txt').read_bytes()
    n='fl26brasil.dll';dll=(s/'modules'/n,candidata/'FL26 Mod Studio/pack/modules'/n)
    check(cfg[1].read_bytes()==raw and receita(raw)==novo and all(p.read_bytes()==(anterior/n).read_bytes() for p in dll),
          'Composição anterior divergente')
    validate(m,palco)
    entrada=index(table_dir(palco)/'CompetitionEntry.bin','CompetitionEntry')
    check([u32(v,0) for v in entrada.values() if cid(v,8,11)==CID]==[78817,78850],'Vagas físicas da OFI divergentes')
    replay=subprocess.check_output([sys.executable,'-X','utf8','-B',DIR/'test_supercopa_ofi.py',fonte],encoding='utf8')
    dados=dict.fromkeys(cfg,novo);dados.update(dict.fromkeys(dll,(fonte/n).read_bytes()))
    for n in ('Competition.bin','CompetitionRegulation.bin','CompetitionEntry.bin'):
        dados[table_dir(m)/n]=(table_dir(palco)/n).read_bytes()
    rel={'cid':CID,'rid':RID,'fontes':FONTES,'abertura_2027':[78817,78850],'replay':replay.splitlines(),
         'controles':conferir(fonte/'fl26brasil.dll',novo),
         'limites':['A janela oficial é 24–25/04/2027. A candidata usa o primeiro dia e mantém o mando nominal até a confirmação da sede.',
                    'Nos testes de empate, o leitor usa os pênaltis. O rito e a sede de 2027 aguardam boletim próprio.'],
         'sha256':{str(p.relative_to(candidata)):sha256(x).hexdigest() for p,x in dados.items()}}
    dados[candidata/'Conferencia/ordem2/supercopa-ofi.json']=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('destino',type=Path)
    s=p.add_mutually_exclusive_group(required=True);s.add_argument('--fontes',type=Path);s.add_argument('--banco',type=Path)
    s.add_argument('--publicar',nargs=3,type=Path)
    a=p.parse_args();d=a.destino.resolve()
    if a.fontes: compor(a.fontes.resolve(strict=True),d)
    elif a.banco: montar(a.banco.resolve(strict=True)/'SiderAddons/livecpk/_FL26Brasil',d)
    else: print(publicar(d,*(v.resolve(strict=True) for v in a.publicar)))
