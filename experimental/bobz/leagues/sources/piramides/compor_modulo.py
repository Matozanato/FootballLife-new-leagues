"""Constrói e verifica o módulo compartilhado das pirâmides da Ordem 2 em uma bancada nova."""
import argparse
import ctypes
import json
from pathlib import Path
import subprocess
import sys

from pacena import DIR, ORIGEM_DLL, ZIG, preparar_dll, sha
from test_pacena import testar


def construir(destino,equador=False,auf=False,auf_c=False,venezuela=False,chile=False,ch_copa=False,auf_bc=False,auf_dc=False,paulista=False,ascenso=False,escolhas=False,futve2=False):
    destino=destino.resolve()
    if destino.exists():raise ValueError('A bancada de compilação precisa de uma pasta nova')
    preparar_dll(destino,[DIR.parent/'ordem2/grade-512.patch',DIR.parent/'conmebol/reducido.patch'])
    fonte=destino/'brasil'
    h=fonte/'brasil_regional.h'
    original=h.read_text('utf8')
    limite='(!metro && v[5] > BRGRID_PAIRS)'
    if original.count(limite)!=1:raise ValueError('Guarda de partidas regionais incompatível')
    h.write_text(original.replace(limite,'(!metro && v[5] > 256u)'),'utf8')
    br=DIR.parent/'brasil'
    sys.path.insert(0,str(br))
    from modulo_ordem2 import aplicar_fontes
    aplicar_fontes(fonte)
    if equador:
        from equador_fontes import aplicar_fontes as fases
        fases(fonte)
    if auf:
        sys.path.insert(0,str(DIR.parent/'ordem2/uruguai'))
        from modulo_auf import aplicar_fontes as divisional
        divisional(fonte)
    if auf_c:
        if not (auf and equador):raise ValueError('A camada da C pressupõe AUF D e LigaPro')
        from modulo_c import aplicar_fontes as divisional_c
        divisional_c(fonte)
    if venezuela:
        for arq in ('copa_venezuela.patch','copa_venezuela_reabertura.patch'):
            subprocess.run(['git','apply','--no-index','--whitespace=error',DIR.parent/'conmebol'/arq],cwd=fonte,check=True)
    if chile:
        p=fonte/'fl26swiss.c'
        s=p.read_text('utf8')
        matriz='static br_fixture_day br_fixture_days[1024];'
        limite='(n - 1) / 5 > 1024'
        if s.count(matriz)!=1 or s.count(limite)!=1:raise ValueError('Capacidade de remarcações incompatível')
        s=s.replace(matriz,'enum { BR_FIXTURE_MAX = 2048 };\nstatic br_fixture_day br_fixture_days[BR_FIXTURE_MAX];')
        p.write_text(s.replace(limite,'(n - 1) / 5 > BR_FIXTURE_MAX'),'utf8')
    if ch_copa:
        from chile_fontes import aplicar as copa_liga
        copa_liga(fonte)
        for arquivo,const in [('brasil_grid.h','BRGRID_REGS'),('fl26swiss.c','BR_LEAGUE_CALENDARS')]:
            p=fonte/arquivo;t=p.read_text('utf8');chave=f'#define {const} 128'
            if t.count(chave)!=1:raise ValueError('Capacidade de origem divergente: '+const)
            p.write_text(t.replace(chave,f'#define {const} 256'),'utf8')
    if auf_bc:
        from ligacao_auf import aplicar_brasil
        aplicar_brasil(fonte)
    if auf_dc:
        from promocao_d import aplicar_brasil as aplicar_dc
        aplicar_dc(fonte)
    if paulista:
        from adesao_paulista import aplicar_fontes as aplicar_paulista
        aplicar_paulista(fonte)
    if futve2:
        for arq in ('futve2_grade.patch','futve2_acesso.patch'):
            subprocess.run(['git','apply','--no-index','--whitespace=error',DIR.parent/'conmebol'/arq],cwd=fonte,check=True)
    if ascenso:
        from ascenso_fontes import aplicar as liguilla
        liguilla(fonte)
    dll=fonte/'fl26brasil.dll'
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s',
                    '-o',dll.name,'fl26swiss.c','-lkernel32'],cwd=fonte,check=True)
    exe=destino/'sorteio.exe'
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',fonte,br/'test_sorteio_verde.c','-o',exe,'-lkernel32'],check=True)
    verde=subprocess.run([exe],check=True,capture_output=True,text=True).stdout.strip()
    if paulista:
        from auditar import PROJECT, RECIPE
        from test_adesoes import testar as validar_paulista
        pasta=destino/'adesao-paulista'
        pasta.mkdir()
        validar_paulista(fonte,pasta,PROJECT/'entregas/Ordem 1 - Capacidade de competicoes/SiderAddons/modules'/RECIPE)
    testar(fonte,destino)
    if ch_copa:
        from test_copa_chile import testar as validar_chile
        validar_chile(fonte,destino)
    if ascenso:
        from chile_chain import construir as construir_chain
        from test_chain_chile import testar as testar_chain
        from test_ascenso import testar as testar_ascenso
        testar_ascenso(fonte,destino)
        chain=construir_chain(destino)
        testar_chain(destino/'chain',destino)
    if auf:
        from test_nativo import testar as validar_auf
        validar_auf(fonte,destino)
    if auf_c:
        from test_c_nativo import testar as validar_c
        validar_c(fonte,destino)
    if equador:
        from equador_join import construir as construir_join
        from test_equador import testar as validar_equador
        from auditar import PROJECT
        join=construir_join(destino,auf_bc,auf_dc,escolhas,futve2)
        validar_equador(fonte,destino,PROJECT/'entregas/Ordem 1 - Capacidade de competicoes/SiderAddons/livecpk/_FL26Brasil',destino/'join')
        if auf_dc:
            from test_movimentos import testar as movimento
            movimento(destino/'join',destino)
        if escolhas:
            from test_escolha import testar as testar_escolhas
            pasta=destino/'escolhas';pasta.mkdir()
            testar_escolhas(destino/'join',dll,pasta)
    lib=ctypes.CDLL(str(dll))
    reg=lib.fl26_swiss_brregional
    reg.argtypes=(ctypes.POINTER(ctypes.c_uint32),ctypes.c_int)
    def regional(jogos):
        v=[11,12,2026,2,20,jogos,1,1,2,1001,1002,25,0,1,1,2]
        return reg((ctypes.c_uint32*len(v))(*v),len(v))
    if (regional(256),regional(257))!=(1,0):raise ValueError('O teto de outros regulamentos divergiu')
    if chile:
        def remarcacoes(n):
            v=[2026,*[x for k in range(n) for x in (223,1000+k,5000,90,91)]]
            return lib.fl26_swiss_br_fixture_days((ctypes.c_uint32*len(v))(*v),len(v))
        if (remarcacoes(2048),remarcacoes(2049))!=(2048,0):raise ValueError('Limite de remarcações divergiu')
    if ch_copa:
        def vetor(v):return (ctypes.c_uint32*len(v))(*v)
        for q,esp in [(256,256),(257,-1)]:
            v=[x for i in range(q) for x in (i+1,1,78)]
            if lib.fl26_swiss_br_dates(vetor(v),len(v))!=esp:raise ValueError('Teto de calendários divergente')
        for rid in range(1,258):
            v=[rid,2,1,1,1,10,20]
            if lib.fl26_swiss_brgrid(vetor(v),len(v))!=int(rid<=256):raise ValueError('Teto de grades divergente')
    resultado={'origem':ORIGEM_DLL,'dll':str(dll),'sha256':sha(dll.read_bytes()),'copa_verde':verde,
               'pacena':'78 partidas, classificados, mando, vencedor, final incompleta, promovido',
               'guarda_regional':[256,257],'equador':equador,'uruguai_d':auf,'uruguai_c':auf_c,'copa_venezuela':venezuela,
               'guarda_remarcacoes':[2048,2049] if chile else None,'guarda_grades_calendarios':[256,257] if ch_copa else None,
               'copa_chilena':ch_copa,'ligacao_b_c':auf_bc,'ligacao_d_c':auf_dc,'adesao_paulista':paulista}
    if equador:resultado['join']=join
    if ascenso:resultado['chain']=chain
    if escolhas:resultado['licencas_auf_e_escolhas']=True
    if futve2:resultado['futve2']=True
    (destino/'resultado.json').write_text(json.dumps(resultado,ensure_ascii=False,indent=2)+'\n','utf8')
    return resultado


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destino',type=Path)
    parser.add_argument('--equador',action='store_true')
    parser.add_argument('--auf',action='store_true')
    parser.add_argument('--auf-c',action='store_true')
    parser.add_argument('--venezuela',action='store_true')
    parser.add_argument('--chile',action='store_true')
    parser.add_argument('--ch-copa',action='store_true')
    parser.add_argument('--auf-bc',action='store_true')
    parser.add_argument('--auf-dc',action='store_true')
    parser.add_argument('--paulista',action='store_true')
    parser.add_argument('--ascenso',action='store_true')
    parser.add_argument('--escolhas',action='store_true')
    parser.add_argument('--futve2',action='store_true')
    args=parser.parse_args()
    print(json.dumps(construir(**vars(args)),ensure_ascii=False,indent=2))
