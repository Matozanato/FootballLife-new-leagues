"""Preenche as vagas do Federal A após a conferência do plantel e da edição regional."""
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json
import re
import struct
import sys

from federal_a import EDICAO,FONTE,PROJECT,check,index,ler,normalizar,table_dir,u32
from bezinha.montar import bits,escrever_bin,fixed,set_bits,texto
from brasil.adesao_paulista import gravar
from escobar import DISPENSAS,PENDENCIAS
from procedurais import TAG,banco_nomes,gerar_dados,registro


def completar(d):
    check(d.name.startswith('Ordem 2') or d.is_relative_to(PROJECT/'.work'),'Use a candidata de desenvolvimento')
    conf=d/'Conferencia/ordem2'
    arquivo=conf/'complemento-elencos-federal.json'
    db=table_dir(d/'SiderAddons/livecpk/_FL26Brasil')
    p=index(db/'Player.bin','Player');a=index(db/'PlayerAssignment.bin','PlayerAssignment')
    def conferir(rel):
        for tid,clube in rel['clubes'].items():
            for v in clube['inclusoes']:
                aid,pid=v['vinculo'],v['id']
                check((u32(a[aid],4),u32(a[aid],8))==(pid,int(tid)) and
                      all(texto(p[pid],o,61)==v['nome'] for o in (68,129,190,251)) and
                      (v['origem']=='procedural')==v['nome'].endswith(TAG),'Vínculo ou grafia incompatível')
        return rel['totais']
    if arquivo.exists():return conferir(json.loads(arquivo.read_bytes()))
    fonte=json.loads((FONTE/'complemento_2026.json').read_bytes())
    # Nomes completos separam os homônimos dos clubes já instalados, por país, posição e nascimento.
    completos={1119110:'Facundo Gadiel Sánchez',1011874:'Agustín Milton Zapata',1374262:'Thiago Joaquín Rodríguez'}
    for c in fonte.values():
        for bio in c['atletas']:
            if bio[3] in completos:bio[0]=completos[bio[3]]
    fonte['77902']['atletas'].append(['Pablo Nicolás Domínguez',5,['Argentina'],None,None,None,None])
    regiao=json.loads((FONTE.parent/'regional/partidas_2026.json').read_bytes())
    posteriores={normalizar(n) for j in regiao['jogos'] for lado in j[-1] for n in lado}
    times={c['id']:c for c in EDICAO['clubes']}
    nomes=banco_nomes(p,144)
    todos={normalizar(texto(r,off,61)) for r in p.values() for off in (68,129,190,251)}
    outros=Counter(normalizar(bio[0]) for c in fonte.values() for bio in c['atletas'])
    nomes[2].update(outros)
    inscritos=defaultdict(list)
    for row in a.values():
        if u32(row,8) in times:inscritos[u32(row,8)].append(row)
    referencias=defaultdict(list)
    for rows in inscritos.values():
        for row in rows:
            r=p[u32(row,4)]
            referencias[bits(r,434,4)].append(r)
    sys.path.insert(0,str(PROJECT/'framework'))
    from editor_modules import EditorModules
    ld=EditorModules(d/'FL26 Mod Studio/FL26ModStudio.exe');sys.meta_path.insert(0,ld)
    try:import playeredit
    finally:sys.meta_path.remove(ld)
    novos=[];vinculos=[];rel={}
    faixa=(i for i in range(200000,201000) if i not in p and i not in a)
    rejeitados={normalizar(n) for n in DISPENSAS+list(PENDENCIAS)+
                 ['Nahuel Barreto','Carlos Vera','Matías Rodríguez','Matías Esteban Rodríguez']}
    for tid,clube in times.items():
        rows=inscritos[tid];fisicos=[p[u32(r,4)] for r in rows]
        posicoes=[bits(r,434,4) for r in fisicos]
        ja={normalizar(texto(r,68,61)) for r in fisicos}
        camisas={(u32(r,12)&1023)+1 for r in rows};ordens={(u32(r,12)>>10)&63 for r in rows}
        fonte2=fonte[str(tid)]
        rel[tid]={'antes':len(rows),'fonte':fonte2['fonte'],'inclusoes':[],'retidos':[]}
        originais={normalizar(n) for n,*_ in clube['plantel']}
        def cadastrar(nome,pos,nacao,bio=None):
            pid=next(faixa)
            modelos=referencias[pos]
            if not modelos:
                modelos=[r for r in p.values() if bits(r,434,4)==pos and bits(r,233,9)==144]
            check(modelos,'Posição sem modelo')
            base=modelos[pid%len(modelos)]
            if bio:
                r=bytearray(base);struct.pack_into('<I',r,8,pid)
                for off in (68,129,190,251):fixed(r,off,61,nome.encode())
                n,_,_,origem_id,dob,altura,contrato=bio
                if dob:
                    nasc=date.fromisoformat(dob)
                    idade=2027-nasc.year-int((1,1)<(nasc.month,nasc.day))
                    if 15<=idade<=46:playeredit.setf(r,'Age',idade)
                if altura: playeredit.setf(r,'Height (cm)',altura)
                detalhe={'origem':'plantel 2026','perfil':origem_id,'nascimento':dob,'contrato_publicado':contrato,
                         'presente_no_primeiro_levantamento':normalizar(n) in originais}
                if tid==77902 and origem_id in (1119110,1374262,None):
                    detalhe['fonte_complementar']='https://atleticoescobar.com.ar/list/player-list/'
                if origem_id is None:
                    detalhe['convocacao_local']='https://www.radiodeportesescobar.com/liga-escobarense-atletico-escobar-inicia-su-camino-frente-al-recien-ascendido-america/'
            else:
                r=bytearray(registro(base,pid,nome,playeredit));detalhe={'origem':'procedural'}
            set_bits(r,233,9,nacao)
            ordem=next(i for i in range(45) if i not in ordens)
            camisa=next(i for i in range(1,100) if i not in camisas)
            ordens.add(ordem);camisas.add(camisa);novos.append(bytes(r))
            vinculos.append(struct.pack('<4I',pid,pid,tid,(ordem<<10)|(camisa-1)))
            rel[tid]['inclusoes'].append(dict(id=pid,vinculo=pid,nome=nome,posicao=pos,**detalhe))
            ja.add(normalizar(nome));todos.add(normalizar(nome));posicoes.append(pos)
        # Dois goleiros para o fluxo de edição; dar prioridade aos nomes em duas relações independentes.
        for bio in sorted(fonte2['atletas'],key=lambda b:(b[1]!=0, normalizar(b[0]) not in originais)):
            n,pos,paises,*_=bio;k=normalizar(n)
            if len(posicoes)>=23 and posicoes.count(0)>=2:break
            if k in ja or pos is None or (pos==0 and posicoes.count(0)>=2) or (pos!=0 and len(posicoes)>=23):continue
            motivo=None
            if k in todos or outros[k]!=1:motivo='identidade homônima ou já cadastrada'
            elif k in posteriores or (tid==77902 and k in rejeitados):motivo='filiação posterior ou pendência de edição'
            elif not paises or paises[0] not in ('Argentina','Paraguay','Uruguay','Chile','Brazil','Colombia','Peru','Ecuador','Bolivia','Venezuela'):
                motivo='nacionalidade pendente'
            if motivo:
                rel[tid]['retidos'].append([n,motivo]);continue
            nacional={'Argentina':144,'Paraguay':150,'Uruguay':152,'Chile':147,'Brazil':146,'Colombia':148,
                      'Peru':151,'Ecuador':149,'Bolivia':145,'Venezuela':153}[paises[0]]
            cadastrar(n,pos,nacional,bio)
        # Um terceiro goleiro publicado tem precedência sobre uma identidade criada.
        for bio in fonte2['atletas']:
            n,pos,paises,*_=bio;k=normalizar(n)
            if len(posicoes)>=23:break
            if pos==0 and paises[:1]==['Argentina'] and k not in todos and k not in ja and k not in posteriores and outros[k]==1:
                cadastrar(n,pos,144,bio)
        for n,pos in gerar_dados(tid,posicoes,nomes):
            cadastrar(n,pos,144)
        check(len(posicoes)>=23 and posicoes.count(0)>=2,'Campo insuficiente')
        rel[tid]['depois']=len(posicoes)
    mundo=d/'SiderAddons/livecpk/_FL26Brasil/fl26world.txt';mod=d/'SiderAddons/modules/fl26world.txt'
    ini=mundo.read_bytes();check(ini==mod.read_bytes(),'Receitas divergentes')
    cab,q=re.subn(rb'(?m)^(game fl27 teams=\d+ players=)(\d+)(?=\r?$)',
                   lambda m:m[1]+str(max(int(m[2]),len(p)+len(novos))).encode(),ini)
    check(q==1,'Cabeçalho ausente')
    with TemporaryDirectory(dir=PROJECT/'.work') as tmp:
        pasta=Path(tmp)
        saidas={mundo:cab,mod:cab}
        for tab,antes,add in [('Player',p,novos),('PlayerAssignment',a,vinculos)]:
            escrever_bin(db,pasta,tab,antes,add)
            rev=index(pasta/(tab+'.bin'),tab)
            check(len(rev)==len(antes)+len(add) and all(rev[k]==v for k,v in antes.items()),'Releitura divergente')
            saidas[db/(tab+'.bin')]=(pasta/(tab+'.bin')).read_bytes()
        totals=Counter(i['origem'] for c in rel.values() for i in c['inclusoes'])
        resumo={'data_de_corte':'2026-11-27','hipotese':'Continuidade na abertura projetada dos jogadores da edição sem nova filiação identificada. Contratos com término publicado requerem revalidação.',
                'totais':dict(totals),'clubes':rel}
        gravar(saidas,{arq:arq.read_bytes() for arq in saidas})
        p=index(db/'Player.bin','Player');a=index(db/'PlayerAssignment.bin','PlayerAssignment')
        conferir({'clubes':{str(k):v for k,v in rel.items()},'totais':dict(totals)})
        arquivo.write_text(json.dumps(resumo,ensure_ascii=False,indent=1)+'\n','utf8')
    return dict(totals)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('candidata',type=Path)
    print(completar(p.parse_args().candidata.resolve(strict=True)))
