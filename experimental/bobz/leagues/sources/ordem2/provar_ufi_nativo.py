"""Compõe a prova UFI em uma saída de bancada sem publicar na candidata."""
import argparse
from ctypes import POINTER, WinDLL, c_int, c_uint32
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

P = Path(__file__).resolve().parent
PROJECT = P.parents[1]
BANCADA=PROJECT/'.work/ordem2-raiz/matriz-edicoes-2027'
sys.path.insert(0,str(PROJECT/'expansao/ordem2'))
from abertura import table_dir
from selecoes_regionais_integrar import ZIG, dia, trocar
from interligas import EDICAO
from test_interligas_encadeamento import cenarios


def compor(origem, fonte):
    shutil.copytree(origem,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe','*.pdb'))
    shutil.copy2(P/'selecoes_regionais_ufi.h',fonte)
    shutil.copy2(fonte/'selecoes_regionais_ofi_motor.h',fonte/'selecoes_regionais_motor_combinado.h')
    mutacoes = {
        'brasil_engine.h':(
            ('#include "selecoes_regionais_ofi.h"','#include "selecoes_regionais_ofi.h"\n#include "selecoes_regionais_ufi.h"'),
            ('  sr_tick();','  sr_tick();\n  if (sru_complementares[0]) {\n    void* sru_bloco=orc_blk();\n'
                         '    if (sru_bloco) sru_tick(sru_bloco,orc_cal_year(),today());\n  }'),
        ),
        'selecoes_regionais_runtime.h':(
            ('return r>=SR_ESTADO && r<SR_ESTADO+SR_TIMES;',
             'return r>=SR_ESTADO && r<=SR_ESTADO+SR_TIMES+1;'),
        ),
        'fl26swiss.c':(
            ('  if (sro_proprio((uint16_t)reg) && reg!=sro_registrando) return 0;',
             '  if (sru_proprio((uint16_t)reg,orc_cal_year())) return 0;\n'
             '  if (sro_proprio((uint16_t)reg) && reg!=sro_registrando) return 0;'),
        ),
        'copa_peru_lambayeque_motor.h':(
            ('#include "selecoes_regionais_ofi_motor.h"','#include "selecoes_regionais_motor_combinado.h"'),
            ('  int configurado=sro_ativo;', '  int configurado=sro_ativo || sru_complementares[0];'),
            ('static uint8_t pe_lamb_penaltis(uint16_t id)\n{',
             'static uint8_t pe_lamb_penaltis(uint16_t id)\n{\n'
             '  if (pe_lamb_motor_ativo && sru_final_em_jogo(id)) return 1;'),
            ('static uint8_t pe_lamb_prorrogacao(uint16_t id)\n{',
             'static uint8_t pe_lamb_prorrogacao(uint16_t id)\n{\n'
             '  if (pe_lamb_motor_ativo && sru_final_em_jogo(id)) return 0;'),
            ('static uint8_t pe_lamb_ia_decidida(void* processo, unsigned char* volta)\n{',
             'static uint8_t pe_lamb_ia_decidida(void* processo, unsigned char* volta)\n{\n'
             '  if (pe_lamb_motor_ativo && volta && sru_final_em_jogo(*(const uint16_t*)volta) &&\n'
             '      ko_match(*(const uint16_t*)volta)==volta) return volta[0x1c]!=volta[0x1f];'),
        ),
        'selecoes_regionais_motor_combinado.h':(
            ('  if (!sro_em_edicao(ano) || !m || *(const uint16_t*)(m+8)!=ano) return NULL;',
             '  if (!m || *(const uint16_t*)(m+8)!=ano) return NULL;'),
            ('  if ((uint16_t)reg!=SRO_RID || ((reg>>28)&3)!=1 || (m[7]&0x40)) return NULL;\n'
             '  unsigned kind=(reg>>16)&0xfff;',
             '  if (((reg>>28)&3)!=1 || (m[7]&0x40)) return NULL;\n'
             '  unsigned kind=(reg>>16)&0xfff;\n'
             '  if ((uint16_t)reg!=SRO_RID) return sru_fase_projetada((uint16_t)reg,kind,ano);\n'
             '  if (!sro_em_edicao(ano)) return NULL;'),
            ('  unsigned char* round=ko_round(SRO_RID,fase->kind);',
             '  uint16_t rid=*(const uint16_t*)(m+4);\n'
             '  unsigned cid=rid==SRO_RID?SRO_CID:SRU_CID;\n'
             '  unsigned char* round=ko_round(rid,fase->kind);'),
            ('!sr_mesma_federacao(casa>>14,SRO_CID) || !sr_mesma_federacao(fora>>14,SRO_CID)',
             '!sr_mesma_federacao(casa>>14,cid) || !sr_mesma_federacao(fora>>14,cid)'),
            ('*(const uint16_t*)(ida+4)!=SRO_RID', '*(const uint16_t*)(ida+4)!=rid'),
            ('!pe_lamb_motor_ativo || !sro_ativo', '!pe_lamb_motor_ativo || (!sro_ativo && !sru_complementares[0])'),
        ),
    }
    for nome, operacoes in mutacoes.items():
        p=fonte/nome
        txt=p.read_text('utf8')
        for a,b in operacoes:
            txt=trocar(txt,a,b)
        p.write_text(txt,'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o',
                    'fl26brasil.dll','fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


def testar_dll(fonte, ids):
    dll=WinDLL(str((fonte/'fl26brasil.dll').resolve()))
    fn=dll.fl26_swiss_sr_ufi
    fn.argtypes=POINTER(c_uint32),c_int
    fn.restype=c_int
    a,b=ids
    for v,espera in (([2026,0,a,b],0),([2026,1,a,a],0),([2026,1,80200,a],0),([2026,1,a,b],4)):
        assert fn((c_uint32*len(v))(*v),len(v))==espera


def testar_nativo(fonte, times, modos=((),)):
    fonte=fonte.resolve()
    arquivos={
        'ufi_agenda_prova.h':('brasil_engine.h',(
            ('static int br_round_legs(', 'static int br_round_complete('),
            ('static int br_make_kind_dates(', 'static int br_make_kind('),
            ('static void br_new_edition(', '/* the reg\'s list:'),
            ('/* rows[]: the clubs to rank;', 'static int br_better('),
        )),
        'ufi_agendador_prova.h':('copa_chile_nacional_runtime.h',(
            ('static void chcup_agendar(', 'static uint32_t chcup_campeao('),
        )),
        'ufi_resultado_prova.h':('selecoes_regionais_ofi.h',(
            ('static int sro_pontos(', 'static int sro_mata('),
        )),
        'ufi_motor_prova.h':('selecoes_regionais_motor_combinado.h',(
            ('static const sro_fase* sro_fase_da_volta(', 'static int sro_fim_humano('),
        )),
    }
    with TemporaryDirectory(dir=BANCADA) as pasta:
        b=Path(pasta)
        for destino,(arq,segmentos) in arquivos.items():
            raw=(fonte/arq).read_text('utf8')
            (b/destino).write_text(''.join(raw[raw.index(a):raw.index(c,raw.index(a))] for a,c in segmentos),'utf8')
        exe=b/'ufi.exe'
        teste=shutil.copy2(P/'test_ufi_nativo.c',b)
        subprocess.run([ZIG,'cc','-O2','-UNDEBUG','-I',b,'-I',fonte,teste,'-o',exe],cwd=b,check=True)
        for dados in cenarios():
            v=[x for _,a,c,d1,d2,*_ in EDICAO['series'] for x in (times[a],times[c],dia(d1),dia(d2))]
            v.extend(times[n] for n in (*dados['vagas'],*dados['apuração']['campo_dezoito']))
            for (_,a,c,_,_,x,y),((j,k),penal) in zip(EDICAO['series'],dados['voltas'],strict=True):
                v.extend((x,y,j,k,5 if penal==c else 4 if penal==a else 0,5 if penal==a else 4 if penal==c else 0))
            for fase, datas in (('fase_dezoito',(339,346)),('grupos',(353,356,360)),
                                ('semifinais',(2,9)),('final',(16,))):
                bloco=dados['resultados'][fase]
                linhas=list(zip(bloco['jogos'],bloco['placares'],strict=True))
                if fase=='grupos':
                    for turno,data in enumerate(datas):
                        for grupo in range(3):
                            (a,c),gols=linhas[3*grupo+turno]
                            v.extend((times[a],times[c],data,*gols,0,0))
                elif fase=='final':
                    ((a,c),(x,y,*penal)),=linhas
                    p,q=((5,4) if penal[0]==a else (4,5)) if penal else (0,0)
                    v.extend((times[a],times[c],datas[0],x,y,p,q))
                else:
                    for (a,c),(ida,volta,penal) in linhas:
                        p,q=((5,4) if penal==c else (4,5)) if penal else (0,0)
                        v.extend((times[a],times[c],datas[0],*ida,0,0,times[c],times[a],datas[1],*volta,p,q))
            v.append(times[dados['apuração']['campea']])
            for modo in modos:
                subprocess.run([exe,*modo],cwd=b,input=' '.join(map(str,v)),encoding='utf8',check=True)


def testar_leitor(candidata,fonte,palco,times,cenario):
    sys.path.insert(0,str(PROJECT/'expansao/piramides'))
    from test_campos_seriados import testar_carga
    addons=candidata/'SiderAddons'
    mod=addons/'modules'
    db=table_dir(addons/'livecpk/_FL26Brasil')
    palco.mkdir()
    saida=palco/'common/etc/pesdb'
    saida.mkdir(parents=True)
    for nome in ('CompetitionEntry.bin','CompetitionRegulation.bin'):
        shutil.copy2(db/nome,saida/nome)
    dados=cenarios()[cenario]
    a,b=[times[n] for n in dados['vagas']]
    raw=(mod/'fl26world.txt').read_bytes()
    sep=b'\r\n' if b'\r\n' in raw else b'\n'
    assert b'xline fl26_swiss_sr_ufi ' not in raw
    (palco/'fl26world.txt').write_bytes(raw.rstrip(b'\r\n')+sep+f'xline fl26_swiss_sr_ufi 2026 1 {a} {b}'.encode()+sep)
    lua=(mod/'brasil_config.lua').read_bytes()
    sep=b'\r\n' if b'\r\n' in lua else b'\n'
    ancora=b'local swiss_exports = {'+sep
    leitor=palco/'brasil_config.lua'
    registro=b'    fl26_swiss_sr_ufi = true,'+sep
    leitor.write_bytes(lua if registro in lua else trocar(lua,ancora,ancora+registro))
    dados={'edicao':'2026/27','oficial':False,'datas_projetadas':{
              'dezoito':['2026-12-06','2026-12-13'],'triangulares':['2026-12-20','2026-12-23','2026-12-27'],
              'semifinais':['2027-01-03','2027-01-10'],'final':'2027-01-17'},'cenario':dados}
    (palco/'ufi-cenario.json').write_text(json.dumps(dados,ensure_ascii=False,indent=2)+'\n','utf8')
    print(f'UFI: {testar_carga(mod,palco,leitor,fonte/"fl26brasil.dll")} blocos aceitos junto da ativação projetada.')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for nome in ('origem','fonte','mapa'):
        p.add_argument(nome,type=Path)
    p.add_argument('--candidata',type=Path)
    p.add_argument('--palco',type=Path)
    p.add_argument('--cenario',type=int,choices=(0,1),default=0)
    p.add_argument('--abertura',action='store_true')
    a=p.parse_args()
    if not a.fonte.exists():
        compor(a.origem,a.fonte)
    mapa=json.loads(a.mapa.read_bytes())
    times=mapa['competitions']['ufi']['teams']
    complementares=[times[s[2]] for s in EDICAO['series'][:2]]
    testar_dll(a.fonte,complementares)
    testar_nativo(a.fonte,times,(('referencia',),('ambos',)) if a.abertura else ((),))
    if a.palco:
        assert a.candidata
        testar_leitor(a.candidata,a.fonte,a.palco,times,a.cenario)
    print('DLL UFI: registro exclusivo de cenário aceito e entradas inválidas recusadas.')
