"""Acrescenta os clubes departamentais com elencos conciliados e escudos identificados."""
import argparse
from collections import Counter,defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
import tempfile

DIR=Path(__file__).resolve().parent
sys.path.insert(0,str(DIR.parent/'ordem2'))
from cadastros_piramides import montar_cadastros
from abertura import PROJECT,check,index,salvar_tabela,table_dir,u32
from bezinha.montar import bits,normalizar,set_bits,texto
from expandir import validate

PAISES={'Bolivia':145,'Colombia':148,'Argentina':144,'Paraguay':150,
        'Brazil':146,'Ecuador':149,'Gabon':62,'United States':135}
KITS=Path('common/character0/model/character/uniform/team')
DB=Path('common/etc/pesdb')
TABELAS=('Coach','Team','Player','PlayerAssignment','Tactics','TacticsFormation')


def hash_file(p):
    return sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def campos():
    fichas=json.loads((DIR/'simon_planteles_2026.json').read_text('utf8'))
    clubes=json.loads((DIR/'simon_bolivar_2026.json').read_text('utf8'))['clubes']
    locais=json.loads((DIR/'simon_reportagens.json').read_text('utf8'))
    fontes={};atributos={};cadastros=[]
    clubes_por_atleta=defaultdict(list)
    for tid,ficha in fichas.items():
        for p in ficha['atletas']:
            clubes_por_atleta[p['id']].append((tid,p['atual']==ficha['id_tm']))
    ambiguos=[]
    for tid,c in sorted(clubes.items(),key=lambda t:int(t[0])):
        if int(tid)<78500:continue
        ficha=fichas[tid]
        assert ficha['nome']==c['nombre']
        id=int(tid)
        fontes[id]={'atletas':[]}
        nomes=set()
        atuais=sorted(ficha['atletas'],key=lambda p:(p['atual']!=ficha['id_tm'],p['camisa'] is None))
        for p in atuais:
            opcoes=clubes_por_atleta[p['id']]
            atribuidos=[t for t,corrente in opcoes if corrente]
            if len(opcoes)>1 and atribuidos!=[tid]:
                ambiguos.append([id,p['id'],p['nome'],opcoes])
                continue
            nome=p['nome'];k=normalizar(nome)
            if k in nomes:continue
            nomes.add(k)
            fontes[id]['atletas'].append({'nome':nome,'posicao':p['pos'],'fonte':ficha['ficha']})
            atributos[id,k]=p
        cadastros.append({'id':id,'nome':c['nombre'],'nome_pes':c['nombre'],'cidade':c['ciudad']})
    for doc in locais:
        fonte=fontes[doc['clube']]
        if 'tecnico' in doc:fonte['tecnico']={'nome':doc['tecnico'],'fonte':doc['fonte']}
        existentes={normalizar(p['nome']) for p in fonte['atletas']}
        for nome,pos in doc['atletas']:
            if normalizar(nome) not in existentes:
                fonte['atletas'].append({'nome':nome,'posicao':pos,'fonte':doc['fonte']})
    return cadastros,fontes,atributos,ambiguos


def montar(candidata,destino):
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    db=table_dir(mundo)
    controlados=[DB/(t+'.bin') for t in TABELAS]+[KITS/'UniformParameter.bin',KITS/'UniColor.bin',Path('fl26world.txt')]
    anteriores={rel.as_posix():hash_file(mundo/rel) for rel in controlados}
    check(all(anteriores.values()),'Arquivos de abertura ausentes')
    clubes,fontes,atributos,ambiguos=campos()
    ids={c['id'] for c in clubes}
    check(len(ids)==53 and ids==set(range(78500,78553)),'Cadastro dos 53 clubes divergente')
    bases={i:(214000+45*(i-78500),214000+45*(i-78500)) for i in ids}
    indices={i:1400+i-78500 for i in ids}
    equipes=index(db/'Team.bin','Team')
    check(bits(equipes[75088],562,9)==145,'Mineros Potosí com país de outra edição')
    for tabela,k,ndx in [('Player',bases,0),('PlayerAssignment',bases,1)]:
        rows=index(db/(tabela+'.bin'),tabela)
        check(all(not any(b[ndx]+j in rows for j in range(45)) for b in k.values()),'Faixa de '+tabela+' ocupada')
    editor=candidata/'FL26 Mod Studio/FL26ModStudio.exe'
    rel=montar_cadastros(mundo,editor,destino,clubes,fontes,pais=145,modelo=75088,bases_atletas=bases,
                         indices_cadastro=indices,federacao='Simón Bolívar 2026',escudos=DIR/'escudos_simon',rotulo='simon-bolivar')
    dbout=table_dir(destino)
    p=dbout/'Player.bin';pa=dbout/'PlayerAssignment.bin'
    jogadores=index(p,'Player');vinculos=index(pa,'PlayerAssignment')
    equipes_selecao={bits(r,562,9):texto(r,368,70) for r in equipes.values() if r[83]&128}
    for pais,n in PAISES.items():check(equipes_selecao[n]==pais,'País de outra edição: '+pais)
    camisas={};pais_real=Counter()
    for aid,a in vinculos.items():
        tid=u32(a,8);pid=u32(a,4)
        if tid not in ids:continue
        nome=texto(jogadores[pid],68,61)
        jogador=atributos.get((tid,normalizar(nome)))
        if jogador:
            nacional=PAISES[jogador['pais'][0]] if jogador['pais'] else None
            if nacional and 214000<=pid<218000:
                linha=bytearray(jogadores[pid]);set_bits(linha,233,9,nacional);jogadores[pid]=bytes(linha)
                pais_real[jogador['pais'][0]]+=1
        camisas.setdefault(tid,[]).append((aid,jogador['camisa'] if jogador else None))
    for tid,elenco in camisas.items():
        usados=set();restantes=[]
        for aid,camisa in elenco:
            if camisa is None or not 1<=camisa<=99 or camisa in usados:
                restantes.append(aid)
                continue
            usados.add(camisa)
            a=bytearray(vinculos[aid]);set_bits(a,96,10,camisa-1);vinculos[aid]=bytes(a)
        livres=(k for k in range(1,100) if k not in usados)
        for aid in restantes:
            a=bytearray(vinculos[aid]);set_bits(a,96,10,next(livres)-1);vinculos[aid]=bytes(a)
    salvar_tabela(p,jogadores.values());salvar_tabela(pa,vinculos.values())
    for t in TABELAS:
        orig=index(db/(t+'.bin'),t);novo=index(dbout/(t+'.bin'),t)
        check(all(novo.get(k)==v for k,v in orig.items()),'Registro anterior modificado em '+t)
    for t in ids:
        ass=[a for a in vinculos.values() if u32(a,8)==t]
        nums={bits(a,96,10)+1 for a in ass}
        check(len(ass)==len(nums)==23 and max(nums)<=99,'Elenco ou camisas duplicadas')
    validate(destino)
    planilha=destino/'Conferencia/simon-bolivar.csv'
    por_plantel={(u32(a,8),u32(a,4)):bits(a,96,10)+1 for a in vinculos.values() if u32(a,8) in ids}
    with planilha.open(encoding='utf-8-sig',newline='') as f:linhas=list(csv.DictReader(f,delimiter=';'))
    for r in linhas:
        tid=int(r['team_id'])
        r['camisa_banco']=por_plantel[tid,int(r['player_id'])]
        fonte=atributos.get((tid,normalizar(r['nome'])))
        if fonte and fonte['camisa']==r['camisa_banco']:r['camisa_sumula']=r['camisa_banco']
    with planilha.open('w',encoding='utf-8-sig',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=linhas[0].keys(),delimiter=';');wr.writeheader();wr.writerows(linhas)
    rel['nacionalidades_publicadas']=pais_real
    rel['vinculos_multiplos_na_fonte']=ambiguos
    rel['clubes_com_nomes_publicados']=sum(bool(f['atletas']) for f in fontes.values())
    conf=destino/'Conferencia/cadastros-simon-bolivar.json'
    conf.write_text(json.dumps(rel,ensure_ascii=False,indent=1)+'\n','utf8')
    check(all(hash_file(mundo/k)==v for k,v in anteriores.items()),'A origem mudou durante a montagem')
    (destino/'Conferencia/simon-origem.json').write_text(json.dumps(anteriores,indent=2)+'\n','utf8')
    return {k:rel[k] for k in ('cadastrados','reais','procedurais','escudos','clubes_com_nomes_publicados','nacionalidades_publicadas')}


def publicar(candidata,stage):
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil';mod=candidata/'SiderAddons/modules/fl26world.txt'
    origem=json.loads((stage/'Conferencia/simon-origem.json').read_text('utf8'))
    arquivos={}
    for rel,anterior in origem.items():arquivos[mundo/rel]=(stage/rel,anterior)
    arquivos[mod]=(stage/'fl26world.txt',origem['fl26world.txt'])
    for top in (KITS,Path('common/render/symbol/flag')):
        for src in (stage/top).rglob('*'):
            if src.is_file() and src.relative_to(stage).as_posix() not in origem:arquivos[mundo/src.relative_to(stage)]=(src,None)
    for nome in ('simon-bolivar.csv','cadastros-simon-bolivar.json'):
        arquivos[candidata/'Conferencia'/nome]=(stage/'Conferencia'/nome,None)
    mudancas={}
    for dst,(src,old) in arquivos.items():
        now=hash_file(dst);new=hash_file(src)
        if now==new:continue
        check(now==old,'Origem da portátil alterada: '+str(dst))
        mudancas[dst]=(src,old,new)
    if not mudancas:return 0
    with tempfile.TemporaryDirectory(dir=stage.parent) as tmp:
        gravados={}
        try:
            for dst,(src,old,new) in mudancas.items():
                check(hash_file(dst)==old,'Alteração concorrente em '+str(dst))
                dst.parent.mkdir(parents=True,exist_ok=True)
                prev=Path(tmp)/str(len(gravados)) if old else None
                if prev:shutil.copy2(dst,prev)
                with tempfile.NamedTemporaryFile(dir=dst.parent,delete=False) as f: arq=Path(f.name)
                try:
                    shutil.copy2(src,arq);arq.replace(dst)
                finally:arq.unlink(missing_ok=True)
                gravados[dst]=prev
                check(hash_file(dst)==new,'Gravação divergente em '+str(dst))
        except Exception:
            for dst,prev in reversed(gravados.items()):
                if prev:shutil.copy2(prev,dst)
                else:dst.unlink(missing_ok=True)
            raise
    return len(mudancas)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for nome in ('candidata','destino'):parser.add_argument(nome,type=Path)
    parser.add_argument('--publicar',action='store_true')
    a=parser.parse_args()
    resultado=publicar(a.candidata,a.destino) if a.publicar else montar(a.candidata,a.destino)
    print(json.dumps(resultado,ensure_ascii=False,indent=2))
