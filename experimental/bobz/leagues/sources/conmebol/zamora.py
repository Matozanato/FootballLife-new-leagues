"""Inscreve o Zamora FC B e os 17 clubes nos quatro turnos da Segunda de 2026."""
import argparse
import csv
from datetime import date
import json
from pathlib import Path
import shutil
import struct
import sys
import tempfile
from futve2 import DIR, ZAMORA, formato, receita
from integrar_piramides import ORIGEM, PROJECT, campo, check, index, table_dir, u32
from futve import validar_dll
sys.path.insert(0,str(DIR.parent/'ordem2'))
from abertura import assemble, load, montar, salvar_tabela, validate, vincular_escudos
sys.path.insert(0,str(PROJECT/'framework'))
from editor_modules import EditorModules

CLUBE='Zamora FC B'
PLANTEL='https://www.transfermarkt.mx/zamora-fc-b/startseite/verein/43372'
LISTA='https://es.wikipedia.org/wiki/Zamora_F%C3%BAtbol_Club_%22B%22'
ESCUDO='https://tmssl.akamaized.net/images/wappen/head/43372.png'
# Nome, posição, camisa publicada e nascimento quando identificado.
PLANTEL_2026=[
    ('Eduard Paredes','GK',None,None),('José Cadenas','RB',18,'2003-02-02'),
    ('Martín Calderón','CB',15,'2004-10-11'),('José Ojeda','CB',None,None),
    ('Jean Exime','LB',28,'2006-01-12'),('Ángel León','CMF',6,None),
    ('Robert Herrera','CMF',29,'2005-01-08'),('Elis Herrera','AMF',7,'2007-11-04'),
    ('José Arenas','RWF',13,None),('José Flores','SS',None,None),('Pablo Andrea','CF',9,'2001-04-06'),
    ('Hermes Carreño','GK',None,'2006-04-21'),('Julio Patiño','LB',2,'2007-03-31'),
    ('Nicolás Zuluaga','RB',17,None),('Leonardo Arellano','CMF',22,None),
    ('Gabriel Estacio','CMF',10,None),('Eric Noriega','CMF',27,'2005-06-27'),
    ('Adolfo Uzcátegui','CMF',14,None),('Habraham Bravo','CMF',16,None),
    ('Héctor Ramírez','CMF',None,'2001-10-16'),('Héctor Manrique','RWF',None,'2006-07-29'),
    ('Julio Rondón','AMF',24,None),('Jordanny Díaz','CF',None,'2006-12-12'),
    ('Daniel Muñoz','GK',None,'2006-02-10'),('Franger García','CMF',None,None),
    ('Johandry Rubio','CMF',None,None),('Andrés Viloria','CMF',None,None),('Anderson Dávila','CMF',None,None),
    ('Miguel Mendoza','CMF',None,'2006-02-10'),('Elmer Guerrero','CMF',None,'2006-02-23'),
    ('Néstor Guevara','LB',None,'2009-10-28'),('Alexis Flores','RWF',None,'2008-05-06'),
]


def aplicar(alvo):
    alvo=alvo.resolve(strict=True)
    check(alvo.is_relative_to(PROJECT/'.work') or alvo.parent==PROJECT/'entregas' and alvo.name.startswith('Ordem 2'),
          'Selecione a candidata de desenvolvimento')
    mundo=alvo/'SiderAddons/livecpk/_FL26Brasil'
    mod=alvo/'SiderAddons/modules'
    conf=alvo/'Conferencia/ordem2'
    regconf=conf/'futve2-zamora.json'
    raw=(mundo/'fl26world.txt').read_bytes()
    check(raw==(mod/'fl26world.txt').read_bytes(),'Receitas divergentes')
    texto=receita(raw)
    validar_dll(mod/'fl26brasil.dll',texto)
    db=table_dir(mundo)
    old=index(db/'Team.bin','Team')
    if ZAMORA in old:
        _,campo_atual=campo(load(db/'CompetitionEntry.bin'),339)
        check(regconf.exists() and campo_atual[-1]==ZAMORA and len(campo_atual)==17 and texto==raw,
              'Zamora B cadastrado com outra configuração')
        return json.loads(regconf.read_bytes())
    check(all((t&16383)!=(ZAMORA&16383) for t in old) and not regconf.exists(),'Identidade de clube ocupada')
    tecnico='Josué Ortiz'
    usados={camisa for _,_,camisa,_ in PLANTEL_2026 if camisa}
    livres=iter(i for i in range(1,100) if i not in usados)
    atletas={i:[nome,camisa or next(livres),'elenco 2026','',PLANTEL,1,pos=='GK']
              for i,(nome,pos,camisa,_) in enumerate(PLANTEL_2026,1)}
    dados={'atletas':{CLUBE:atletas},'tecnicos':{CLUBE:[tecnico,'https://www.transfermarkt.com/spielbericht/index/spielbericht/4869300']},
           'jogos':[],'fonte':'{}','federacao':'Zamora B','campo_registro':'indice_da_lista','numeros_publicados':False}
    editor=ORIGEM/'FL26 Mod Studio/FL26ModStudio.exe'
    loader=EditorModules(editor)
    sys.meta_path.insert(0,loader)
    try:
        import mkkits as kits
        import playeredit
    finally:
        sys.meta_path.remove(loader)
    with tempfile.TemporaryDirectory(dir=PROJECT/'.work/ordem2-andes') as t:
        tmp=Path(t)
        ledger=tmp/'elenco-zamora.csv'
        resumo=montar(mundo,tmp/'novos',ledger,clubes=[(ZAMORA,CLUBE,CLUBE,'Zamora Fútbol Club B','Barinas','ZAB')],
                     dados=dados,modelo=73615)
        stage=tmp/'mundo'
        assemble(mundo,tmp/'novos',stage)
        tabelas=table_dir(stage)
        player=tabelas/'Player.bin'
        jogadores=index(player,'Player')
        oficiais={x[0]:x[1:] for x in PLANTEL_2026}
        with ledger.open(encoding='utf-8-sig',newline='') as arq:
            for item in csv.DictReader(arq,delimiter=';'):
                if 'provisório' not in item['origem']: continue
                pid=int(item['player_id'])
                pos,camisa,dob=oficiais[item['nome']]
                vals={'Registered Position':pos}
                if dob: vals['Age']=str(2026-date.fromisoformat(dob).year)
                antigo=jogadores[pid]
                novo=bytearray(antigo)
                for key,value in vals.items():playeredit.setf(novo,key,playeredit.parse(key,value))
                playeredit.natural(novo,antigo,vals)
                jogadores[pid]=novo
        salvar_tabela(player,jogadores.values())
        ent=tabelas/'CompetitionEntry.bin'
        rows=list(load(ent))
        linhas,ids=campo(rows,339)
        check(len(ids)==16 and {73615,73625}==set(ids[-2:]),'Segunda anterior divergente')
        nova=bytearray(linhas[-1])
        struct.pack_into('<II',nova,0,ZAMORA,max(u32(r,4) for r in rows)+1)
        nova[9]=17
        salvar_tabela(ent,[*rows,nova])
        reg=tabelas/'CompetitionRegulation.bin'
        regs=index(reg,'CompetitionRegulation')
        rr=bytearray(regs[346]);check(rr[11]&63==16,'Tamanho de liga anterior divergente')
        rr[11]=(rr[11]&0xc0)|17;regs[346]=rr
        salvar_tabela(reg,regs.values())
        nova_receita=receita((stage/'fl26world.txt').read_bytes())
        (stage/'fl26world.txt').write_bytes(nova_receita)
        validate(stage)
        # As três definições remetem às texturas reais do uniforme do Zamora principal.
        uni=stage/kits.TEAM_DIR;uni.mkdir(parents=True,exist_ok=True)
        for nome in ('UniformParameter.bin','UniColor.bin'):shutil.copy2(mundo/kits.TEAM_DIR/nome,uni/nome)
        rawkits,es,header=kits.archive(str(uni/'UniformParameter.bin'))
        proto=kits.kit_key(899)[1]
        defs={k[len(proto):-4]:rawkits[o:o+n] for k,o,n in es if k.startswith(proto) and k.endswith('.bin')}
        check(set(defs)=={'1st','2nd','GK1st'},'Uniforme do Zamora principal incompleto')
        kits.write(['--archive','--unicolor',str(uni/'UniColor.bin')],str(stage),False,rawkits,es,header,
                   [((ZAMORA,CLUBE),(899,defs))])
        blobs,lista,_=kits.archive(str(uni/'UniformParameter.bin'))
        pacote={k:blobs[o:o+n] for k,o,n in lista}
        for k,o,n in es:check(pacote[k]==rawkits[o:o+n],'Uniforme existente modificado')
        pasta,stem=kits.kit_key(ZAMORA)
        for k,v in defs.items():
            nome=stem+k+'.bin'
            check(pacote[nome]==v and (uni/str(pasta)/nome).read_bytes()==v,'Uniforme do filial divergente')
        vincular_escudos(stage,{ZAMORA},DIR/'zamora')
        _,_,ajustes=formato()
        info={'team_id':ZAMORA,'cid':339,'rid':346,'campo':ids+[ZAMORA],'elenco':resumo,
              'plantel':PLANTEL,'lista_auxiliar':LISTA,'escudo':ESCUDO,'uniforme_doador':899,
              'jogos_disputados_2026':242,'wo_2026':14,'grade_futura':256,'desvios_2026':len(ajustes)//5,
              'hipoteses':'Retorno do Marítimo após 2026, mesmas séries e janelas. Camisas sem número publicado e atributos sem perfil conciliado são provisórios.'}
        info_json=tmp/'futve2-zamora.json'
        info_json.write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n','utf8')
        arquivos={mundo/p.relative_to(stage):p for p in stage.rglob('*') if p.is_file()}
        arquivos[mod/'fl26world.txt']=stage/'fl26world.txt'
        arquivos[conf/ledger.name]=ledger;arquivos[regconf]=info_json
        anteriores={}
        try:
            for dst,src in arquivos.items():
                if dst.is_file() and dst.read_bytes()==src.read_bytes():continue
                dst.parent.mkdir(parents=True,exist_ok=True)
                backup=tmp/('antes-'+str(len(anteriores))) if dst.exists() else None
                if backup:shutil.copy2(dst,backup)
                anteriores[dst]=backup
                with tempfile.NamedTemporaryFile(dir=dst.parent,delete=False) as f: temp=Path(f.name)
                try:shutil.copyfile(src,temp);temp.replace(dst)
                finally:temp.unlink(missing_ok=True)
        except Exception:
            for dst,origem in anteriores.items():
                if origem:shutil.copy2(origem,dst)
                else:dst.unlink(missing_ok=True)
            raise
    return info


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('candidata',type=Path)
    print(aplicar(p.parse_args().candidata)['elenco']['atletas_inscritos'])
