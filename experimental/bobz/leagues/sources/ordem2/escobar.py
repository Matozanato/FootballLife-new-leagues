"""Concilia o último jogo do Escobar com os vínculos de abertura e os BINs."""
import argparse
from pathlib import Path
import json
import re
import struct
import sys
from tempfile import TemporaryDirectory

from abertura import PROJECT, check, index, table_dir, u32
from bezinha.montar import escrever_bin, fixed, texto
from newlife import CSV, DECISOES, ler, normalizar
from brasil.adesao_paulista import gravar

CLUBE=77902
JOGO='https://atleticoescobar.com.ar/atletico-escobar-perdio-en-chivilcoy-y-cerro-una-temporada-historica-en-su-primer-ano-de-competencia-en-el-federal-a/'
BAIXAS='https://atleticoescobar.com.ar/atletico-escobar-libera-a-11-jugadores-de-su-plantel-de-federal-a/'
ESCORPION='https://www.rectangulodejuego.com/noticia/escorpion-dio-el-batacazo-en-comodoro-le-gano-a-la-cai-y-se-llevo-una-ventaja-de-oro-a-rio-gallegos'
JUVENTUD='https://www.analisisdigital.com.ar/deportes/2026/11/22/juventud-unida-goleo-y-llega-comodo-su-partido-en-gualeguaychu'
TITULARES='Camilo Salamanca|Raúl Villarreal|Matías Billordo|Dante Verón|Agustín Lara|Matías Rodríguez|Carlos Di Pietro|Santiago Piersigilli|Carlos Vera Arévalos|Tomás Portillo|Lucas Núñez'.split('|')
SUPLENTES='Juan Vila|Osias Barreto|Alejandro Medina|Tobías Luna|Nicolás Kilanowski'.split('|')
DISPENSAS='Martín Burgos|Santiago Candia|Franco Díaz|Enzo Flores|Stephane Nwatsock Abouem|Leonel Benítez|Lucas Matas|Luciano Miño|Ezequiel Cerrillo|Esteban Pipino|Kevin Szuchman'.split('|')
PENDENCIAS={
 'Dante Verón':['dante-veron/23982','Titular do Juventud Unida de Gualeguaychú em 22/11.',JUVENTUD],
 'Carlos Vera Arévalos':['carlos-vera/33114','Marcou pelo Escorpión em 22/11.',ESCORPION],
 'Juan Vila':['juan-vila/33112','Marcou pelo Escorpión em 22/11.',ESCORPION],
 'Carlos Di Pietro':['carlos-di-pietro/26590','O perfil indica livre, sem data de rescisão.'],
 'Osias Barreto':['osias-barreto/25395','O perfil indica livre. NewLife 752390 coincide em nascimento, mas a posição diverge da ficha do clube.'],
 'Nicolás Kilanowski':['nicolas-kilanowski/33276','O perfil indica livre, sem data de rescisão.'],
 'Lucas Núñez':['lucas-nunez/27790','O perfil também indica Sanjustino e agrupa partidas históricas. A data do possível retorno não foi confirmada. NewLife 421805 coincide em nascimento.'],
 'Alejandro Medina':['alejandro-medina/31920','O perfil indica Tigre sem data de retorno. O homônimo 63722 de Defensores de Belgrano é goleiro. NewLife 826074 coincide em nascimento.'],
 'Tobías Luna':['tobias-luna/33115','A ficha identifica Tobías Fernando, de 19/06/2005. O boletim da AFA o vinculava ao Armenio em 2024. A identidade PES 64544 e a vigência do vínculo pedem confirmação.','https://www.afa.com.ar/upload/torneo/Placas%20categor%C3%ADas/2024/Junio/Bol.%206504.pdf']}


def aplicar(candidata):
    check(candidata.is_relative_to(PROJECT/'.work') or
          (candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2')), 'Use a candidata de desenvolvimento')
    db=table_dir(candidata/'SiderAddons/livecpk/_FL26Brasil')
    p=index(db/'Player.bin','Player'); a=index(db/'PlayerAssignment.bin','PlayerAssignment')
    campo=[r for r in a.values() if u32(r,8)==CLUBE]
    nome='Matías Esteban Rodríguez'; pid=254110; aid=239110
    recibo=candidata/'Conferencia/ordem2/escobar.json'
    if recibo.exists() and pid in p:
        historico=json.loads(recibo.read_bytes())
        ativos={normalizar(texto(p[u32(r,4)],68,61)) for r in campo}
        check(historico['inclusao']['pid']==pid and aid in a and a[aid] in campo
              and u32(a[aid],4)==pid and texto(p[pid],68,61)==nome
              and sum(u32(r,4)==pid for r in a.values())==1
              and not ativos&set(map(normalizar,DISPENSAS)),'Vínculo publicado do Escobar mudou')
        return len(campo),len(TITULARES+SUPLENTES),len(PENDENCIAS)
    homonimos={i for i,r in p.items() if normalizar(texto(r,68,61))==normalizar('Matías Rodríguez')}
    check(homonimos=={63316,69008} and len(campo) in (13,14),'Mudança nas identidades a conciliar')
    check(all(normalizar(texto(r,68,61))!=normalizar(nome) or i==pid for i,r in p.items()),'Perfil completo já existente')
    (perfil,)=[r for r in ler(CSV) if r['newlife_id']=='704290' and r['club_id']=='111165'
               and r['birth_date']=='1999-07-08' and r['Registered Position']=='CB']
    check(not any(r['source_hash']==perfil['_source_hash'] and r['action']=='NAO_IMPORTAR' for r in ler(DECISOES)),
          'Recusa editorial do perfil')
    sys.path.insert(0,str(PROJECT/'framework'))
    from editor_modules import EditorModules
    loader=EditorModules(candidata/'FL26 Mod Studio/FL26ModStudio.exe');sys.meta_path.insert(0,loader)
    try: import playeredit
    finally: sys.meta_path.remove(loader)
    base=p[254091]; jogador=bytearray(base)
    dados={k:v for k,v in perfil.items() if k in playeredit.FIELDS and v}
    dados.update({'Registered Position':'CB','Age':'27'})
    for k,v in dados.items(): playeredit.setf(jogador,k,playeredit.parse(k,v))
    playeredit.natural(jogador,base,dados)
    struct.pack_into('<I',jogador,8,pid)
    for off in (68,129,190,251):fixed(jogador,off,61,nome.encode())
    previos=[r for r in campo if u32(r,4)!=pid]
    check(len(previos)==13,'Plantel de referência alterado')
    ordem=len(previos)
    camisas={(u32(r,12)&127)+1 for r in previos}
    camisa=next(v for v in range(1,100) if v not in camisas)
    vinculo=struct.pack('<IIII',aid,pid,CLUBE,(ordem<<10)|(camisa-1))
    with TemporaryDirectory(dir=PROJECT/'.work') as tmp:
        pasta=Path(tmp)
        for tab,registros,k,row in [('Player',p,pid,bytes(jogador)),('PlayerAssignment',a,aid,vinculo)]:
            if k in registros:
                check(registros[k]==row,'Colisão em '+tab)
            else:
                escrever_bin(db,pasta,tab,registros,[row])
                prova=index(pasta/(tab+'.bin'),tab)
                check(len(prova)==len(registros)+1 and prova[k]==row and all(prova[i]==v for i,v in registros.items()),'Releitura divergente')
        novos={db/arq.name:arq.read_bytes() for arq in pasta.glob('*.bin')}
        mundo=candidata/'SiderAddons/livecpk/_FL26Brasil/fl26world.txt'
        modulo=candidata/'SiderAddons/modules/fl26world.txt'
        antes=mundo.read_bytes()
        check(antes==modulo.read_bytes(),'Receitas divergentes')
        total=len(p)+int(pid not in p)
        receita,n=re.subn(rb'(?m)^(game fl27 teams=\d+ players=)(\d+)(?=\r?$)',
                          lambda m:m[1]+str(max(int(m[2]),total)).encode(),antes)
        check(n==1,'Cabeçalho da carreira ausente')
        novos.update(dict.fromkeys((mundo,modulo),receita))
        gravar(novos,{arq:arq.read_bytes() for arq in novos})
    p=index(db/'Player.bin','Player')
    a=index(db/'PlayerAssignment.bin','PlayerAssignment')
    inscritos={normalizar(texto(p[u32(r,4)],68,61)):u32(r,4) for r in a.values() if u32(r,8)==CLUBE}
    check(len(inscritos)==14 and len([r for r in a.values() if u32(r,4)==pid])==1 and
          not set(map(normalizar,DISPENSAS))&inscritos.keys(),'Conferência final do Escobar divergente')
    itens=[]
    for n in TITULARES+SUPLENTES:
        i=inscritos.get(normalizar(nome if n=='Matías Rodríguez' else n))
        item={'nome':n,'titular':n in TITULARES,'player_id_no_escobar':i}
        if n in PENDENCIAS:
            slug,criterio,*fontes=PENDENCIAS[n]
            item.update(criterio=criterio,fontes=['https://www.soloascenso.com.ar/perfil/'+slug,*fontes])
        itens.append(item)
    check(sum(bool(i['player_id_no_escobar']) for i in itens)==7,'Conciliação inesperada')
    rel={'team_id':CLUBE,'jogo':'2026-09-19','corte':'2026-11-27','sumula':JOGO,'atletas_usados':itens,
         'dispensas':DISPENSAS,'fonte_dispensas':BAIXAS,'dispensados_inscritos':0,'plantel_apos':14,
         'inclusao':{'nome':nome,'pid':pid,'newlife_id':704290,'atributos':len(dados),'camisa_provisoria':camisa,
         'nascimento':'1999-07-08','fonte_identidade':'https://atleticoescobar.com.ar/list/player-list/',
         'fonte_biografia':'https://www.soloascenso.com.ar/perfil/matias-rodriguez/8657',
         'homonimo_all_boys':'https://www.soloascenso.com.ar/perfil/matias-rodriguez/8055',
         'abertura':'Continuidade projetada da última inscrição conhecida. Revalidar contratos e retornos na ordem 4.'}}
    recibo.write_text(json.dumps(rel,ensure_ascii=False,indent=2)+'\n','utf8')
    return len(inscritos),len(itens),len(PENDENCIAS)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('candidata',type=Path)
    print(aplicar(parser.parse_args().candidata.resolve(strict=True)))
