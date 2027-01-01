"""Vincula os 48 participantes do Ascenso Nacional e preenche vagas de elenco."""
import argparse
import json
from pathlib import Path

from abertura import check
from cadastros_piramides import montar_cadastros, publicar_cadastros
from copa_equador import EDICAO as COPA

DIR=Path(__file__).resolve().parent
EDICAO=json.loads((DIR/'ascenso_ec_2026.json').read_bytes())
NOVOS=(
 ('Patria','Club Sport Patria','Samborondón'),('Pacífico','Pacífico FC','Santa Elena'),
 ('Joga Bonito Z','Joga Bonito Z','Zaruma'),('Corinthians','Corinthians FC (Los Ríos)','Los Ríos'),
 ('Grecia','Club Deportivo Grecia','Chone'),('Señor Montúfar','Internacional de Quito','Quito'),
 ('Santa Fe','Santa Fe Sporting Club','Imbabura'),('Pelileo','Pelileo Sporting Club','Pelileo'),
 ('Firesystem','Firesystem FC','Cotopaxi'),('11 de Mayo','11 de Mayo FC','Manta'),
 ('Milagro','Milagro FC','Milagro'),('Politécnico','Politécnico de Manabí','Manabí'),
 ('Patria de Buena Fe','Club Patria de Buena Fe','Buena Fe'),('Cobras','Cobras Peninsulares FC','Santa Elena'),
 ('Ciudad de Yantzaza','Ciudad de Yantzaza FC','Yantzaza'),('Búhos ULVR','Búhos ULVR FC','Guayaquil'),
 ('San Pedro del Pongo','San Pedro del Pongo','Azuay'),('La Castellana','La Castellana FC','Loja'),
 ('Luz Valdivia','Luz Valdivia FC','Santa Elena'),('Aviced','Aviced FC','Cuenca'),
 ('Santa Ana','Palmeiras de Junín (Santa Ana)','Manabí'),('Liga de Cuenca','Liga Deportiva de Cuenca','Cuenca'),
 ('La Troncal','La Troncal FC','La Troncal'),('Alianza','Club Deportivo Alianza (Chimborazo)','Chimborazo'),
 ('Sagrado Corazón','Sagrado Corazón FC','Esmeraldas'),('Imbabura','Imbabura Sporting Club','Atuntaqui'),
 ('Real Puerto Quito','Real Puerto Quito','Puerto Quito'),('San Luis del Valle','San Luis del Valle','Cotopaxi'),
 ('Mineros','Mineros Sporting Club','Bolívar'),('Espoli','CD Espoli','Quito'),
 ('Colorados','Colorados Sporting Club','Santo Domingo'),('Atenas','Atenas FC (Azuay)','Cuenca'),
 ('Ciudad Canela','Ciudad Canela','Pastaza'),('Vicentino Dragons','Vicentino Dragons SC','Morona Santiago'),
)
IDS={g:t for g,t in COPA['ids'].items() if t>=79500}
IDS.update({sigla:79530+i for i,(sigla,_,_) in enumerate(NOVOS)})

PATRIA='https://www.eldiario.ec/centro/siete-goles-y-un-cierre-dramatico-marcaron-la-derrota-de-11-de-mayo-en-samborondon-14112026/'
MANABI='https://eldiario.ec/lamarea/el-club-11-de-mayo-visita-a-daquilema-en-riobamba-en-busca-del-pase-al-cuadrangular-final-de-la-segunda-categoria-06112026/'
MILAGRO='https://eldiario.ec/lamarea/tres-clubes-de-manabi-debutan-este-sabado-en-la-fase-nacional-de-segunda-categoria-07082026/'
IMBABURA='https://es.wikipedia.org/wiki/Imbabura_Sporting_Club#Plantilla_2026'
ATLETAS={
 'Patria':[(PATRIA,[(12,'José Enrique Cruz Hidalgo'),(None,'Josué Arámbulu'),(None,'Víctor Corozo'),(None,'Liam Viteri')])],
 '11 de Mayo':[(MANABI,[(12,'Jordano Zambrano')]),(MILAGRO,[(1,'Juan Realpe'),(1,'Luis Caicedo'),
               (5,'Danny Cabezas'),(5,'Nayer Caicedo'),(12,'Gianni Cagua'),(12,'Michael Valencia')])],
 'Milagro':[(MILAGRO,[(None,x) for x in ('Carlos Mayorga','Carlos Chuchuca','Alexis Mora','José Luis Rivera',
                  'Nixon Borbor','Cristhian Rodríguez','Deivi Lanchingre','Jeremy Elaje','Thiago Macías','Christopher Zúñiga')])],
 'Politécnico':[(MILAGRO,[(2,'César Vélez'),(1,'Said Macías'),(5,'Víctor Bravo'),(5,'Welkin Farías'),
                 (5,'Carlos Cevallos'),(12,'Leonardo Nazareno')])],
 'Santa Ana':[(MILAGRO,[(3,'Pedro Pablo Perlaza'),(None,'Andrés Ramírez'),(None,'David Carcelén')])],
 'Imbabura':[(IMBABURA,[(0,'Edisson Recalde'),(0,'Patrik Minda'),(1,'Edilson Cabeza'),(1,'Alexander Medina'),
             (1,'Alexander Minda'),(1,'José Corozo'),(5,'Mateo Cevallos'),(4,'Ronnie Caicedo'),(5,'Danny Burbano'),
             (5,'Roni Chávez'),(5,'Cristhian Benalcazar'),(5,'Julián Yar'),(5,'Stiven Gómez'),(5,'Juan Alcívar'),
             (5,'Andre Espinoza'),(5,'Jerson Guisamano'),(12,'Kevin Jiménez'),(12,'Jean Lugo'),(12,'Jhonny Castillo')])],
}


def montar(candidata,saida):
    campo={t for g in EDICAO['grupos'] for t in g['campo']}
    check(len(campo)==48 and campo<=IDS.keys(),'Lista dos classificados ao Ascenso divergente')
    clubes=[{'id':IDS[t],'nome':n,'nome_pes':n,'cidade':c} for t,n,c in NOVOS]
    planteles={IDS[t]:{'atletas':[{'nome':nome,'posicao':pos,'fonte':url}
                                for url,homens in ATLETAS.get(t,[]) for pos,nome in homens]}
               for t,_,_ in NOVOS}
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    editor=candidata/'FL26 Mod Studio/FL26ModStudio.exe'
    rel=montar_cadastros(mundo,editor,saida,clubes,planteles,pais=149,modelo=73493,
                    bases_atletas={c['id']:(220000+32*i,220000+32*i) for i,c in enumerate(clubes)},
                    indices_cadastro={c['id']:2200+i for i,c in enumerate(clubes)},
                    federacao='FEF',rotulo='clubes-ascenso-ecuador')
    return {k:rel[k] for k in ('cadastrados','reais','procedurais')}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('candidata','saida'):p.add_argument(n,type=Path)
    p.add_argument('--publicar',action='store_true')
    a=p.parse_args();c=a.candidata.resolve(strict=True);s=a.saida.resolve()
    print(publicar_cadastros(c,s) if a.publicar else montar(c,s))
