"""Liga as finais de 2027 ao CID 227 e preserva o formato de 2026."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys

from abertura import PROJECT, check, index, table_dir, validate
from caliente_integrar import ZIG
from caliente_publicar import conferir, gravar
from pacena import empacotar

DIR=Path(__file__).resolve().parent
RIDS=(1248,2272)
CALENDARIO=(292,299,306,313,320,327)
FONTES={
    'decisao_conselho':'https://www.primicias.ec/deportes/ligapro/nuevo-formato-campeonato-nacional-playoffs-copa-liga-133745/',
    'presidente_ligapro':'https://blog.ecuagol.com/public/index.php/noticias/ligapro/miguel-angel-loor-lo-confirmo-habra-copa-de-la-liga-playoffs-y-un-nuevo-camino-al-titulo-en-2027/226041/',
    'chaves':'https://www.eluniverso.com/deportes/campeonato-ecuatoriano/estas-son-las-principales-diferencias-entre-el-formato-actual-de-liga-pro-y-el-nuevo-sistema-que-se-implementara-en-2027-nota/',
    'regulamento_anterior':'https://ligapro.ec/wp-content/uploads/2024/07/Reglamento-Competiciones-v2025.pdf',
}


def compor(anterior,saida):
    shutil.copytree(anterior,saida,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    shutil.copy2(DIR/'equador_2027_runtime.h',saida)
    for nome,a,b in (
        ('equador.h','        case 7168: case 9216: case 11264: return 224;',
         '        case 1248: case 7168: case 9216: case 11264: return 224;'),
        ('equador.h','/* Points, goal difference',
         'static int ec_pool_ativo(uint16_t reg,int ano)\n{\n'
         '    return reg==1248?ano>=2027:ec_ativo(ec_fonte(reg),ano);\n}\n\n'
         '/* Points, goal difference'),
        ('brasil_grid.h','value==1251 ||','value==1251 || value==1248 ||'),
        ('brasil_regional.h','    int ec = config->active == BRREG_TABLE && ec_ativo(config->league, year);',
         '    int ec = config->active == BRREG_TABLE && (ec_ativo(config->league, year) || (config->league==224 && year>=2027));'),
        ('brasil_regional.h','!ec_ativo(pool->source,year) || !ec_ordem',
         '!ec_pool_ativo(pool->reg,year) || !ec_ordem'),
        ('brasil_regional.h','if (ec_fonte(pool->reg) && !ec_ativo(pool->source,year)) continue;',
         'if (ec_fonte(pool->reg) && !ec_pool_ativo(pool->reg,year)) continue;'),
        ('brasil_regional.h','/* -1: another format; 0: an incomplete edition; positive: complete, with real team handles. */',
         'static int ec27_ativo(int ano);\nstatic int ec27_ordem(int ano,uint32_t* out,uint8_t* played,int cap);\n'
         '/* -1: another format; 0: an incomplete edition; positive: complete, with real team handles. */'),
        ('brasil_regional.h','    if (!ec_ativo(reg,year)) return -1;',
         '    if (reg==224 && ec27_ativo(year)) return ec27_ordem(year,out,played,capacity);\n'
         '    if (!ec_ativo(reg,year)) return -1;'),
        ('brasil_regional.h','#include "copas_argentinas_runtime.h"',
         '#include "copas_argentinas_runtime.h"\n#include "equador_2027_runtime.h"'),
        ('brasil_regional.h','  arg_copas_tick(year,day);','  arg_copas_tick(year,day);\n  ec27_tick(year,day);'),
        ('fl26swiss.c','static int arg_copas_ativas(void);',
         'static int ec27_ativo(int ano);\nstatic uint32_t ec27_campeao(int ano);\nstatic int arg_copas_ativas(void);'),
        ('fl26swiss.c','  if (reg==59 && ca_ativa()) return ca_campeao(orc_cal_year());',
         '  if (reg==59 && ca_ativa()) return ca_campeao(orc_cal_year());\n'
         '  if (reg==224 && ec27_ativo(orc_cal_year())) return ec27_campeao(orc_cal_year());'),
        ('fl26swiss.c','rounds[j].day = ur1_dia(id,orc_cal_year(),rounds[j].round,c->day[rounds[j].round]);',
         'rounds[j].day = ec27_dia(id,orc_cal_year(),rounds[j].round,ur1_dia(id,orc_cal_year(),rounds[j].round,c->day[rounds[j].round]));'),
        ('fl26swiss.c','{ur1_dia(cal->reg,orc_cal_year(),round,cal->day[round]), round,',
         '{ec27_dia(cal->reg,orc_cal_year(),round,ur1_dia(cal->reg,orc_cal_year(),round,cal->day[round])), round,'),
        ('fl26swiss.c','  if (ca_propria((uint16_t)reg)) return 0;',
         '  if (ca_propria((uint16_t)reg) || (reg==EC27_CHAVE && ec27_ativo(orc_cal_year()))) return 0;'),
        ('brasil_engine.h','{64125,64125,64125}}','{64125,64125,64125},{2272,2272,2272,2272}}'),
        ('brasil_engine.h','{52,53,54}}','{52,53,54},{51,52,53,54}}'),
        ('brasil_engine.h','  if (cp>=BR_LOCAL_CP+20',
         '  if (cp==BR_LOCAL_CP+24 && ec27_ativo(orc_cal_year())) return EC27_CHAVE;\n  if (cp>=BR_LOCAL_CP+20'),
        ('brasil_engine.h','  if (reg==ARG_SUPER && arg_copas_ativas())',
         '  if (reg==EC27_CHAVE && ec27_ativo(orc_cal_year())) return BR_LOCAL_CP+24;\n'
         '  if (reg==ARG_SUPER && arg_copas_ativas())'),
        ('brasil_engine.h','if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+23)','if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+24)'),
        ('brasil_engine.h','paginas[]={6,2,2,1,5,5,7,4,1,7,3,3,1,4,3,7,5,7,4,4,1,2,1,3};',
         'paginas[]={6,2,2,1,5,5,7,4,1,7,3,3,1,4,3,7,5,7,4,4,1,2,1,3,4};'),
    ):
        p=saida/nome;s=p.read_text('utf8')
        check(s.count(a)==1,'Ponto de composição divergente '+a)
        p.write_text(s.replace(a,b),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=saida,check=True)


def receita(raw):
    ls=raw.decode().splitlines()
    i,=[i for i,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_dates ')]
    ls[i]+=' 1248 6 '+' '.join(map(str,CALENDARIO))
    a,b,c,d=73478,73481,73486,73489
    rodadas=[[(a,d),(b,c)],[(c,a),(d,b)],[(a,b),(c,d)]]
    rodadas.extend([[(v,h) for h,v in r] for r in rodadas[:3]])
    grade=[1248,4|0x300,6,12]
    grade.extend(x for r,j in enumerate(rodadas,1) for a,b in j for x in (r,a,b))
    ls.extend(('xline fl26_swiss_brgrid '+' '.join(map(str,grade)),
               'xline fl26_swiss_brstate_pool 224 1248 292 6 2027 13 14 15 16',
               'lphase 224 1248 5','lphase 224 2272 2','lpname 1248 Cuadrangular por la permanencia',
               'lpname 2272 Playoffs por el título'))
    nl='\r\n' if b'\r\n' in raw else '\n'
    return (nl.join(ls)+nl).encode()


def montar(mundo,palco):
    db=table_dir(mundo);dest=table_dir(palco);dest.mkdir(parents=True)
    p=db/'CompetitionRegulation.bin';regs=index(p,'CompetitionRegulation')
    check(not regs.keys()&set(RIDS),'Faixa da LigaPro ocupada')
    for rid,ref,n,nome in ((1248,224,4,'Cuadrangular por la permanencia'),(2272,1054,16,'Playoffs por el título')):
        row=bytearray(regs[ref]);row[:8]=struct.pack('<4H',0,rid,0,0)
        row[8],row[2320]=227,0;row[11]=(row[11]&192)|n
        row[20:135]=nome.encode().ljust(115,b'\0');regs[rid]=bytes(row)
    for f in db.glob('*.bin'):
        if f==p:(dest/f.name).write_bytes(empacotar(f,[regs[i] for i in sorted(regs)]))
        else:shutil.copy2(f,dest/f.name)
    (palco/'fl26world.txt').write_bytes(receita((mundo/'fl26world.txt').read_bytes()))
    validate(mundo,palco)


def publicar(candidata,palco,fonte,anterior):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),
          'Use a candidata portátil de desenvolvimento')
    s=candidata/'SiderAddons';m=s/'livecpk/_FL26Brasil';cfg=(s/'modules/fl26world.txt',m/'fl26world.txt')
    raw=cfg[0].read_bytes();novo=(palco/'fl26world.txt').read_bytes()
    check(cfg[1].read_bytes()==raw and receita(raw)==novo,'Receita de publicação divergente')
    validate(m,palco)
    n='fl26brasil.dll';dll=(s/'modules'/n,candidata/'FL26 Mod Studio/pack/modules'/n)
    check(all(p.read_bytes()==(anterior/n).read_bytes() for p in dll),'Composição anterior divergente')
    t='CompetitionRegulation.bin';dados=dict.fromkeys(cfg,novo)
    dados.update(dict.fromkeys(dll,(fonte/n).read_bytes()));dados[table_dir(m)/t]=(table_dir(palco)/t).read_bytes()
    teste=subprocess.run([sys.executable,'-X','utf8','-B',DIR/'test_equador_2027.py',fonte],
                         text=True,encoding='utf8',capture_output=True,check=True)
    rel={'cid':227,'rids':[224,*RIDS],'fontes':FONTES,'controles':conferir(fonte/n,novo),
         'replay':teste.stdout.splitlines(),'limites':[
             'Datas e cruzamentos de 2027 são provisórios até a publicação do boletim completo.',
             'O quadrangular de permanência acumula a fase regular. Dois clubes caem à Série B.',
             'O apurador das oitavas e das quartas não usa o vencedor de uma eventual disputa por pênaltis quando o placar empata.',
             'A apresentação da vantagem esportiva, os pênaltis e o fluxo de acesso no jogo exigem homologação.',
         ],'sha256':{str(p.relative_to(candidata)):sha256(v).hexdigest() for p,v in dados.items()}}
    p=candidata/'Conferencia/ordem2/equador-2027.json'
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
