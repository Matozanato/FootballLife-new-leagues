"""Exercita o leitor de resultados da DLL sobre as 78 súmulas da Copa Paceña."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from pacena import COPA, DIR, PROJECT, ZIG, configurar, ordinal, preparar_dll


def testar(fonte, destino):
    docs = destino/'replay'
    shutil.copytree(fonte,docs,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    leitores={'fl26swiss.c':{
        'static void orc_list(uint16_t reg, const uint32_t* cl, unsigned n)':'(void)0',
        'static void sched_rebuild(const char* why)':'(void)0',
        'static unsigned char* get_rec(uint16_t id)':'bancada_reg(id)',
        'static unsigned char* orc_blk(void)':'bloco_bancada',
        'static unsigned char* ko_round(uint16_t reg, uint32_t kind)':'bancada_rodada(reg,kind)',
        'static unsigned char* ko_match(uint16_t id)':'bancada_partida(id)',
        'static unsigned char* team_array(uint32_t* n)':'(*n=0,(unsigned char*)0)',
        'static int today(void)':'dia_bancada',
        'static int rec_day(unsigned char* blk, uint16_t id)':'id<=78 ? datas[id] : -1'},
        'brasil_engine.h':{'static unsigned char* br_matches(uint32_t* cap)':'bancada_partidas(cap)'},
        'brasil_regional.h':{'static int brreg_schedule(uint16_t reg, uint8_t kind, uint32_t* field, unsigned ties,\n'
                            '                          int year, int today_idx, int first, int second, int latest, const char* label)':
                            'calendario_bancada(reg,kind,field,ties,first,second)'}}
    for nome,itens in leitores.items():
        p=docs/nome
        s=p.read_text('utf8')
        for assinatura,expr in itens.items():
            chave=assinatura+'\n{'
            if s.count(chave)!=1:raise ValueError('Leitor desconhecido: '+assinatura)
            s=s.replace(chave,chave+'\n  return '+expr+';')
        p.write_text(s,'utf8')
    exe=destino/'replay.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',docs,DIR/'test_pacena.c','-o',exe,'-lkernel32'],check=True)
    g,_,_,k=configurar()
    dados=[g,k,*([r,ordinal(d),a,b,h,v] for r,d,a,b,h,v in COPA['jogos'])]
    subprocess.run([exe],input='\n'.join(' '.join(map(str,l)) for l in dados),text=True,check=True)
    cadeia=PROJECT/'.work/modstudio-upstream/tools/native'
    inscricao=destino/'inscricao.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',cadeia,DIR/'test_inscricao_pacena.c','-o',inscricao,'-lkernel32'],check=True)
    subprocess.run([inscricao],check=True)


if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=PROJECT/'.work') as tmp:
        raiz=Path(tmp)
        if len(sys.argv)==2:fonte=Path(sys.argv[1]).resolve()
        else:
            preparar_dll(raiz/'controle')
            fonte=raiz/'controle/brasil'
        testar(fonte,raiz)
