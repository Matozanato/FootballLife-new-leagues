"""Confere os elencos preenchidos e a tag procedural nos BINs instalados."""
import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path

from abertura import check, index, table_dir, u32
from bezinha.montar import bits, texto
from procedurais import TAG


def verificar(candidata):
    db=table_dir(candidata/'SiderAddons/livecpk/_FL26Brasil')
    conf=candidata/'Conferencia/ordem2'
    jogadores=index(db/'Player.bin','Player')
    vinculos=defaultdict(list)
    for row in index(db/'PlayerAssignment.bin','PlayerAssignment').values():
        vinculos[u32(row,8)].append(u32(row,4))
    total={}
    acumulados=set()
    for grupo,arq,cadastro in (
        ('Regional argentino',conf/'planteles-regional.csv',conf/'cadastros-planteles-regional.json'),
        ('OFI',conf/'planteles-ofi.csv',conf/'cadastros-ofi.json'),
        ('Simón Bolívar',conf.parent/'simon-bolivar.csv',conf.parent/'cadastros-simon-bolivar.json'),
        ('Liga2',conf/'clubes-liga2.csv',conf/'cadastros-clubes-liga2.json'),
        ('Primera C argentina',conf/'clubes-primera-c.csv',conf/'cadastros-clubes-primera-c.json'),
        ('Primera C paraguaia',conf/'clubes-primera-c-apf.csv',conf/'cadastros-clubes-primera-c-apf.json'),
        ('UFI Copa Paraguay',conf/'clubes-ufi-copa-paraguai.csv',conf/'cadastros-clubes-ufi-copa-paraguai.json'),
        ('Liga3',conf/'clubes-liga3.csv',conf/'cadastros-clubes-liga3.json'),
        ('Copa Perú',conf/'clubes-copa-peru.csv',conf/'cadastros-clubes-copa-peru.json'),
        ('ANFA Chile',conf/'clubes-chile-anfa.csv',conf/'cadastros-chile-anfa.json'),
        ('AUF',conf/'clubes-uruguai-auf.csv',conf/'cadastros-uruguai-auf.json'),
        ('Copa Ecuador',conf/'clubes-copa-ecuador.csv',conf/'cadastros-clubes-copa-ecuador.json'),
        ('Ascenso Nacional do Equador',conf/'clubes-ascenso-ecuador.csv',conf/'cadastros-clubes-ascenso-ecuador.json'),
        ('Nacional B da UFI',conf/'clubes-nacional-b.csv',conf/'cadastros-clubes-nacional-b.json'),
        ('Promocional Amateur',conf/'clubes-promocional.csv',conf/'cadastros-clubes-promocional.json'),
        ('Tradición Copera',conf/'clubes-tradicion-copera.csv',conf/'cadastros-clubes-tradicion-copera.json'),
        ('Departamentais da Copa Perú',conf/'clubes-copa-peru-locais.csv',conf/'cadastros-clubes-copa-peru-locais.json'),
        ('Moquegua, Madre de Dios e Callao',conf/'clubes-copa-peru-tabelas.csv',conf/'cadastros-clubes-copa-peru-tabelas.json'),
        ('La Libertad e San Martín',conf/'clubes-copa-peru-grupos.csv',conf/'cadastros-clubes-copa-peru-grupos.json'),
        ('Amazonas',conf/'clubes-copa-peru-fase3.csv',conf/'cadastros-clubes-copa-peru-fase3.json'),
        ('Ica',conf/'clubes-copa-peru-ica.csv',conf/'cadastros-clubes-copa-peru-ica.json'),
        ('Pasco e Ucayali',conf/'clubes-copa-peru-ligas-finais.csv',conf/'cadastros-clubes-copa-peru-ligas-finais.json'),
        ('Arequipa e Apurímac',conf/'clubes-copa-peru-quadrangulares.csv',
         conf/'cadastros-clubes-copa-peru-quadrangulares.json'),
        ('Áncash',conf/'clubes-copa-peru-ancash.csv',conf/'cadastros-clubes-copa-peru-ancash.json'),
        ('Huancavelica',conf/'clubes-copa-peru-huancavelica.csv',conf/'cadastros-clubes-copa-peru-huancavelica.json'),
        ('Tumbes',conf/'clubes-copa-peru-tumbes.csv',conf/'cadastros-clubes-copa-peru-tumbes.json'),
        ('Cajamarca',conf/'clubes-copa-peru-cajamarca.csv',conf/'cadastros-clubes-copa-peru-cajamarca.json'),
        ('Huánuco',conf/'clubes-copa-peru-huanuco.csv',conf/'cadastros-clubes-copa-peru-huanuco.json'),
        ('Bongará',conf/'clubes-copa-peru-bongara.csv',conf/'cadastros-clubes-copa-peru-bongara.json'),
        ('Bongará e Chachapoyas',conf/'clubes-copa-peru-amazonas-local.csv',
         conf/'cadastros-clubes-copa-peru-amazonas-local.json'),
        ('Cusco',conf/'clubes-copa-peru-cusco.csv',conf/'cadastros-clubes-copa-peru-cusco.json'),
        ('Piura',conf/'clubes-copa-peru-piura.csv',conf/'cadastros-clubes-copa-peru-piura.json'),
        ('Loreto',conf/'clubes-copa-peru-loreto.csv',conf/'cadastros-clubes-copa-peru-loreto.json'),
        ('Lima',conf/'clubes-copa-peru-lima.csv',conf/'cadastros-clubes-copa-peru-lima.json'),
        ('Junín',conf/'clubes-copa-peru-junin.csv',conf/'cadastros-clubes-copa-peru-junin.json'),
        ('Puno',conf/'clubes-copa-peru-puno.csv',conf/'cadastros-clubes-copa-peru-puno.json'),
        ('Bagua',conf/'clubes-copa-peru-bagua.csv',conf/'cadastros-clubes-copa-peru-bagua.json'),
        ('Jazán',conf/'clubes-copa-peru-jazan.csv',conf/'cadastros-clubes-copa-peru-jazan.json'),
        ('San Nicolás',conf/'clubes-copa-peru-san-nicolas.csv',conf/'cadastros-clubes-copa-peru-san-nicolas.json'),
        ('Copallín',conf/'clubes-copa-peru-copallin.csv',conf/'cadastros-clubes-copa-peru-copallin.json'),
        ('Florida',conf/'clubes-copa-peru-florida.csv',conf/'cadastros-clubes-copa-peru-florida.json'),
        ('Lambayeque',conf/'clubes-copa-peru-lambayeque.csv',conf/'cadastros-clubes-copa-peru-lambayeque.json'),
        ('Florida e Lambayeque',conf/'clubes-copa-peru-florida-lambayeque.csv',
         conf/'cadastros-clubes-copa-peru-florida-lambayeque.json'),
        ('Huambo',conf/'clubes-copa-peru-huambo.csv',conf/'cadastros-clubes-copa-peru-huambo.json'),
        ('Clubes das seleções OFI',conf/'clubes-selecoes-ofi.csv',conf/'cadastros-clubes-selecoes-ofi.json'),
        ('Clubes das seleções UFI',conf/'clubes-selecoes-ufi.csv',conf/'cadastros-clubes-selecoes-ufi.json'),
        ('Complemento UFI',conf/'clubes-selecoes-ufi-complemento.csv',conf/'cadastros-clubes-selecoes-ufi-complemento.json'),
        ('Nasca e Acarí',conf/'clubes-copa-peru-nasca.csv',conf/'cadastros-clubes-copa-peru-nasca.json'),
        ('Utcubamba',conf/'clubes-copa-peru-utcubamba.csv',conf/'cadastros-clubes-copa-peru-utcubamba.json'),
        ('Lámud',conf/'clubes-copa-peru-lamud.csv',conf/'cadastros-clubes-copa-peru-lamud.json'),
        ('Huánuco provincial',conf/'clubes-copa-peru-huanuco-provincial.csv',
         conf/'cadastros-clubes-copa-peru-huanuco-provincial.json'),
        ('Pacasmayo provincial',conf/'clubes-copa-peru-pacasmayo.csv',conf/'cadastros-clubes-copa-peru-pacasmayo.json'),
        ('Arequipa provincial',conf/'clubes-copa-peru-arequipa-provincial.csv',
         conf/'cadastros-clubes-copa-peru-arequipa-provincial.json'),
    ):
        if grupo not in ('Regional argentino','OFI','Simón Bolívar') and not cadastro.exists():
            continue
        recibo=json.loads(cadastro.read_bytes())
        with arq.open(encoding='utf-8-sig',newline='') as f:
            linhas=list(csv.DictReader(f,delimiter=';'))
        esperado=defaultdict(dict)
        for l in linhas:
            esperado[int(l['team_id'])][int(l['player_id'])]=l['nome']
        n=0
        for tid,campo in esperado.items():
            tamanho=recibo.get('tamanhos',{}).get(str(tid),23)
            check(23<=tamanho<=45 and len(campo)==len(vinculos[tid])==tamanho and set(campo)==set(vinculos[tid]),
                  f'{grupo}: vínculo do clube {tid} diverge da ficha')
            check(not acumulados&campo.keys(),f'{grupo}: perfil duplicado no clube {tid}')
            acumulados.update(campo)
            check(sum(bits(jogadores[i],434,4)==0 for i in campo)>=2,f'{tid}: faltam goleiros')
            for pid,publicado in campo.items():
                nomes=[texto(jogadores[pid],off,61) for off in (68,129,190,251)]
                if publicado.endswith(TAG):
                    check(nomes==[publicado]*4,f'{pid}: nome procedural sem a tag em todos os campos')
                    n+=1
                else:
                    check(not any(TAG in nome for nome in nomes),f'{pid}: nome identificado marcado como procedural')
        check(len(esperado)==recibo['cadastrados'] and n==recibo['procedurais'] and
              len(linhas)-n==recibo['reais'],f'Total em banco diverge do recibo de {grupo}')
        total[grupo]={'clubes':len(esperado),'identificados':len(linhas)-n,'procedurais':n}
    return total


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('candidata',type=Path)
    a=p.parse_args()
    print(json.dumps(verificar(a.candidata.resolve(strict=True)),ensure_ascii=False,indent=2))
