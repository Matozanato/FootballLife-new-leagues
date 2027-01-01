"""Concilia os 64 mandos da tabela oficial da Série A1 de 2027."""
import argparse
from collections import Counter
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from expandir import PROJECT, check, cid, index, table_dir, u32

DIR=Path(__file__).resolve().parent
ZIG=PROJECT/'.work/zig-0.15.2/ziglang/zig.exe'
FPF='https://futebolpaulista.com.br/Repositorio/Noticia/33618/33618_0.pdf'
IDS={
    'J':76445,'SB':5911,'CA':76450,'PAL':137,'COR':1247,'NOV':5768,'PRI':76452,'BOT':5139,
    'FER':71669,'POR':73431,'RBB':2459,'NOR':73423,'SAN':1254,'GUA':73407,'SP':1255,'MIR':5767,
}
RODADAS=(
    'J-SB CA-PAL COR-NOV PRI-BOT FER-POR RBB-NOR SAN-GUA SP-MIR',
    'BOT-J NOR-COR GUA-RBB MIR-FER NOV-CA PAL-SAN POR-SP SB-PRI',
    'BOT-GUA CA-SB PRI-PAL FER-NOR NOV-RBB POR-MIR SAN-J SP-COR',
    'J-FER COR-CA NOR-PRI GUA-PAL MIR-BOT RBB-POR SAN-SP SB-NOV',
    'BOT-NOV CA-RBB COR-SAN GUA-NOR MIR-PRI PAL-FER POR-J SB-SP',
    'J-MIR NOR-SB PRI-CA FER-GUA NOV-POR PAL-COR RBB-SAN SP-BOT',
    'J-NOV CA-NOR COR-PRI GUA-MIR RBB-FER SAN-POR SB-BOT SP-PAL',
    'BOT-COR NOR-J PRI-GUA FER-SB MIR-SAN NOV-SP PAL-RBB POR-CA',
)
DATAS=(9,12,16,19,23,30,36,44)


def grade():
    jogos=[]
    for rodada,duplas in enumerate(RODADAS,1):
        mandos=[tuple(IDS[k] for k in par.split('-')) for par in duplas.split()]
        check(set(IDS.values())=={t for jogo in mandos for t in jogo},'Rodada da FPF tem clube ausente')
        jogos.extend((rodada,*jogo) for jogo in mandos)
    assert len(jogos)==len({tuple(sorted(j[1:])) for j in jogos})==64
    assert Counter(a for _,a,_ in jogos)==dict.fromkeys(IDS.values(),4)
    return [1015,272,8,64,*(v for j in jogos for v in j)]


def conferir(candidata):
    m=candidata/'SiderAddons/livecpk/_FL26Brasil'
    entrada=index(table_dir(m)/'CompetitionEntry.bin','CompetitionEntry')
    campo={u32(r,0) for r in entrada.values() if cid(r,8,11)==925}
    assert campo==set(IDS.values())
    linhas=(m/'fl26world.txt').read_text('utf8').splitlines()
    linha,=[l for l in linhas if l.startswith('xline fl26_swiss_brgrid 1015 ')]
    anterior=list(map(int,linha.split()[2:]))
    oficial=grade()
    jogos_atual=set(zip(anterior[4::3],anterior[5::3],anterior[6::3],strict=True))
    jogos_oficiais=set(zip(oficial[4::3],oficial[5::3],oficial[6::3],strict=True))
    return anterior,{'cid':925,'rid':1015,'ano':2027,'fonte':FPF,'clubes':16,'mandos':64,
        'mandos_anteriores_na_mesma_rodada':len(jogos_atual&jogos_oficiais),
        'datas':DATAS,'datas_recepcao':'Dias-base da FPF. A tabela detalhada pode desmembrar mandos.',
        'final':'A ida e volta preexistente segue como hipótese até a definição da FPF e CBF.'}


def header():
    return '''static const uint32_t pa1_2027_grade[]={'''+','.join(map(str,grade()))+'''};
static const uint16_t pa1_2027_datas[]={'''+','.join(map(str,DATAS))+'''};

static uint16_t pa1_dia(uint16_t rid,int ano,unsigned rodada,uint16_t base)
{
  return rid==1015 && ano==2027 && rodada<8?pa1_2027_datas[rodada]:base;
}

static void pa1_grade(uint16_t rid,int ano)
{
  if (rid!=1015) return;
  static brgrid_t antes,publicada;
  static int ativa;
  for (int i=0;i<brgrid_count;i++) {
    brgrid_t* v=brgrid+i;
    if (v->reg!=rid || v->clubs!=16) continue;
    const int ja_publicada=ativa && !memcmp(v,&publicada,sizeof *v);
    if (ano==2027 && !ja_publicada) {
      antes=*v;
      ativa=fl26_swiss_brgrid(pa1_2027_grade,sizeof pa1_2027_grade/sizeof *pa1_2027_grade)==64;
      if (ativa) publicada=*v;
    } else if (ano!=2027) {
      if (ja_publicada) *v=antes;
      ativa=0;
    }
    return;
  }
}
'''


def aplicar(origem,fonte):
    shutil.copytree(origem,fonte,ignore=shutil.ignore_patterns('*.dll','*.exe','*.pdb','*.lib'))
    (fonte/'paulista_a1_2027.h').write_text(header(),'utf8')
    p=fonte/'fl26swiss.c'
    s=p.read_text('utf8')
    def trocar(a,b):
        nonlocal s
        check(s.count(a)==1,'Ponto do calendário paulista alterado')
        s=s.replace(a,b)
    trocar('#include "liga_profesional_grade.h"','#include "liga_profesional_grade.h"\n#include "paulista_a1_2027.h"')
    trocar('    int grid = brgrid_write(ctx, id);',
           '    if (id==1015) pa1_grade(id,orc_cal_year());\n    int grid = brgrid_write(ctx, id);')
    trocar('    int handled = brgrid_write(ctx, (uint16_t)reg);',
           '    if ((uint16_t)reg==1015) pa1_grade((uint16_t)reg,orc_cal_year());\n    int handled = brgrid_write(ctx, (uint16_t)reg);')
    trocar('  lpf_grade((uint16_t)reg);\n  const br_league_calendar_t* cal',
           '  lpf_grade((uint16_t)reg);\n  if ((uint16_t)reg==1015) pa1_grade((uint16_t)reg,orc_cal_year());\n  const br_league_calendar_t* cal')
    trocar('ur1_dia(cal->reg,orc_cal_year(),round,cal->day[round])',
           'ur1_dia(cal->reg,orc_cal_year(),round,pa1_dia(cal->reg,orc_cal_year(),round,cal->day[round]))')
    p.write_text(s,'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


def testar(candidata,fonte):
    anterior,dados=conferir(candidata)
    with TemporaryDirectory(dir=fonte.parent) as tmp:
        tmp=Path(tmp)
        exe=tmp/'a1.exe'
        src=tmp/'fonte'
        shutil.copytree(fonte,src,ignore=shutil.ignore_patterns('*.dll','*.lib','*.exe'))
        p=src/'fl26swiss.c'
        raw=p.read_text('utf8')
        ancora='static int orc_cal_year(void) {'
        assert raw.count(ancora)==1
        registro='static unsigned char* get_rec(uint16_t id)\n{'
        assert raw.count(registro)==1
        raw=raw.replace(ancora,ancora+' return ano;')
        p.write_text(raw.replace(registro,registro+' return NULL;'),'utf8')
        subprocess.run([ZIG,'cc','-O2','-UNDEBUG','-fno-sanitize=undefined','-I',src,
                        DIR/'test_paulista_a1_2027.c','-o',exe,'-lkernel32'],check=True)
        entrada=' '.join(map(str,anterior+grade()+list(DATAS)))
        subprocess.run([exe],input=entrada,encoding='utf8',check=True)
    return dados


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidata',type=Path)
    parser.add_argument('fonte',type=Path)
    parser.add_argument('--origem',type=Path)
    a=parser.parse_args()
    if a.origem:aplicar(a.origem.resolve(strict=True),a.fonte.resolve())
    print(json.dumps(testar(a.candidata.resolve(strict=True),a.fonte.resolve(strict=True)),ensure_ascii=False))
