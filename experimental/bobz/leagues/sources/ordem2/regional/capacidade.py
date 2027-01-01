"""Lê e grava no editor um CID para as 70 zonas do Regional, somente em bancada."""
import argparse
from collections import Counter
import json
from pathlib import Path
import shutil
import struct
import sys

DIR=Path(__file__).resolve().parent
sys.path.insert(0,str(DIR.parent))
from abertura import PROJECT, check, cid, index, salvar_tabela, table_dir, u32
from expandir import DATABASE, KEYS, REC
from conmebol.auditar import normalizar
sys.path.insert(0,str(PROJECT/'framework'))
from editor_modules import EditorModules

CAMPO=json.loads((DIR.parent.parent/'conmebol/argentina2026.json').read_bytes())['regional']['regioes']
FIXTURE=json.loads((DIR/'zonas_2026.json').read_bytes())
CID=825


def preparar(candidata,saida):
    check(saida.is_relative_to(PROJECT/'.work') and not saida.exists(),'Use uma bancada nova em E:')
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    db=table_dir(mundo)
    regs=index(db/'CompetitionRegulation.bin','CompetitionRegulation')
    competicoes=index(db/'Competition.bin','Competition')
    clubes=index(db/'Team.bin','Team')
    livres=[i for i in range(1024,62*1024,2048) if i not in regs and i+1024 not in regs]
    reservados=list(range(33792,48129,2048))
    check(CID not in competicoes and set(reservados)<=set(livres),'Orçamento do Regional indisponível')
    # IDs de bancada só são reutilizados por chave independente. A composição de elencos valida o cadastro definitivo.
    por_nome={}
    for i,r in clubes.items():
        if (u32(r,0x46)>>2)&511==144:
            nome=normalizar(r[368:438].split(b'\0')[0].decode('utf8'))
            por_nome.setdefault(nome,[]).append(i)
    novas_cores={i&16383 for i in clubes}
    definidos=set(range(78000,78245))
    completos=definidos<=clubes.keys()
    check(completos or not {i&16383 for i in definidos}&novas_cores,'IDs parcialmente ocupados')
    disponiveis=iter(sorted(definidos))
    partidas=json.loads((DIR/'partidas_2026.json').read_bytes())['jogos']
    zonas=[]; cadastro={}; usados=set()
    homonimos=Counter(normalizar(c['nome']) for g in CAMPO.values() for campo in g.values() for c in campo)
    for regiao,grupos in CAMPO.items():
        for numero,(nome,participantes) in enumerate(grupos.items(),1):
            check(nome==f'Zona {numero}','Ordem de zonas divergente')
            inscritos=[]
            for clube in participantes:
                chave=normalizar(clube['nome'])
                candidatos=por_nome.get(chave,[])
                confere=len(candidatos)==1 and homonimos[chave]==1 and len(chave)>=20 and clube['cidade'] and (
                    normalizar(clube['cidade']) in chave or normalizar(clube['provincia']) in chave)
                tid=next(disponiveis)
                check(not confere or candidatos==[tid],'Identidade já existente fora da faixa regional')
                if completos:
                    check(((u32(clubes[tid],0x46)>>2)&511)==144,'Federação do clube incorreta')
                check(tid not in usados,'Dupla inscrição no Regional'); usados.add(tid)
                cadastro[tid]={**clube,'situação':'cadastrado' if confere else 'identidade esportiva para a bancada'}
                inscritos.append(tid)
            jogos=[(dia,inscritos[a],inscritos[b]) for reg,z,dia,a,b,*_ in partidas
                   if reg==regiao and z==numero]
            check({(a,b) for _,a,b in jogos}=={(a,b) for a in inscritos for b in inscritos if a!=b},
                  'Fixture incompleto')
            zonas.append({'regiao':regiao,'zona':numero,'nome':f'{regiao} - Zona {numero}',
                          'inscritos':inscritos,'jogos':jogos})
    blocos=[]
    for z in sorted(zonas,key=lambda obj:-len(obj['inscritos'])):
        for bloco in blocos:
            if len(bloco['inscritos'])+len(z['inscritos'])<=32:break
        else:
            bloco={'rid':reservados[len(blocos)],'inscritos':[],'jogos':[]}
            blocos.append(bloco)
        z['rid']=bloco['rid'];bloco['inscritos'].extend(z['inscritos']);bloco['jogos'].extend(z['jogos'])
    check((len(cadastro),len(zonas),len(blocos),sum(len(b['jogos']) for b in blocos))==(245,70,8,632),
          'O campo diverge da edição argentina')
    saida.mkdir(parents=True)
    loader=EditorModules(candidata/'FL26 Mod Studio/FL26ModStudio.exe')
    sys.meta_path.insert(0,loader)
    try:
        import leaguebuilder as lb, mkleague as mk
        lb.W.set_cid_wide(True)
        check(CID in lb.free_comp_ids(db)[0],'CID indisponível no editor')
        nomes=['Competition','CompetitionRegulation','CompetitionEntry']
        tables=[mk.load(db,n+'.bin') for n in nomes]
        primeiro=blocos[0]
        mk.add_league(*tables,CID,primeiro['rid'],mk.enc_region(17),'Torneo Regional Federal Amateur',
                      'ARGENTINA_REGIONAL_AMATEUR',primeiro['inscritos'],proto_code='FL_335_LEAGUE',quiet=True,tier=4)
        arq_reg=tables[1]; modelo=arq_reg[-REC['CompetitionRegulation']:]
        for b in blocos[1:]:
            r=bytearray(modelo);struct.pack_into('<H',r,mk.R_ID,b['rid'])
            r[mk.R_TEAMS]=(r[mk.R_TEAMS]&192)|len(b['inscritos']);arq_reg.extend(r)
        entries=tables[2]; tam=REC['CompetitionEntry']; padrao=entries[-tam:]; eid=u32(padrao,4)
        pos=len(primeiro['inscritos'])
        for bloco in blocos[1:]:
            for t in bloco['inscritos']:
                eid+=1;pos+=1;r=bytearray(padrao);struct.pack_into('<II',r,0,t,eid);r[9]=pos;entries.extend(r)
        for tab,nome in zip(tables[:2],nomes[:2]):
            stride=REC[nome];tab[:]=b''.join(sorted([tab[i:i+stride] for i in range(0,len(tab),stride)],key=KEYS[nome]))
        mk.write_tables(saida,*tables)
        for nome in nomes:
            old=index(db/(nome+'.bin'),nome); new=index(table_dir(saida)/(nome+'.bin'),nome)
            check([(k,r) for k,r in new.items() if k in old]==list(old.items()),nome+' legado modificado')
            check(bytes(mk.load(table_dir(saida),nome+'.bin'))==b''.join(new.values()),'Releitura do editor divergente')
    finally:sys.meta_path.remove(loader)
    # A prova de representação não atribui elencos ou promove IDs provisórios para a portátil.
    alvo=table_dir(saida)/'Team.bin'
    shutil.copy2(db/'Team.bin',alvo); novos=dict(clubes)
    for tid,c in cadastro.items():
        if tid in clubes:continue
        r=bytearray(clubes[73355]);struct.pack_into('<I',r,8,tid)
        rotulo=(c['nome']+' ('+c['cidade']+')').encode()[:69].decode('utf8','ignore').encode()
        r[368:438]=rotulo.ljust(70,b'\0');novos[tid]=bytes(r)
    salvar_tabela(alvo,[novos[i] for i in sorted(novos)])
    times=index(alvo,'Team')
    check(all(times[k]==v for k,v in clubes.items()) and cadastro.keys()<=times.keys(),'Equipe divergente')
    ent=index(table_dir(saida)/'CompetitionEntry.bin','CompetitionEntry')
    check({(r[9],u32(r,0)) for r in ent.values() if cid(r,8,11)==CID}==
          set(enumerate((i for b in blocos for i in b['inscritos']),1)),'Campo físico divergente')
    regs_depois=index(table_dir(saida)/'CompetitionRegulation.bin','CompetitionRegulation')
    check({r for r,v in regs_depois.items() if cid(v,8,2320)==CID}=={b['rid'] for b in blocos},
          'Regulamento de outra competição')
    rel={'origem':FIXTURE['fonte'],'cids_antes':len(competicoes),'rids_antes':len(regs),'pares_antes':len(livres),
         'cids_depois':len(competicoes)+1,'rids_depois':len(regs_depois),'pares_depois':len(livres)-len(blocos),
         'cid':CID,'cadastro':cadastro,'zonas':zonas,'blocos':blocos}
    (saida/'regional.json').write_text(json.dumps(rel,ensure_ascii=False,separators=(',',':'))+'\n','utf8')
    return {k:v for k,v in rel.items() if k not in ('cadastro','zonas','blocos')}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('candidata',type=Path);p.add_argument('saida',type=Path)
    args=p.parse_args();print(preparar(args.candidata.resolve(strict=True),args.saida.resolve()))
