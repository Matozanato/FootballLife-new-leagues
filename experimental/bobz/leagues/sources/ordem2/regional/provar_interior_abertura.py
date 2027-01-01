"""Compõe e testa a abertura projetada do Interior de 2027 em bancada."""
import argparse
from itertools import chain
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BANCADA=ROOT/'.work/ordem2-raiz/matriz-edicoes-2027'
REGIONAL = ROOT / 'expansao/ordem2/regional'
sys.path[:0] = [str(ROOT / 'expansao'), str(REGIONAL), str(REGIONAL.parent / 'uruguai')]
from expandir import cid, index, table_dir, u32
from interior_2027 import ZONAS
from test_nativo import ZIG, preparar_fonte


def aplicar(fonte, referencia):
    arquivo = fonte / 'interior_runtime.h'
    texto = arquivo.read_text('utf8')
    inicio = 'static int ti_leitura(int ano,uint32_t* plano)\n'
    fim = 'static void ti_listar(uint16_t rid,uint32_t* v)\n'
    if texto.count(inicio) != 1 or texto.count(fim) != 1 or 'TI_PROJETADO' in texto:
        raise ValueError('Fonte da abertura argentina divergente')
    partes = [','.join(map(str,referencia[i:i+16])) for i in range(0,64,16)]
    vetor = 'static const uint32_t ti_referencia[64]={\n  '+',\n  '.join(partes)+'\n};\n\n'
    texto = texto[:texto.index(inicio)] + vetor + (HERE / 'interior_abertura.h').read_text('utf8') + texto[texto.index(fim):]
    arquivo.write_text(texto,'utf8')
    arquivo = fonte / 'fl26swiss.c'
    texto = arquivo.read_text('utf8')
    ancora = '  if (ti_proprio((uint16_t)reg) && reg!=ti_registrando) return 0;'
    if texto.count(ancora)!=1:
        raise ValueError('Gancho de geração das competições divergente')
    arquivo.write_text(texto.replace(ancora,ancora+'\n  if (ti_bloqueia_regional((uint16_t)reg)) return 0;'),'utf8')


def campos(candidata):
    mundo = candidata / 'SiderAddons/livecpk/_FL26Brasil'
    db = table_dir(mundo)
    entrada = index(db/'CompetitionEntry.bin', 'CompetitionEntry')
    camps = {c: [u32(r,0) for r in sorted(entrada.values(), key=lambda r:r[9]) if cid(r,8,11)==c] for c in (825,845)}
    conf = candidata / 'Conferencia/ordem2'
    projecao = json.loads((conf/'interior-argentina.json').read_bytes())['campo_de_referencia']
    assert camps[845] == list(chain.from_iterable(projecao))
    assert len(camps[825])==245 and len(set(camps[845]))==64
    assert len(set(camps[825]) & set(camps[845]))==60
    base, real = json.loads((conf/'abertura-argentina-2027.json').read_bytes())['cenarios']
    regioes = {int(k):v for k,v in real['regioes_projetadas_interior'].items()}
    clubes = [t for par,zona in zip(ZONAS,real['zonas_projetadas_interior'],strict=True)
              for r in par for t in zona if regioes[t]==r]
    campo = real['campos']['regional']
    ref = base['campos']['regional']
    assert len(campo)==len(ref)==181
    assert not (set(campo) & set(clubes) or set(ref) & set(camps[845]))
    mov = {(a,b):v for a,b,v in reversed(real['movimentos'])}
    direitos_reg = mov['regional','federal_a'] + mov['regional','interior']
    direitos_fed = mov['federal_a','nacional'] + mov['federal_a','interior']
    return [*camps[845],*camps[825],*ref,*campo,*clubes,*direitos_reg,*direitos_fed]


def provar(candidata, fonte, pasta):
    src = pasta / 'ensaio'
    preparar_fonte(fonte,src,{
        'fl26swiss.c': {
            'static int rec_day(unsigned char* blk, uint16_t id)': 'return id<=qtd?(int)dates[id]:-1;',
            'static int game_date(void)': 'return year_test*365+day_test;',
            'static uint32_t state_user(void)': 'return 71967u<<14;',
            'static const char* state_path(void)': 'return "abertura-interior.estado";',
            'static void state_store(void)': '',
            'static void state_sync(void)': '',
        },
        'brasil_engine.h': {'static uint32_t br_registered_team(uint32_t id)': 'return id<<14;'},
        'trfa_chaves.h': {
            '__declspec(dllexport) int fl26_swiss_trfa_abertura(int ano,uint32_t* out,int cap)':
            'extern int teste_direitos(unsigned,int,uint32_t*,int);return teste_direitos(0,ano,out,cap);',
        },
        'federal_a_runtime.h': {
            '__declspec(dllexport) int fl26_swiss_federal_movimentos(int ano,uint32_t* out,int cap)':
            'extern int teste_direitos(unsigned,int,uint32_t*,int);return teste_direitos(1,ano,out,cap);',
        },
        'interior_runtime.h': {'static void ti_listar(uint16_t rid,uint32_t* v)': 'montar(rid,v);return;'},
    })
    exe = pasta / 'interior-abertura.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined','-Wno-return-type',
                    '-I',src,'-I',REGIONAL,HERE/'test_interior_abertura.c','-o',exe,'-lkernel32'],check=True)
    times = campos(candidata)
    for i in range(9):
        teste = pasta / str(i)
        teste.mkdir()
        entrada = ' '.join(map(str,[i,*times]))
        subprocess.run([exe],cwd=teste,input=entrada,text=True,check=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('candidata',type=Path)
    p.add_argument('fonte',type=Path)
    p.add_argument('--saida',type=Path)
    a=p.parse_args()
    fonte=a.fonte.resolve(strict=True)
    with tempfile.TemporaryDirectory(dir=BANCADA) as tmp:
        if a.saida:
            destino=a.saida.resolve()
            if not destino.is_relative_to(BANCADA):
                raise ValueError('Use somente a área da proposta')
            shutil.copytree(fonte,destino,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
            aplicar(destino,campos(a.candidata.resolve(strict=True))[:64])
            fonte=destino
            subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s',
                            '-o','fl26brasil.dll','fl26swiss.c','-lkernel32'],cwd=fonte,check=True)
        provar(a.candidata.resolve(strict=True),fonte,Path(tmp))
