"""Inscreve o campeão do Federal A na vaga da Primera Nacional liberada pelo Güemes."""
import argparse
import json
from pathlib import Path
import shutil
import tempfile

from abertura import DIR, PROJECT, assemble, check, cid, index, load, montar, salvar_tabela
from abertura import table_dir, u32, uniformes_provisorios, validate, vincular_escudos

CLUBE='San Martín de Formosa'
FONTE='https://www.afa.com.ar/es/posts/san-martin-de-formosa-se-consagro-campeon-del-torneo-federal-a-2026'
COPA='https://www.copaargentina.org/es/equipos/229_san-martin-de-formosa.html'
# Ordem de escalação, seguida pelos demais jogadores publicados. Camisas ainda provisórias.
NOMES=('Kevin Humeler','Blas Finardi','Oscar Piris','Dylan Leiva','Agustín Griego','Marcelo Bobadilla',
       'Gervasio Núñez','Ricardo Tapia','Lautaro Ceratto','Mauro Siergiejuk','Gianfranco Alegre',
       'Patricio Morichi','Fabricio Illanes','Alejandro Aquino','Brian Peralta','Iván Suárez',
       'Maximiliano Denis','Oscar Chiquichano','Facundo Monín','Nelson Assat','Ariel Vega','Federico Pérez',
       'Emanuel Cuevas','Oscar Maidana','Rolando Serrano','Pablo Lucero','Gonzalo Casazza','Edwin Santilli',
       'Ramiro Alderete','Favio Durán','Facundo Tavoliere','Marcos Cordero')


def aplicar(candidata):
    check(candidata.is_relative_to(PROJECT/'.work') or (candidata.parent==PROJECT/'entregas' and
          candidata.name.startswith('Ordem 2')),'Selecione uma cópia de desenvolvimento')
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    runtime=candidata/'SiderAddons/modules/fl26world.txt'
    conf=candidata/'Conferencia/ordem2'
    check(runtime.read_bytes()==(mundo/'fl26world.txt').read_bytes(),'Receitas divergentes')
    if (conf/'formosa.json').is_file():
        db=table_dir(mundo)
        check(any(cid(r,8,11)==219 and u32(r,0)==77900 for r in load(db/'CompetitionEntry.bin')),
              'O relatório de inscrição do San Martín diverge do banco')
        return json.loads((conf/'formosa.json').read_bytes())
    with tempfile.TemporaryDirectory(dir=PROJECT/'.work') as t:
        tmp=Path(t)
        ledger=tmp/'elenco-formosa.csv'
        clube=[(77900,CLUBE,CLUBE,'Club Sportivo General San Martín de Formosa','Formosa','SMF')]
        times=index(table_dir(mundo)/'Team.bin','Team')
        check(all('formosa' not in r[368:438].split(b'\0')[0].decode('utf8').casefold()
                  for r in times.values() if u32(r,0x46)>>2&511==144),'Reconcilie os clubes argentinos de Formosa existentes')
        atletas={i:[nome,i,'plantel 2026','',COPA if nome in ('Gianfranco Alegre','Patricio Morichi','Emanuel Cuevas')
                     else FONTE,1,nome in ('Kevin Humeler','Patricio Morichi','Oscar Maidana','Marcos Cordero','Facundo Tavoliere')]
                for i,nome in enumerate(NOMES,1)}
        dados={'atletas':{CLUBE:atletas},'tecnicos':{CLUBE:['Marcelo Rubino',FONTE]},'jogos':[],
               'fonte':'{}','federacao':'AFA','campo_registro':'indice_local','numeros_publicados':False}
        resumo=montar(mundo,tmp/'novos',ledger,clubes=clube,dados=dados,modelo=73355)
        alvo=tmp/'mundo'
        assemble(mundo,tmp/'novos',alvo)
        ent=table_dir(alvo)/'CompetitionEntry.bin'
        rows=load(ent)
        (i,)=[i for i,r in enumerate(rows) if cid(r,8,11)==219 and u32(r,0)==73355]
        rows[i]=(77900).to_bytes(4,'little')+rows[i][4:]
        salvar_tabela(ent,rows)
        validate(alvo)
        uni=Path('common/character0/model/character/uniform/team')
        (alvo/uni).mkdir(parents=True,exist_ok=True)
        for n in ('UniformParameter.bin','UniColor.bin'):
            shutil.copy2(mundo/uni/n,alvo/uni/n)
        uniformes_provisorios(alvo,ledger,candidata/'FL26 Mod Studio/FL26ModStudio.exe')
        vincular_escudos(alvo,{77900},DIR/'formosa')
        for arq in alvo.rglob('*'):
            if arq.is_file():
                dest=mundo/arq.relative_to(alvo)
                if not dest.exists() or dest.read_bytes()!=arq.read_bytes():
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copy2(arq,dest)
        runtime.write_bytes((alvo/'fl26world.txt').read_bytes())
        rel={'competicao':219,'sai':73355,'entra':77900,'newlife_pr171':99897,'elenco':resumo,
             'fonte':FONTE,'cadastro_copa':COPA,'projecao':'Vaga do Güemes na zona B até o sorteio de 2027. O Güemes permanece cadastrado e aguarda a inscrição no Federal A.'}
        shutil.copy2(ledger,conf/ledger.name)
        (conf/'formosa.json').write_text(json.dumps(rel,ensure_ascii=False,indent=2)+'\n','utf8')
    return rel


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('candidata',type=Path)
    print(aplicar(p.parse_args().candidata.resolve(strict=True))['elenco']['atletas_inscritos'])
