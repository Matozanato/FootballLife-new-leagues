"""Instala o Interior de referência e conserva a abertura esportiva condicionada aos campos da edição."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from bancada_interior import CHAVE, CID, NOME, RIDS, ZONAS, conferir, montar
from capacidade import PROJECT, check, table_dir
from caliente_publicar import conferir as conferir_receita, gravar
from editor_modules import EditorModules
from expandir import validate
from interior_runtime import leitor_interior
from test_campos_seriados import testar


def datas(raw):
    linhas=raw.decode('utf8').splitlines()
    i,=[i for i,l in enumerate(linhas) if l.startswith('xline fl26_swiss_br_dates ')]
    janela=range(91,266,6)
    check(len(janela)==30 and janela[-1]<275,'A fase de grupos precisa terminar antes das oitavas')
    numeros=list(map(int,linhas[i].split()[2:]));existentes={}
    p=0
    while p<len(numeros):
        rid,n=numeros[p:p+2];p+=2
        if rid in RIDS:
            check(rid not in existentes and numeros[p:p+n]==list(janela),'Janela anterior do Interior divergente')
            existentes[rid]=n
        p+=n
    for rid in RIDS:
        if rid not in existentes:
            linhas[i]+=' '+' '.join(map(str,(rid,30,*janela)))
    sep='\r\n' if b'\r\n' in raw else '\n'
    return (sep.join(linhas)+sep).encode('utf8')


def receita(raw):
    linhas=datas(raw).decode('utf8').splitlines()
    check(not any(l.startswith(f'league {RIDS[0]} ') for l in linhas),'Interior já instalado')
    for i,rid in enumerate(RIDS):
        linhas.extend((f'league {rid} cid={CID} region=17 country=144 conf=4 slot=197 tier=4 '
                       f'promote=0 demote=0 clubs=16 legs=2 cal=1 kickoff=91 name={NOME}',
                       f'fieldblock {CID} 2027 {rid} {1+16*i} 16 64',
                       f'lphase {RIDS[0]} {rid} 5', f'lpname {rid} Zona {chr(65+i)}'))
    linhas.extend((f'lphase {RIDS[0]} {CHAVE} 2', f'lpname {CHAVE} Eliminatorias'))
    sep='\r\n' if b'\r\n' in raw else '\n'
    return (sep.join(linhas)+sep).encode('utf8')


def publicar(candidata, anterior, fonte, join, publicar):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),'Selecione a candidata')
    sider=candidata/'SiderAddons';mods=sider/'modules';m=sider/'livecpk/_FL26Brasil'
    editor=candidata/'FL26 Mod Studio/pack/modules'
    dll='fl26brasil.dll';lua='brasil_config.lua';world='fl26world.txt'
    exe=candidata/'FL26 Mod Studio/FL26ModStudio.exe'
    check((mods/'fl26join.dll').read_bytes()==(editor/'fl26join.dll').read_bytes()==(join/'fl26join.dll').read_bytes(),
          'Join divergente')
    antes={p:p.read_bytes() for p in (mods/dll,editor/dll,mods/lua,editor/lua,m/world,mods/world)}
    check(antes[mods/dll]==antes[editor/dll]==(anterior/dll).read_bytes() and
          antes[mods/lua]==antes[editor/lua] and antes[m/world]==antes[mods/world],'Cópias anteriores divergentes')
    raw=receita(antes[m/world]);loader=leitor_interior(antes[mods/lua])
    novos=dict.fromkeys((mods/dll,editor/dll),(fonte/dll).read_bytes())
    novos.update(dict.fromkeys((mods/lua,editor/lua),loader))
    novos.update(dict.fromkeys((m/world,mods/world),raw))
    projecao=conferir(candidata,fonte.parent/'ensaio-02')['cenarios'][0]
    regiao=projecao['regioes_projetadas_interior']
    zonas=[[t for r in par for t in zona if regiao[t]==r]
           for zona,par in zip(projecao['zonas_projetadas_interior'],ZONAS,strict=True)]
    blocos=[[CID,2027,rid,1+16*i,16,64] for i,rid in enumerate(RIDS)]
    pacote=EditorModules(exe)
    with TemporaryDirectory(dir=fonte.parent) as temp:
        palco=Path(temp)/'prova';l=Path(temp)/lua;l.write_bytes(loader)
        sys.meta_path.insert(0,pacote)
        try:
            import mkleague
            rids=montar(table_dir(m),palco,zonas,mkleague)
        finally:
            sys.meta_path.remove(pacote)
        (palco/world).write_bytes(raw)
        validate(m,palco)
        check([c[6:] for c in testar(join,palco,blocos,l)]==zonas,'A releitura não recuperou as quatro zonas')
        for p in table_dir(palco).glob('*.bin'):
            destino=table_dir(m)/p.name
            antes[destino]=destino.read_bytes();novos[destino]=p.read_bytes()
    recibo=candidata/'Conferencia/ordem2/interior-argentina.json'
    check(not recibo.exists(),'Recibo do Interior já existe')
    provas=subprocess.check_output([sys.executable,'-X','utf8','-B',Path(__file__).with_name('interior_runtime.py'),
                                    '.',fonte,'--teste',candidata],text=True,encoding='utf8',cwd=PROJECT)
    rel={'cid':CID,'rids':[*RIDS,CHAVE],'regulamentos_compostos':len(rids),'fonte':str(fonte.relative_to(PROJECT)),
         'campo_de_referencia':zonas,'campos':blocos,'replays':provas.splitlines(),
         'configuracao':'xline fl26_swiss_interior_inscritos 2027 <64 Team IDs em blocos de oito por região>',
         'controles':conferir_receita(fonte/dll,raw),'sha256_receita':sha256(raw).hexdigest(),
         'sha256_leitor':sha256(loader).hexdigest(),'sha256_dll':sha256(novos[mods/dll]).hexdigest(),
         'ativado':False,'limite':'O campo previsto para consulta não produz partidas sem a inscrição de 2027. '
         'São exigidos os direitos da carreira e o campo do Regional sem coincidências.'}
    antes[recibo]=None;novos[recibo]=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    if publicar:
        return [p.name for p in gravar(novos,antes)]
    return {'arquivos':len(novos),'regulamentos':len(rids),'provas':rel['replays']}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for nome in ('candidata','anterior','fonte','join'):
        p.add_argument(nome,type=Path)
    p.add_argument('--publicar',action='store_true')
    a=p.parse_args()
    print(publicar(*(getattr(a,n).resolve(strict=True) for n in ('candidata','anterior','fonte','join')),a.publicar))
