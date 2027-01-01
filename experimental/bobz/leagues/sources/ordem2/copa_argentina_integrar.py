"""Publica a chave de 64 clubes da Copa Argentina no CID 49."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys

from abertura import PROJECT, check, cid, index, table_dir, u32, validate
from caliente_integrar import ZIG, dia
from caliente_publicar import conferir, gravar
from copa_argentina import COPA, DIR, chaves, inscritos
from federal_a_fases import abertura
from pacena import empacotar
from primera_nacional import replay
from test_campos_seriados import testar as ler_blocos

CID=49
RIDS=(59,1083,2107)
CORTES=((49,2026,1083,1,32,64),(49,2026,2107,33,32,64))


def abertura_2027():
    elite=[2717,1236,2719,1927,5657,2536,139,4995,2722,5366,5659,1238,1239,4997,1922,
           1240,2726,2727,1929,1241,5454,1237,138,1242,1243,2730,5046,1926,2538,1244]
    b=[73379,73363,73374,73369,73364]
    c=[78315,78300,78312,78324]
    a,bf,*_=abertura()['classificacoes']
    grupos=elite,replay(0)['copa_2027'],b,c,a[:5]+bf[:5]
    inscritos(*grupos,[71967,73334],2027)
    return [i for g in grupos for i in g]


def cabecalho():
    def vetor(v):return '{'+','.join(map(str,v))+'}'
    campo,ordens=chaves()
    return (f'static const uint32_t ca_participantes[64]={vetor(campo)};\n'
            f'static const uint32_t ca_projetado[64]={vetor(abertura_2027())};\n'
            f'static const uint8_t ca_proximos[62]={vetor(x for v in ordens for x in v)};\n'
            'static const uint16_t ca_datas[63][2]='
            +vetor(vetor((dia(j[0]),0)) for f in COPA['fases'] for j in f)+';\n')


def compor(anterior,saida):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    shutil.copy2(DIR/'copa_argentina_runtime.h',saida)
    (saida/'copa_argentina_2026.h').write_text(cabecalho(),'utf8')
    for nome,a,b in (
        ('brasil_regional.h','#include "primera_nacional_runtime.h"','#include "primera_nacional_runtime.h"\n#include "copa_argentina_runtime.h"'),
        ('brasil_regional.h','  na_tick(year,day);','  na_tick(year,day);\n  ca_tick(year,day);'),
        ('federal_a_runtime.h','  fa_row *a=grupos[0],*b=grupos[1];',
         '  fa_row *a=grupos[0],*b=grupos[1];\n'
         '  uint32_t copa[10];\n'
         '  for (unsigned i=0;i<5;i++) {copa[i]=a[i].placar.club>>14;copa[i+5]=b[i].placar.club>>14;}\n'
         '  chsc_reter(FA_REV,copa,10);'),
        ('fl26swiss.c','static int aucup_ativa(void);',
         'static int ca_ativa(void);\nstatic uint32_t ca_campeao(int ano);\nstatic int aucup_ativa(void);'),
        ('fl26swiss.c','  if (reg==544 && aucup_ativa()) return aucup_campeao(orc_cal_year());',
         '  if (reg==544 && aucup_ativa()) return aucup_campeao(orc_cal_year());\n'
         '  if (reg==59 && ca_ativa()) return ca_campeao(orc_cal_year());'),
        ('fl26swiss.c','  if (!ccup_world(c)) { logf(',
         '  if (c->reg==59 && ca_ativa()) return 0;\n  if (!ccup_world(c)) { logf('),
        ('fl26swiss.c','  if (aucup_propria((uint16_t)reg) && reg!=aucup_registrando) return 0;',
         '  if (aucup_propria((uint16_t)reg) && reg!=aucup_registrando) return 0;\n'
         '  if (ca_propria((uint16_t)reg)) return 0;'),
        ('brasil_engine.h','{3405,3405,3405,3405,3405}}','{3405,3405,3405,3405,3405},{1083,2107,59,59,59,59,59}}'),
        ('brasil_engine.h','{50,51,52,53,54}}','{50,51,52,53,54},{50,50,50,51,52,53,54}}'),
        ('brasil_engine.h','  if (cp==BR_LOCAL_CP+16 && na_ativa()) return NA_KO;',
         '  if (cp==BR_LOCAL_CP+16 && na_ativa()) return NA_KO;\n'
         '  if (cp==BR_LOCAL_CP+17 && ca_ativa()) return CA_CUP;'),
        ('brasil_engine.h','  if (reg==NA_KO && na_ativa()) return BR_LOCAL_CP+16;',
         '  if (reg==NA_KO && na_ativa()) return BR_LOCAL_CP+16;\n'
         '  if (reg==CA_CUP && ca_ativa()) return BR_LOCAL_CP+17;'),
        ('brasil_engine.h','if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+16)','if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+17)'),
        ('brasil_engine.h','paginas[]={6,2,2,1,5,5,7,4,1,7,3,3,1,4,3,7,5};','paginas[]={6,2,2,1,5,5,7,4,1,7,3,3,1,4,3,7,5,7};'),
    ):
        p=saida/nome;s=p.read_text('utf8')
        check(s.count(a)==1,'Ponto de composição divergente '+a)
        p.write_text(s.replace(a,b),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=saida,check=True)


def receita(raw):
    ls=raw.decode().splitlines()
    ls.extend('fieldblock '+' '.join(map(str,v)) for v in CORTES)
    ls.extend(('lphase 59 59 2','lpname 59 Fase final'))
    nl='\r\n' if b'\r\n' in raw else '\n'
    return (nl.join(ls)+nl).encode()


def montar(mundo,palco):
    db=table_dir(mundo);dest=table_dir(palco);dest.mkdir(parents=True)
    r=index(db/'CompetitionRegulation.bin','CompetitionRegulation')
    e=index(db/'CompetitionEntry.bin','CompetitionEntry')
    times,_=chaves()
    check(set(times+abertura_2027())<=index(db/'Team.bin','Team').keys() and not r.keys()&set(RIDS[1:]),
          'Campo ou RIDs da Copa Argentina divergentes')
    base=bytearray(r[59])
    check(cid(base,8,2320)==CID and base[9]==3,'Regulamento histórico divergente')
    base[11]=(base[11]&192)|32;r[59]=bytes(base)
    for rid,nome in zip(RIDS[1:],('32avos de final - A','32avos de final - B'),strict=True):
        row=bytearray(base);row[:8]=struct.pack('<4H',0,rid,0,0)
        row[20:135]=nome.encode().ljust(115,b'\0');r[rid]=bytes(row)
    orig=sorted((row for row in e.values() if cid(row,8,11)==CID),key=lambda v:v[9])
    check([p[9] for p in orig]==list(range(1,31)),'Campo original divergente')
    maior=max(e)
    for i,t in enumerate(times,1):
        num=u32(orig[i-1],4) if i<=30 else maior+i-30
        row=bytearray(orig[i-1] if i<=30 else orig[0]);row[9]=i
        struct.pack_into('<II',row,0,t,num);e[num]=bytes(row)
    for p in db.glob('*.bin'):
        if p.name in ('CompetitionRegulation.bin','CompetitionEntry.bin'):
            tab=r if p.name=='CompetitionRegulation.bin' else e
            (dest/p.name).write_bytes(empacotar(p,[tab[i] for i in sorted(tab)]))
        else:
            shutil.copy2(p,dest/p.name)
    (palco/'fl26world.txt').write_bytes(receita((mundo/'fl26world.txt').read_bytes()))
    validate(mundo,palco)


def publicar(candidata,palco,fonte,anterior,join):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),
          'Use a candidata portátil de desenvolvimento')
    s=candidata/'SiderAddons';m=s/'livecpk/_FL26Brasil';cfg=(s/'modules/fl26world.txt',m/'fl26world.txt')
    raw=cfg[0].read_bytes();novo=(palco/'fl26world.txt').read_bytes()
    check(cfg[1].read_bytes()==raw and receita(raw)==novo,'Receita de publicação divergente')
    validate(m,palco)
    n='fl26brasil.dll';dll=(s/'modules'/n,candidata/'FL26 Mod Studio/pack/modules'/n)
    check(all(p.read_bytes()==(anterior/n).read_bytes() for p in dll),'Composição anterior divergente')
    check((s/'modules/fl26join.dll').read_bytes()==(join/'fl26join.dll').read_bytes(),'Join de origem divergente')
    times,_=chaves()
    vetores=ler_blocos(join,palco,[list(x) for x in CORTES],s/'modules/brasil_config.lua')
    check([c for v in vetores for c in v[6:]]==times,'Leitura dos 64 inscritos divergente')
    dados=dict.fromkeys(cfg,novo)
    dados.update(dict.fromkeys(dll,(fonte/n).read_bytes()))
    for tabela in ('CompetitionRegulation.bin','CompetitionEntry.bin'):
        dados[table_dir(m)/tabela]=(table_dir(palco)/tabela).read_bytes()
    rel={'cid':CID,'rids':RIDS,'fontes':COPA['fontes'],'inscritos_2026':times,'projecao_2027':abertura_2027(),
         'blocos':CORTES,'controles':conferir(fonte/n,novo),
         'sha256':{str(p.relative_to(candidata)):sha256(v).hexdigest() for p,v in dados.items()},
         'limites':['Final de 2026 ainda sem placar no recorte. A bancada testa os dois vencedores.',
                    'Em 2027, o texto da C conflita com o total de quatro. Usa-se um remanescente de cada zona depois dos dois acessos.',
                    'A primeira menção à B de 2025 conflita com o período e os clubes excluídos no próprio item. Aplica-se 2026.',
                    'Em uma abertura nova sem tabelas fechadas, o segundo acesso da B e da C e o sorteio de 2027 são projetados. Datas replicam as janelas anteriores até publicação.',
                    'A posição no pote é provisória até o sorteio oficial. Sede neutra, execução no jogo e painel ao vivo aguardam homologação.']}
    teste=subprocess.run([sys.executable,'-X','utf8','-B',DIR/'test_copa_argentina.py',fonte],
                         text=True,encoding='utf8',capture_output=True,check=True)
    rel['replay']=teste.stdout.splitlines()
    p=candidata/'Conferencia/ordem2/copa-argentina.json'
    dados[p]=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('anterior',type=Path);p.add_argument('saida',type=Path)
    p.add_argument('--banco',action='store_true');p.add_argument('--publicar',nargs=3,type=Path)
    a=p.parse_args()
    if a.publicar:
        print(publicar(a.anterior.resolve(strict=True),a.saida.resolve(strict=True),*a.publicar))
    else:
        montar(a.anterior,a.saida) if a.banco else compor(a.anterior,a.saida)
