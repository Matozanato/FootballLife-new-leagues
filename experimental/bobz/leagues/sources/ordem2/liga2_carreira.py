"""Composição da fase regional da Liga2 nos 18 inscritos do CID 233."""
import argparse
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

from abertura import PROJECT,check,cid,index,salvar_tabela,table_dir,u32,validate
from brasil.adesao_paulista import gravar
from liga2 import EDICAO,FONTE_RODADAS,fase_regional
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'piramides'))
from grades import validar_dll

RID,CID=344,233
IDS={'Academia Cantolao':73563,'ADA Jaén':73561,'Alianza Universidad':73560,'Ayacucho FC':73562,
     'UCV':73565,'Comerciantes FC':73559,'Deportivo Llacuabamba':73568,'Santos FC':73564,
     'Bentín Tacna Heroica':73566,'Estudiantil CNI':73567,'Carlos A. Mannucci':73569,
     'Pirata FC':73570,'Unión Comercio':73572,'Unión Minas':73573,'USMP':73571,
     'San Marcos':78700,'Deportivo Binacional':78701,'Sport Huancayo':78702}


def configurar():
    jogos=fase_regional()
    grupos=[[IDS[r[0]] for r in EDICAO['tabelas'][g]] for g in ('Grupo 1','Grupo 2')]
    grade=[RID,18|0x300,18,144]
    dias,desvios=[],[]
    inicio=date(2026,1,1)
    for r in range(1,19):
        rodada=[j for j in jogos if j['rodada']==r]
        primeira=min(date.fromisoformat(j['dia']) for j in rodada)
        nominal=(primeira-inicio).days
        dias.append(nominal)
        for j in rodada:
            a,b=map(IDS.get,j['clubes'])
            d=(date.fromisoformat(j['dia'])-inicio).days
            grade.extend((r,a,b))
            if d!=nominal:
                desvios.extend((RID,a,b,nominal,d))
    grupos_numeros=[RID,RID,2026,6,dias[0],144,2,0,*[v for g in grupos for v in (9,*g)]]
    return grupos,grade,[RID,18,*dias],desvios,grupos_numeros


def receita(raw):
    _,grade,datas,desvios,grupos=configurar()
    texto=raw.decode('utf8').splitlines()
    for prefix,antiga,nova in (
        ('league 344 ','clubs=15 legs=2 kickoff=152','clubs=18 legs=2 kickoff='+str(datas[2])),
        ('xline fl26_swiss_br_dates ',None,datas),
        ('xline fl26_swiss_br_fixture_days ',None,desvios),
    ):
        pos,=[i for i,v in enumerate(texto) if v.startswith(prefix)]
        if antiga is not None:
            check(texto[pos].count(antiga)==1,'Receita antiga da Liga2 divergente')
            texto[pos]=texto[pos].replace(antiga,nova)
        else:
            texto[pos]+=' '+' '.join(map(str,nova))
    texto.extend(('xline fl26_swiss_brgrid '+' '.join(map(str,grade)),
                  'xline fl26_swiss_brregional '+' '.join(map(str,grupos))))
    nl='\r\n' if b'\r\n' in raw else '\n'
    return (nl.join(texto)+nl).encode()


def compor(anterior,fonte):
    shutil.copytree(anterior,fonte,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o'))
    arq=fonte/'fl26swiss.c'
    s=arq.read_text('utf8')
    for a,b in (
        ('BR_FIXTURE_MAX = 2048','BR_FIXTURE_MAX = 4096'),
        ('(cfg->active!=1 && !pc_config(cfg))','(cfg->active!=1 && !pc_config(cfg) && cfg->league!=344)'),
    ):
        check(s.count(a)==1,'Ponto de composição divergente: '+a)
        s=s.replace(a,b)
    arq.write_text(s,'utf8')
    subprocess.run([PROJECT/'.work/zig-0.15.2/ziglang/zig.exe','cc','-shared','-target','x86_64-windows-gnu',
                    '-O2','-s','-o','fl26brasil.dll','fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


def publicar(candidata,anterior,fonte):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),
          'Selecione a candidata de desenvolvimento')
    mod=candidata/'SiderAddons/modules'
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    editor=candidata/'FL26 Mod Studio/pack/modules'
    mundo_receita=mundo/'fl26world.txt'
    mod_receita=mod/'fl26world.txt'
    caminhos_dll=[m/'fl26brasil.dll' for m in (mod,editor)]
    check(all(p.read_bytes()==(anterior/p.name).read_bytes() for p in caminhos_dll),'Origem das DLLs divergente')
    raw=mundo_receita.read_bytes()
    check(raw==mod_receita.read_bytes(),'Receitas divergentes')
    nova=receita(raw)
    dll=fonte/'fl26brasil.dll'
    controles=validar_dll(dll,nova)
    banco=table_dir(mundo)
    regs=index(banco/'CompetitionRegulation.bin','CompetitionRegulation')
    times=index(banco/'Team.bin','Team')
    entradas=index(banco/'CompetitionEntry.bin','CompetitionEntry')
    campo=sorted((r for r in entradas.values() if cid(r,8,11)==CID),key=lambda r:r[9])
    anterior_ids={u32(r,0) for r in campo}
    check(len(campo)==15 and regs[RID][11]&63==15 and cid(regs[RID],8,2320)==CID and
          anterior_ids|{78700,78701,78702}==set(IDS.values())<=times.keys(),'Inscritos da Liga2 divergentes')
    check(not set(IDS.values()) & {u32(r,0) for r in entradas.values() if cid(r,8,11)==232},
          'O mesmo clube está nas duas ligas')
    r=bytearray(regs[RID]); r[11]=(r[11]&192)|18
    regs[RID]=bytes(r)
    for pos,tid in enumerate((78700,78701,78702),16):
        chave=max(entradas)+1
        r=bytearray(campo[-1]); r[9]=pos
        struct.pack_into('<II',r,0,tid,chave)
        entradas[chave]=bytes(r)
    dados=dict.fromkeys((mundo_receita,mod_receita),nova)
    dados.update(dict.fromkeys(caminhos_dll,dll.read_bytes()))
    with TemporaryDirectory(dir=fonte.parent) as tmp:
        palco=Path(tmp)
        db=table_dir(palco)
        db.mkdir(parents=True)
        for caminho in banco.glob('*.bin'):
            shutil.copy2(caminho,db/caminho.name)
        for nome,rows in (('CompetitionRegulation',regs),('CompetitionEntry',entradas)):
            p=db/(nome+'.bin')
            salvar_tabela(p,rows.values())
            check(index(p,nome)==rows,'Falha de releitura de '+nome)
            dados[banco/p.name]=p.read_bytes()
        (palco/'fl26world.txt').write_bytes(nova)
        validate(palco)
    rel={'rid':RID,'cid':CID,'clubes':IDS,'rodadas':18,'jogos':144,'sha256_dll':sha256(dll.read_bytes()).hexdigest(),
         'controle':controles,'fontes':{**EDICAO['fontes'],'rodadas':FONTE_RODADAS},
         'abertura':'Campo da edição de referência 2026. Quatorze mandos de W.O. usam o primeiro dia da rodada.',
         'pendencias':'Cinco grupos finais, playoff de acesso, W.O. automático, elegibilidade da filial e movimentação anual.'}
    p=candidata/'Conferencia/ordem2/liga2-peru.json'
    dados[p]=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('anterior',type=Path)
    p.add_argument('fonte',type=Path)
    p.add_argument('--publicar',type=Path)
    a=p.parse_args()
    anterior=a.anterior.resolve(strict=True)
    fonte=a.fonte.resolve()
    if a.publicar:
        print(publicar(a.publicar.resolve(strict=True),anterior,fonte))
    else:
        compor(anterior,fonte)
