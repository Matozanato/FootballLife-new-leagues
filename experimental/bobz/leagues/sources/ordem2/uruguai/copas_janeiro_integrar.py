"""Compõe a Supercopa e a edição de 2026 da Copa de la Liga AUF."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys

from primera_auf import EDICAO, vencedor
from primera_auf_integrar import DIR, PROJECT, ZIG, check, conferir, dia, empacotar, gravar, index, table_dir, validate, vetor
from abertura import cid

CID,RID=835,64122
SUPER=443


def cabecalho():
    ref=EDICAO['jogos']['copa_liga']
    fases=[sorted((j for j in ref if j[0]==f),key=lambda j:j[1]) for f in range(1,5)]
    campo=[i for j in fases[0] for i in j[2:4]]
    ordem=[]
    for anteriores,atuais in zip(fases,fases[1:]):
        ganhos=[vencedor(j) for j in anteriores]
        ordem.extend(ganhos.index(i) for j in atuais for i in j[2:4])
    datas=[(dia(j[1]),0) for f in fases for j in f]
    return (f'static const unsigned ur_ligacup_2026_campo[16]={vetor(campo)};\n'
            f'static const unsigned ur_ligacup_2026_ordem[14]={vetor(ordem)};\n'
            'static const uint16_t ur_ligacup_2026_datas[15][2]={'+','.join(vetor(v) for v in datas)+'};\n')


def compor(anterior,saida):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    shutil.copy2(DIR/'copas_janeiro_runtime.h',saida)
    (saida/'copas_janeiro_2026.h').write_text(cabecalho(),'utf8')
    for arquivo,a,b in (
        ('brasil_regional.h','#include "segunda_auf_runtime.h"','#include "segunda_auf_runtime.h"\n#include "copas_janeiro_runtime.h"'),
        ('brasil_regional.h','  ur2_tick(year,day);','  ur2_tick(year,day);\n  ur_copas_tick(year,day);'),
        ('brasil_engine.h','{2393,2393,2393}}','{2393,2393,2393},{545},{64122,64122,64122,64122}}'),
        ('brasil_engine.h','{50,51,52}}','{50,51,52},{54},{51,52,53,54}}'),
        ('brasil_engine.h','  if (cp==BR_LOCAL_CP+11 && ur2_ativa()) return UR2_PLAY;',
         '  if (cp==BR_LOCAL_CP+11 && ur2_ativa()) return UR2_PLAY;\n'
         '  if (cp==BR_LOCAL_CP+12 && ur_copas_ativas()) return UR_SUPER;\n'
         '  if (cp==BR_LOCAL_CP+13 && ur_copas_ativas()) return UR_LIGACUP;'),
        ('brasil_engine.h','  if (reg==UR2_PLAY && ur2_ativa()) return BR_LOCAL_CP+11;',
         '  if (reg==UR2_PLAY && ur2_ativa()) return BR_LOCAL_CP+11;\n'
         '  if (reg==UR_SUPER && ur_copas_ativas()) return BR_LOCAL_CP+12;\n'
         '  if (reg==UR_LIGACUP && ur_copas_ativas()) return BR_LOCAL_CP+13;'),
        ('brasil_engine.h','if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+11)','if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+13)'),
        ('brasil_engine.h','paginas[]={6,2,2,1,5,5,7,4,1,7,3,3};','paginas[]={6,2,2,1,5,5,7,4,1,7,3,3,1,4};'),
        ('fl26swiss.c','static int aucup_ativa(void);','static int ur_copas_ativas(void);\n'
         'static uint32_t ur_copa_jan_vencedor(uint16_t rid,int ano);\nstatic int aucup_ativa(void);'),
        ('fl26swiss.c','  if (reg==544 && aucup_ativa()) return aucup_campeao(orc_cal_year());',
         '  if (reg==544 && aucup_ativa()) return aucup_campeao(orc_cal_year());\n'
         '  if ((reg==545 || reg==64122) && ur_copas_ativas()) return ur_copa_jan_vencedor(reg,orc_cal_year());'),
        ('fl26swiss.c','(reg==544 && aucup_ativa())) return winner_now(reg);',
         '(reg==544 && aucup_ativa()) || ((reg==545 || reg==64122) && ur_copas_ativas())) return winner_now(reg);'),
        ('fl26swiss.c','    const cal_scup_t* cs = &g_cal_scup[i];\n    unsigned char* rec = get_rec(cs->reg);',
         '    const cal_scup_t* cs = &g_cal_scup[i];\n    if (cs->reg==UR_SUPER && ur_copas_ativas()) continue;\n'
         '    unsigned char* rec = get_rec(cs->reg);'),
        ('fl26swiss.c','  if (ur2_ativa() && (reg==UR2_PLAY || (reg==UR2_GROUP && reg!=ur2_registrando))) return 0;',
         '  if (ur2_ativa() && (reg==UR2_PLAY || (reg==UR2_GROUP && reg!=ur2_registrando))) return 0;\n'
         '  if ((reg==UR_SUPER || reg==UR_LIGACUP) && ur_copas_ativas()) return 0;'),
    ):
        p=saida/arquivo;s=p.read_text('utf8')
        check(s.count(a)==1,'Ponto de composição divergente '+a)
        p.write_text(s.replace(a,b),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=saida,check=True)


def receita(raw):
    ls=raw.decode().splitlines()
    i,=[i for i,l in enumerate(ls) if l.startswith('league 227 ')]
    check(' lcup=' not in ls[i],'Vínculo da Copa de la Liga anterior está ocupado')
    ls[i]=ls[i].replace(' name=',f' lcup={RID} lcuptop=227 lcuplow=0 lcupn=16 name=')
    ls.extend((f'lphase {RID} {RID} 2',f'lpname {RID} Copa de la Liga AUF',
               'lphase 545 545 2','lpname 545 Supercopa Uruguaya'))
    nl='\r\n' if b'\r\n' in raw else '\n'
    return (nl.join(ls)+nl).encode()


def montar(mundo,stage):
    db=table_dir(mundo);dest=table_dir(stage);dest.mkdir(parents=True)
    tabs={k:index(db/(k+'.bin'),k) for k in ('Competition','CompetitionRegulation','CompetitionEntry')}
    comps,regs,entries=(tabs[k] for k in ('Competition','CompetitionRegulation','CompetitionEntry'))
    check(CID not in comps and RID not in regs,'CID ou RID da Copa de la Liga ocupado')
    c=bytearray(comps[442]);c[5],c[7]=CID&255,CID>>8;c[8:36]=b'AUF_COPA_DE_LA_LIGA'.ljust(28,b'\0')
    comps[CID]=bytes(c)
    r=bytearray(regs[1091]);r[:8]=struct.pack('<4H',0,RID,0,0);r[8],r[2320]=CID&255,CID>>8
    r[11]=(r[11]&192)|16;r[20:135]=b'Copa de la Liga AUF'.ljust(115,b'\0');regs[RID]=bytes(r)
    abertura=sorted((key,row) for key,row in entries.items() if cid(row,8,11)==SUPER)
    abertura.sort(key=lambda x:x[1][9])
    check(len(abertura)==2,'Lista da Supercopa anterior divergente')
    for (key,buf),tid in zip(abertura,EDICAO['jogos']['supercopa'][0][2:4],strict=True):
        row=bytearray(buf);struct.pack_into('<I',row,0,tid);entries[key]=bytes(row)
    ids=[i for j in EDICAO['jogos']['copa_liga'] if j[0]==1 for i in j[2:4]]
    inicio=max(entries)
    for i,tid in enumerate(ids,1):
        row=bytearray(abertura[0][1]);struct.pack_into('<II',row,0,tid,inicio+i)
        row[8],row[11]=CID&255,CID>>8;row[9]=i;entries[inicio+i]=bytes(row)
    for p in db.glob('*.bin'):
        if rows:=tabs.get(p.stem):
            (dest/p.name).write_bytes(empacotar(p,[rows[k] for k in sorted(rows)]))
        else:
            shutil.copy2(p,dest/p.name)
    (stage/'fl26world.txt').write_bytes(receita((mundo/'fl26world.txt').read_bytes()))
    validate(mundo,stage)


def publicar(candidata,stage,fonte,anterior):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),'Use a candidata portátil de desenvolvimento')
    sider=candidata/'SiderAddons';mundo=sider/'livecpk/_FL26Brasil'
    receitas=(sider/'modules/fl26world.txt',mundo/'fl26world.txt')
    raw=receitas[0].read_bytes();novo=(stage/'fl26world.txt').read_bytes()
    check(receitas[1].read_bytes()==raw and receita(raw)==novo,'Receita de publicação divergente')
    validate(mundo,stage)
    nome='fl26brasil.dll';dlls=(sider/'modules'/nome,candidata/'FL26 Mod Studio/pack/modules'/nome)
    check(all(p.read_bytes()==(anterior/nome).read_bytes() for p in dlls),'Composição anterior divergente')
    rel={'cid':CID,'rid':RID,'cid_super':SUPER,'rid_super':545,'edicao_copa_liga':2026,
         'controles':conferir(fonte/nome,novo),'fontes':EDICAO['fontes']}
    teste=subprocess.run([sys.executable,'-X','utf8','-B',DIR/'test_copas_janeiro.py',fonte],
                         text=True,encoding='utf8',capture_output=True,check=True)
    rel['replay']=teste.stdout.splitlines()
    rel['limites']=['A Copa de la Liga usa o quadro oficial de 2026. A continuidade da competição aguarda confirmação.',
                    'Em um save novo de 2027, o par provisório é Peñarol–Wanderers, sujeito ao título de 2026.',
                    'O acionamento direto dos pênaltis e o uso de sede neutra ainda requerem prova no jogo.']
    dados=dict.fromkeys(receitas,novo);dados.update(dict.fromkeys(dlls,(fonte/nome).read_bytes()))
    for n in ('Competition','CompetitionEntry','CompetitionRegulation'):
        n+='.bin';dados[table_dir(mundo)/n]=(table_dir(stage)/n).read_bytes()
    rel['sha256']={str(p.relative_to(candidata)):sha256(v).hexdigest() for p,v in dados.items()}
    p=candidata/'Conferencia/ordem2/copas-janeiro-auf.json'
    dados[p]=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('anterior',type=Path);p.add_argument('saida',type=Path)
    p.add_argument('--banco',action='store_true');p.add_argument('--publicar',nargs=2,type=Path)
    a=p.parse_args()
    if a.publicar:
        print(publicar(a.anterior.resolve(strict=True),a.saida.resolve(strict=True),*a.publicar))
    else:
        montar(a.anterior,a.saida) if a.banco else compor(a.anterior,a.saida)
