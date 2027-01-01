"""Testa a inscrição dinâmica de 18 e as duas vagas para a Segunda."""
from pathlib import Path
import subprocess
import sys
import tempfile

from promocao_d import modelos,rodadas
from primera_c import C, COOPER, DIR, abrir, configuracao, ordenar
from test_nativo import PROJECT,ZIG,preparar_fonte


def testar(fonte,destino):
    src=destino/'auf-c-fonte'
    preparar_fonte(fonte,src,{'fl26swiss.c':{
        'static int rec_day(unsigned char* blk, uint16_t id)':'return id<300?dates[id]:-1;',
        'static uint32_t state_user(void)':'return 1234;',
        'static const char* state_path(void)':'return "auf-history.bin";'}})
    path=src/'brasil_regional.h'
    texto=path.read_text('utf8')
    ini=texto.index('      br_state_pool_registering = pool->reg;')
    fim=texto.index('      br_state_pool_registering = 0;',ini)
    texto=texto[:ini]+'      publicar_pool(clubs,pool->count);\n'+texto[fim:]
    path.write_text(texto,'utf8')
    exe=destino/'auf-c.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',src,DIR/'test_c_nativo.c','-o',exe,'-lkernel32'],check=True)
    series,gs,_,_,ks,pool,_=configuracao()
    errado=pool.copy()
    errado[-1]=errado[-2]
    entrada=[]
    for v in (*gs,*ks,pool,errado):entrada.extend((len(v),*v))
    entrada.extend(t for g in series for t in g)
    fonte_regular=[]
    for orig in C['jogos']:
        if orig['fase']!='inicial' or COOPER in (orig['mandante'],orig['visitante']):continue
        # O save usa sua própria apuração. As punições de 2026 ficam na reconstituição histórica.
        jogo={**orig,'pontos_administrativos_para':None}
        fonte_regular.append(jogo)
        entrada.extend((abrir(jogo['mandante']),abrir(jogo['visitante']),*jogo['placar']))
    for serie in 'ABC':
        ranking,_=ordenar([j for j in fonte_regular if j['serie']==serie])
        entrada.extend(abrir(t) for t in ranking[:6])
    # Extra templates are optional while testing the intermediate C-only DLL.
    if (fonte/'auf_campos.h').is_file():
        for rid,grupos in modelos():
            n=sum(map(len,grupos))
            if (rid,n) in ((5120,12),(17408,28)):continue
            jogos=rodadas(grupos)
            v=[rid,n|256|(1024 if n%2 else 0),max(j[0] for j in jogos),len(jogos),
               *(x for j in jogos for x in j)]
            entrada.extend((len(v),*v))
    for i in range(3):
        subprocess.run([exe,str(i)],input=' '.join(map(str,entrada)),text=True,check=True,cwd=destino)


if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=PROJECT/'.work/ordem2-auf') as temp:
        testar(Path(sys.argv[1]).resolve(),Path(temp))
