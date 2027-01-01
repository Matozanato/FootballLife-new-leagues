"""Reconstitui o sorteio e os placares de 2026 no código da DLL da candidata."""
from pathlib import Path
import shutil
import re
import subprocess
import sys
import tempfile

from auditar import FONTES, PROJECT, catalogo
from equador import DIR, EDICAO, FASES, GRADE, diretivas
from grades import GRADES, gerar
from pacena import ZIG


def testar(fonte,destino,mundo,join):
    fonte=Path(fonte)
    src=destino/'equador-replay'
    shutil.copytree(fonte,src,ignore=shutil.ignore_patterns('*.dll','*.lib','*.exe','*.pdb'))
    p=src/'fl26swiss.c'
    texto=p.read_text('utf8')
    for func,resposta in [('static unsigned char* get_rec(uint16_t id)','registro_ec(id)'),
                          ('static void orc_list(uint16_t reg, const uint32_t* cl, unsigned n)','lista_ec(reg,cl,n)')]:
        head=func+'\n{'
        assert texto.count(head)==1
        texto=texto.replace(head,head+'\n  return '+resposta+';')
    p.write_text(texto,'utf8')
    p=src/'brasil_engine.h'
    texto=p.read_text('utf8')
    head='static unsigned char* br_matches(uint32_t* cap)\n{'
    assert texto.count(head)==1
    p.write_text(texto.replace(head,head+'\n  return partidas_ec(cap);'),'utf8')
    p=src/'brasil_regional.h'
    texto=p.read_text('utf8')
    a=texto.index('      start_stage(0, pool->reg);')
    b=texto.index('      br_state_pool_registering = 0;',a)
    # O transporte recebe os IDs via orc_list e simula a abertura do registro.
    p.write_text(texto[:a]+texto[b:],'utf8')
    # Executa as duas fontes que irão ao pacote. Somente o transporte de inscrições,
    # registros de clubes e a resolução de endereço do módulo são substituídos.
    join_src=destino/'join-replay'
    shutil.copytree(join,join_src,ignore=shutil.ignore_patterns('*.dll','*.lib','*.exe','*.pdb'))
    p=join_src/'fl26join.c'
    texto=p.read_text('utf8')
    pos=texto.index('static void cal_exchange(const uint16_t* closed, int nclosed)\n{')
    fim=texto.index('\n#else',pos)
    trecho=texto[pos:fim]
    a=trecho.index('  void** owner')
    b=trecho.index('  for (int i = 0; i < g_ncpair;',a)
    trecho=trecho[:a]+'''  unsigned char* blk=(unsigned char*)"";
  uint32_t mask=127;
  clubrec_fn club=ec_prova_clube;
'''+trecho[b:]
    for anterior,novo in [('GetModuleHandleA("fl26brasil.dll")','(HMODULE)1'),
         ('(ec_table_fn)(void*)GetProcAddress(layer,"fl26_swiss_ec_table")','fl26_swiss_ec_table'),
         ('calendar_closing_year(game_date())','calendar_closing_year(2027*365+3)'),
         ('cal_table(p->','ec_prova_tabela(p->'),('cal_list(p->','ec_prova_lista(p->'),
         ('((setclubs_fn)(uintptr_t)(g_base + SETCLUBS_RVA))(p->up, &va, 1)','ec_prova_gravar(p->up,va.b,na)'),
         ('((setclubs_fn)(uintptr_t)(g_base + SETCLUBS_RVA))(p->low, &vb, 1)','ec_prova_gravar(p->low,vb.b,nb)')]:
        assert anterior in trecho
        trecho=trecho.replace(anterior,novo)
    texto=texto[:pos]+trecho+texto[fim:]
    assert texto.count('static int cal_eligible(uint32_t h)\n{')==1
    texto=texto.replace('static int cal_eligible(uint32_t h)\n{','static int cal_eligible(uint32_t h)\n{\n return 1;')
    # Os dois módulos têm símbolos de ligação locais com os mesmos nomes.
    for simbolo in ('g_tramp_set','teardown_pre','teardown_handler','g_tramp_teardown'):
        texto=re.sub(r'\b'+simbolo+r'\b','join_teste_'+simbolo,texto)
    p.write_text(texto,'utf8')
    exe=destino/'equador.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',src,'-I',join_src,DIR/'test_equador.c',DIR/'test_ec_join.c','-o',exe,'-lkernel32'],check=True)
    campos=catalogo(mundo)['equador']
    regs={k:campos[str(k)]['clubes'] for k in (224,341)}
    dados=[(GRADE,gerar(k,regs[k],GRADES[str(k)]['rodadas'])[0]) for k in regs]
    dados+=diretivas(campos)[0]
    tipos={GRADE:1,'xline fl26_swiss_brregional ':2,'xline fl26_swiss_brstate_pool ':3}
    ops=[[tipos[p],len(v),*v] for p,v in dados if p in tipos]
    blocos=[[len(ops)],*ops]
    for rid,campo in regs.items():
        blocos.append([len(campo),*sorted(campo,reverse=True)])
    jogos=[]
    for fonte_,r in [('fase_regular_a',224),('fase_regular_b',341)]:
        jogos.extend([r,a,b,x,y] for _,a,b,x,y in EDICAO[fonte_])
    for rid in FASES:
        jogos.extend([rid,a,b,x,y] for rodada in EDICAO['grupos'][str(rid)] for _,a,b,x,y in rodada if x is not None)
    projetados=[[rid,a,b,0,0] for rid in FASES for rodada in EDICAO['grupos'][str(rid)] for _,a,b,x,y in rodada if x is None]
    blocos.extend([[len(jogos),len(jogos)+len(projetados)],*jogos,*projetados])
    for liga,primeiro,n,_ in FASES.values():
        nomes=FONTES['equador']['edicoes'][str(liga)][primeiro-1:primeiro-1+n]
        ids={nome:i for i,nome in regs[liga].items()}
        blocos.append([n,*[ids[nome] for nome in nomes]])
    for ordem in ([],[73484,73482,73483,73480],[],[73501,73500,73497,73491,73492,73499],
                  [73494,73496,73498,73493,73495,73490]):
        blocos.append([len(ordem),*ordem])
    subprocess.run([exe],input='\n'.join(' '.join(map(str,l)) for l in blocos),text=True,check=True)


if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=PROJECT/'.work') as tmp:
        testar(Path(sys.argv[1]),Path(tmp),Path(sys.argv[2])/'SiderAddons/livecpk/_FL26Brasil',Path(sys.argv[1]).parent/'join')
