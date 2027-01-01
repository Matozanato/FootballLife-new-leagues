"""Compõe os cadastros do Federal A com a conciliação da edição e os IDs livres do PES."""
import argparse
from collections import defaultdict
from datetime import date, datetime
import json
from pathlib import Path
import shutil
import sys
import tempfile

from abertura import DIR, PROJECT, assemble, check, index, montar, salvar_tabela
from abertura import table_dir, u32, uniformes_provisorios, validate, vincular_escudos
from newlife import CSV, DECISOES, ler, normalizar

FONTE=DIR/'federal_a'
EDICAO=json.loads((FONTE/'clubes.json').read_bytes())
POS={'ARQ':'GK','Arquero':'GK','DEF':'CB','Defensa Central':'CB','Defensa Lateral Derecho':'RB',
     'Defensa Lateral Izquierdo':'LB','MED':'CMF','Mediocampista Central':'CMF',
     'Centrocampista defensivo':'DMF','Mediocampista Ofensivo':'AMF','Volante Izquierdo':'LMF',
     'Volante Derecho':'RMF','DEL':'CF','Centro Delantero':'CF','Delantero Derecho':'RWF',
     'Delantero Izquierdo':'LWF','Segundo Delantero':'SS'}


def elenco():
    times=[]; fichas={}; atletas={}; tecnicos={}; indices={}
    for c in EDICAO['clubes']:
        tid=c['id']
        if tid==77900:
            continue
        nome=c['nome']
        sigla=normalizar(nome)[:3].upper()
        times.append((tid,nome,nome,nome,'',sigla))
        indices[tid]=c['indice_cadastro']
        if len(c['tecnicos'])==1:
            tecnicos[nome]=[c['tecnicos'][0],c['fonte']]
        bancos=defaultdict(list)
        for bio in c['plantel']:
            n,pos,nasc,altura,pais=bio
            if pos in POS and pais in ('','ba'):
                bancos[POS[pos]].append(bio)
        # Escolher as posições da equipe inicial antes de completar o banco por setor.
        titulares=[]
        for alternativas in [('GK',),('RB','CB'),('CB',),('CB',),('LB','CB'),('DMF','CMF'),
                ('CMF','AMF'),('RMF','RWF','CMF'),('LMF','LWF','CMF'),('CF','SS'),('CF','SS','AMF')]:
            for pos in alternativas:
                if bancos[pos]:
                    titulares.append(bancos[pos].pop(0))
                    break
        sobras=[]
        while any(bancos.values()):
            sobras.extend(p.pop(0) for p in bancos.values() if p)
        atletas[nome]={}
        for i,bio in enumerate((titulares+sobras)[:45],1):
            n,pos,nasc,altura,pais=bio
            fichas[tid,normalizar(n)]=(bio,c)
            atletas[nome][i]=[n,i,'plantel 2026','',c['fonte'],1,POS[pos]=='GK']
    return times,{'atletas':atletas,'tecnicos':tecnicos,'jogos':[],'fonte':'{}','federacao':'Federal A',
                  'campo_registro':'indice_local','numeros_publicados':False,'indices_cadastro':indices},fichas


def aplicar(candidata):
    check(candidata.is_relative_to(PROJECT/'.work') or (candidata.parent==PROJECT/'entregas' and
          candidata.name.startswith('Ordem 2')),'Selecione a candidata de desenvolvimento')
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    runtime=candidata/'SiderAddons/modules/fl26world.txt'
    conf=candidata/'Conferencia/ordem2'
    check(runtime.read_bytes()==(mundo/'fl26world.txt').read_bytes(),'Receitas divergentes')
    check(not (conf/'elenco-federal-a.json').exists(),'Inscrição anterior exige conferência')
    editor=candidata/'FL26 Mod Studio/FL26ModStudio.exe'
    times,dados,fichas=elenco()
    sys.path.insert(0,str(PROJECT/'framework'))
    from editor_modules import EditorModules
    loader=EditorModules(editor)
    sys.meta_path.insert(0,loader)
    try:
        import playeredit
    finally:
        sys.meta_path.remove(loader)
    recusas={r['source_hash'] for r in ler(DECISOES) if r['action']=='NAO_IMPORTAR'}
    perfis=defaultdict(list)
    for r in ler(CSV):
        if r['_source_hash'] not in recusas:
            perfis[r['club_id'],normalizar(r['name']),r['birth_date']].append(r)
    with tempfile.TemporaryDirectory(dir=PROJECT/'.work') as t:
        tmp=Path(t)
        ledger=tmp/'elenco-federal-a.csv'
        resumo=montar(mundo,tmp/'novos',ledger,clubes=times,dados=dados,modelo=73355)
        alvo=tmp/'mundo'
        assemble(mundo,tmp/'novos',alvo)
        arq=table_dir(alvo)/'Player.bin'
        jogadores=index(arq,'Player')
        cruzados=[]; atualizados=0
        referencia=date(2027,1,1)
        for local in ler(ledger):
            if 'provisório' not in local['origem']:
                continue
            tid=int(local['team_id']); pid=int(local['player_id'])
            k=normalizar(local['nome'])
            (_,pos,nasc,h,_),clube=fichas[tid,k]
            vals={'Registered Position':POS[pos]}
            if h:
                vals['Height (cm)']=str(round(float(h)*100))
            if nasc:
                nascimento=datetime.strptime(nasc,'%d/%m/%Y').date()
                idade=referencia.year-nascimento.year-((referencia.month,referencia.day)<(nascimento.month,nascimento.day))
                if 15<=idade<=46:
                    vals['Age']=str(idade)
                encontrados=perfis[clube['newlife'],k,nascimento.isoformat()]
                if len(encontrados)==1:
                    nl=encontrados[0]
                    vals={**{key:v for key,v in nl.items() if key in playeredit.FIELDS and v},**vals}
                    cruzados.append([tid,pid,local['nome'],nl['newlife_id']])
            antes=jogadores[pid]
            reg=bytearray(antes)
            for campo,valor in vals.items():
                playeredit.setf(reg,campo,playeredit.parse(campo,valor))
            playeredit.natural(reg,antes,vals)
            check(reg[68:]==antes[68:] and u32(reg,8)==pid,'Identidade modificada')
            jogadores[pid]=bytes(reg); atualizados+=1
        salvar_tabela(arq,jogadores.values())
        validate(alvo)
        uni=Path('common/character0/model/character/uniform/team')
        (alvo/uni).mkdir(parents=True,exist_ok=True)
        for n in ('UniformParameter.bin','UniColor.bin'):
            shutil.copy2(mundo/uni/n,alvo/uni/n)
        kits=uniformes_provisorios(alvo,ledger,editor)
        escudos=vincular_escudos(alvo,{c[0] for c in times},FONTE)
        check(len(times)==36 and min(resumo['campos_por_clube'].values())>=11 and kits==escudos==108,
              'Cadastro incompleto no Federal A')
        for arq in alvo.rglob('*'):
            if arq.is_file():
                dest=mundo/arq.relative_to(alvo)
                if not dest.exists() or dest.read_bytes()!=arq.read_bytes():
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copy2(arq,dest)
        runtime.write_bytes((alvo/'fl26world.txt').read_bytes())
        resumo.update({'escudos':escudos,'uniformes':kits,'perfis_atualizados':atualizados,
                       'perfis_newlife':cruzados,'temporada':2026,'fontes':{c['id']:c['fonte'] for c in EDICAO['clubes']}})
        shutil.copy2(ledger,conf/ledger.name)
        (conf/'elenco-federal-a.json').write_text(json.dumps(resumo,ensure_ascii=False,indent=1)+'\n','utf8')
        return {k:resumo[k] for k in ('clubes_criados','atletas_inscritos','perfis_atualizados','uniformes','escudos')}|{'newlife':len(cruzados)}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('candidata',type=Path)
    print(aplicar(p.parse_args().candidata.resolve(strict=True)))
