"""Monta os elencos e a inscrição física do Regional sobre o banco composto."""
import argparse
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys

from capacidade import CID, DIR, PROJECT, check, index, table_dir
from cadastros_piramides import montar_cadastros
from brasil.adesao_paulista import gravar
from expandir import REC, validate
from interface import aplicar as aplicar_interface
from test_capacidade import testar as testar_tela

sys.path.insert(0,str(PROJECT/'expansao/piramides'))
from grades import validar_dll
from campos_seriados import loader
from test_campos_seriados import testar as testar_inscricao


def configurar(raw, edicao):
    linhas=raw.decode('utf8').splitlines()
    check(not any(l.startswith(f'fieldblock {CID} ') for l in linhas),'Regional já inscrito')
    datas,=[i for i,l in enumerate(linhas) if l.startswith('xline fl26_swiss_br_dates ')]
    estreia=(date(2026,8,30)-date(2026,1,1)).days
    pos=1
    cortes=[]
    for bloco in edicao['blocos']:
        rid=bloco['rid']
        n=len(bloco['inscritos'])
        grade=[rid,0x300|n|(0x400 if n%2 else 0),6,len(bloco['jogos'])]
        grade.extend(v for jogo in bloco['jogos'] for v in jogo)
        cortes.append([CID,2026,rid,pos,n,245])
        linhas[datas]+=' '+' '.join(map(str,[rid,6,*(estreia+7*i for i in range(6))]))
        linhas.extend([f'league {rid} cid={CID} region=17 country=144 conf=4 slot=197 tier=4 promote=0 demote=0 '
                       f'clubs={n} legs=2 cal=1 kickoff={estreia} name=Torneo Regional Federal Amateur',
                       'xline fl26_swiss_brgrid '+' '.join(map(str,grade)),
                       'fieldblock '+' '.join(map(str,cortes[-1]))])
        pos+=n
    check(pos==246,'Posições físicas do Regional inválidas')
    quebra='\r\n' if b'\r\n' in raw else '\n'
    return (quebra.join(linhas)+quebra).encode('utf8'),cortes


def montar_bancada(candidata, banco, saida, escudos):
    edicao=json.loads((banco/'regional.json').read_bytes())
    fontes=json.loads((DIR/'planteles_2026.json').read_bytes())
    clubes=[]
    for tid,clube in edicao['cadastro'].items():
        nome=f"{clube['nome']} ({clube['cidade']})"
        if len(nome.encode())>69:
            nome=clube['nome'].encode()[:69].decode('utf8','ignore')
        clubes.append({**clube,'id':int(tid),'nome_pes':nome})
    ids=[c['id'] for c in clubes]
    bases={tid:(203000+25*(tid-78000),)*2 for tid in ids}
    indices={tid:900+tid-78000 for tid in ids}
    if escudos:
        fontes_arte=json.loads((DIR/'fontes_clubes.json').read_bytes())
        arte={p.stem:{'sha256_png':sha256(p.read_bytes()).hexdigest(),
                     'clube':'https://www.soloascenso.com.ar'+fontes_arte[p.stem]['fonte']}
              for p in escudos.glob('*.png')}
        (escudos/'origens.json').write_text(json.dumps(arte,ensure_ascii=False,indent=2)+'\n','utf8')
    rel=montar_cadastros(candidata/'SiderAddons/livecpk/_FL26Brasil',
                        candidata/'FL26 Mod Studio/FL26ModStudio.exe',saida,clubes,fontes,
                        pais=144,modelo=73355,bases_atletas=bases,indices_cadastro=indices,
                        federacao='AFA',escudos=escudos,rotulo='planteles-regional')
    check(rel['cadastrados']==245 and rel['reais']+rel['procedurais']==5635,'Elenco regional incompleto')
    for n in ('Competition.bin','CompetitionRegulation.bin','CompetitionEntry.bin'):
        shutil.copy2(table_dir(banco)/n,table_dir(saida)/n)
    return {k:rel[k] for k in ('cadastrados','reais','procedurais','escudos')}


def publicar(candidata,banco,stage,anterior,join,fonte):
    check(candidata.is_relative_to(PROJECT/'.work') or
          (candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2')),
          'Selecione a candidata de desenvolvimento')
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    mod=candidata/'SiderAddons/modules'
    editor=candidata/'FL26 Mod Studio/pack/modules'
    rel=json.loads((banco/'regional.json').read_bytes())
    raw=stage/'fl26world.txt'
    base_stage=raw.read_bytes()
    receita,cortes=configurar(base_stage,rel)
    receita_atual=mundo/'fl26world.txt'
    check(receita_atual.read_bytes()==(mod/'fl26world.txt').read_bytes(),'Receitas divergentes')
    for tabela in REC:
        antes=table_dir(mundo)/(tabela+'.bin')
        depois=table_dir(stage)/antes.name
        if depois.exists():
            novo=index(depois,tabela)
            check(all(novo.get(k)==v for k,v in index(antes,tabela).items()),
                  'O cadastro de bancada diverge da base atual em '+tabela)
    try:
        raw.write_bytes(receita)
        validate(mundo,stage)
    finally:
        raw.write_bytes(base_stage)
    shutil.copytree(anterior/'brasil',fonte)
    aplicar_interface(fonte,rel)
    dll=fonte/'fl26brasil.dll'
    zig=PROJECT/'.work/zig-0.15.2/ziglang/zig.exe'
    subprocess.run([zig,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o',dll.name,
                    'fl26swiss.c','-lkernel32'],cwd=fonte,check=True)
    testar_tela(banco,fonte,ja_aplicado=True)
    provas=validar_dll(dll,receita)
    leitor=mod/'brasil_config.lua'
    vetores=testar_inscricao(join,stage,cortes,leitor)
    check([v[6:] for v in vetores]==[b['inscritos'] for b in rel['blocos']],'Inscrição releu clubes diferentes')
    relatorio={'cid':CID,'clubes':245,'zonas':70,'partidas_primeira_fase':632,
               'rids_total':rel['rids_depois'],'pares_livres':rel['pares_depois'],
               'controles_dll':provas,'turnos_tela_bancada':3}
    conf=candidata/'Conferencia/ordem2'
    arquivos={}
    for f in stage.rglob('*'):
        if f.is_file():
            r=f.relative_to(stage)
            arquivos[conf/r.name if r.parts[0]=='Conferencia' else mundo/r]=f.read_bytes()
    arquivos.update(dict.fromkeys((mod/'fl26world.txt',receita_atual),receita))
    arquivos[leitor]=loader(leitor.read_bytes())
    arquivos[editor/leitor.name]=loader((editor/leitor.name).read_bytes())
    check(arquivos[leitor]==arquivos[editor/leitor.name],'Leitor do editor diverge da carreira')
    for chave,nova in [('brasil',dll),('join',join/'fl26join.dll')]:
        binario=nova.read_bytes()
        for pasta in (mod,editor):
            p=pasta/nova.name
            check(p.read_bytes()==(anterior/chave/nova.name).read_bytes(),
                  'O módulo da candidata diverge da composição de origem')
            arquivos[p]=binario
        relatorio['sha256_'+chave]=sha256(binario).hexdigest()
    arquivos[conf/'regional-integracao.json']=(json.dumps(relatorio,indent=2)+'\n').encode()
    return len(gravar(arquivos,{p:p.read_bytes() if p.exists() else None for p in arquivos}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('candidata',type=Path)
    p.add_argument('banco',type=Path)
    p.add_argument('saida',type=Path)
    p.add_argument('--escudos',type=Path)
    p.add_argument('--publicar',type=Path,nargs=3,metavar=('ORIGEM_MODULOS','JOIN','FONTE'))
    a=p.parse_args()
    candidata=a.candidata.resolve(strict=True)
    if a.publicar:
        print(publicar(candidata,a.banco,a.saida,*[p.resolve() for p in a.publicar]))
    else:
        print(montar_bancada(candidata,a.banco,a.saida,a.escudos))
