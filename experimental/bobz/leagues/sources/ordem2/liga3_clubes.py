"""Concilia os elencos de referência da Liga3 com o banco da candidata."""
import argparse
from collections import defaultdict
from pathlib import Path

from abertura import check
from cadastros_piramides import montar_cadastros, publicar_cadastros
from liga3 import EDICAO

IDS={nome:79000+i for i,nome in enumerate(EDICAO['clubes'])}
NOTICIAS='https://www.futbolperuano.com/liga-3/noticias/'
FONTES=(
    ('Alianza Lima B','https://clubalianzalima.com.pe/equipo-liga-3/',0,
     'Fabrizio Vargas|Fabrisio Mesías'),
    ('Alianza Lima B','https://clubalianzalima.com.pe/equipo-liga-3/',1,
     'Rait Alarcon|Mateo Arakaki|Jussepi García|Jhoao Velasquez|Jefferson Muñoz|Yosimar Gómez|Giordan Gallardo|Alex Rojas'),
    ('Alianza Lima B','https://clubalianzalima.com.pe/equipo-liga-3/',5,
     'Piero Cari|Zait Gonzáles|Juan Velasco|Braidy Paz|Mathias Muñoz|Adriano Neciosup|Thiago Bocanegra|Mateo Aramburú'),
    ('Alianza Lima B','https://clubalianzalima.com.pe/equipo-liga-3/',12,
     'Matias Panduro|Geray Motta|Sebastian Ortega|Brando Paladines|Paolo Arroyo|Stefano Olaya|Carlos Alvarado'),
    ('Universitario B','universitario-vs-amazon-callao-en-vivo-por-la-liga-3-600290',0,
     'Edison Gutiérrez'),
    ('Universitario B','universitario-vs-amazon-callao-en-vivo-por-la-liga-3-600290',None,
     'Holsen Cubas|Brayan Rivera|Joaquín Verde|Junior Díaz|Robinho Ormeño|Diogo Vásquez|Fabián Cabanillas|Adrián Cáceres|Gonzalo Álvarez|Nicolás Rengifo|Carlos Espinal|Etienne Beuzeville|Sandro Cometivos|Diego Medina|Stevan Silva|Eystin Córdova|Tony Neumann|Jarek Elías|Kayro Bravo'),
    ('Amazon Callao FC','universitario-vs-amazon-callao-en-vivo-por-la-liga-3-600290',None,
     'Edy Zúñiga|Julio Hoyos|Hugo Melgar|Jhordan López|Fernando Melgar|Jorge León|Sebastián Aquino|Snayder Laines|Ismael Galdano|Ariel Santoyo|Saúl Reyes|Germánn Antúnez|Alexander Guadalupe|Polo Castillo|Junior Chávez|Renzo Zubiate|Alessandro Sánchez|Leiton Trujillo|Jossimar Galarza|Raí Salem'),
    ('Deportivo Lute','deportivo-lute-presento-su-plantel-para-disputar-la-liga-3-585350',None,
     'Whilder Torres|Moisés Cayao|David Perleche|Alessandro Bustamante|José Villalobos|Fernando Chapoñán|Cristofer Acuña|Isaías Gonzales|Iván Huamán|Alex Lisboa|William Huancas|Matteo Vázquez|Jeremy Alama|Edu Taboada|Heli García|Luis Plaza|Renzo Paredes|Lautaro Carreras|Sebastián Arana|Sebastián Yerrén|Ángel Gonzales|Víctor Albújar|Belkin Márquez|Jack Guarnizo|Cristian Irigoin|Josué Torres'),
    ('AD Tahuishco','ad-tahuishco-confirmo-11-refuerzos-para-afrontar-la-liga-3-2026-558440',0,'Gianler Herrera'),
    ('AD Tahuishco','ad-tahuishco-confirmo-11-refuerzos-para-afrontar-la-liga-3-2026-558440',1,
     'Ludwin Díaz|Máximo Mondragón|Alex Rojas|Aldair Bravo'),
    ('AD Tahuishco','ad-tahuishco-confirmo-11-refuerzos-para-afrontar-la-liga-3-2026-558440',5,
     'Ciro Lozano|Reiser Herrera|Jhan Pool Bocanegra|Celso Rojas|Carlos Ticlla|Jack Huamán'),
    ('AD Tahuishco','ad-tahuishco-confirmo-11-refuerzos-para-afrontar-la-liga-3-2026-558440',12,
     'Gardhel Sinti|Patrik Curitima|Óscar Rubio|Sebastián Peña'),
    ('Ecosem Pasco','ecosem-pasco-presenta-a-sus-25-refuerzos-para-disputar-la-liga-3-585325',None,
     'Anderson Díaz|Yorki Poquioma|Erick Castro|Jesús Arroyo|Enrique Heros|Aaron Cubas|Enrique Landa|Jefferson Gutiérrez|Charly Cordova|Dayan Farfan|Manuel Contreras|Alexis Núñez|Paul Maravi|Aldair Aguirre|Luizhino Chamorro|Brayan Ríos|Jefferson Palma|Adriano Zuñiga|Branly Vicente|Steven Ramos|Rolando Arrasco|Brath Castillo|Irvin Díaz|Romario Cayetano|Junior Baca'),
    ('Ecosem Pasco','ecosem-pasco-oficializo-a-su-nuevo-entrenador-para-la-liga-3-579094',0,'Roberto Peña'),
    ('Juventud Cautivo','juventud-cautivo-asegura-mas-refuerzos-para-la-liga-3-580678',None,
     'Vicente Temoche|Cristian Valverde|Samir Suárez|Diego Mesones|Bryan Rivas'),
    ('Deportivo Ucrania','liga-3-deportivo-ucrania-inicia-su-pretemporada-con-cinco-nuevos-refuerzos-para-el-2026-568632',0,'Víctor Ulloa'),
    ('Deportivo Ucrania','liga-3-deportivo-ucrania-inicia-su-pretemporada-con-cinco-nuevos-refuerzos-para-el-2026-568632',1,
     'Jeimy Ruíz|Diego Encinas|Miguel Isuiza|Neyver Ordóñez'),
    ('Deportivo Ucrania','liga-3-deportivo-ucrania-inicia-su-pretemporada-con-cinco-nuevos-refuerzos-para-el-2026-568632',5,
     'Jhorlly Guevera|Frank Aivar|Alexander Vásquez|Vieri Pérez'),
    ('Deportivo Ucrania','liga-3-deportivo-ucrania-inicia-su-pretemporada-con-cinco-nuevos-refuerzos-para-el-2026-568632',12,
     'Hans Peralta|Bryan Rojas|Neil Torres'),
    ('Juan Aurich','juan-aurich-se-rearma-con-todo-para-la-liga-3-582688',0,'Fabriccio Butrón'),
    ('Juan Aurich','juan-aurich-se-rearma-con-todo-para-la-liga-3-582688',1,'Roberto Céspedes|Jeremy Salas|Alexis Bazul'),
    ('Juan Aurich','juan-aurich-se-rearma-con-todo-para-la-liga-3-582688',12,'Jair Córdoba'),
    ('Juan Aurich','juan-aurich-oficializa-dos-nuevos-refuerzos-para-la-liga-3-592059',5,'Alfredo Rojas'),
    ('Juan Aurich','juan-aurich-suma-dos-nuevos-refuerzos-para-la-liga-3-597212',5,'André Agreda'),
    ('Juan Aurich','juan-aurich-suma-dos-nuevos-refuerzos-para-la-liga-3-597212',10,'Carlos Saavedra'),
    ('Unión Huaral','liga-3-union-huaral-sorprende-al-fichar-jugador-con-pasado-en-la-kings-league-568440',1,
     'Ramón Rengifo|Christian Sánchez'),
    ('Unión Huaral','liga-3-union-huaral-sorprende-al-fichar-jugador-con-pasado-en-la-kings-league-568440',5,'Josepmin Ballón'),
    ('Unión Huaral','liga-3-union-huaral-sorprende-al-fichar-jugador-con-pasado-en-la-kings-league-568440',10,'Carlos Bellota'),
    ('Juventud Huracán','juventud-huracan-continua-asegurando-a-sus-figuras-para-la-liga-3-2026-574623',5,
     'Camilo Ostos|Mauricio Tarazona|Paolo Salaverry'),
    ('Def. José María Arguedas','jose-maria-arguedas-anuncia-cinco-nuevos-refuerzos-para-la-liga-3-2026-557614',3,'José Huaripata'),
    ('Def. José María Arguedas','jose-maria-arguedas-anuncia-cinco-nuevos-refuerzos-para-la-liga-3-2026-557614',2,'Andrés Vilela'),
    ('Nacional FBC','nacional-fbc-ficha-a-experimentado-volante-con-pasado-en-liga-1-573493',5,'Hoover Crespo'),
    ('Deportivo Coopsol','https://www.deportivocoopsol.com/',12,'Duván Riascos'),
    ('Pacífico FC SMP','universitario-vs-amazon-callao-en-vivo-por-la-liga-3-600290',None,
     'Robert Arteaga|Émerson Alvarado|Jesús Chávez'),
)


def montar(candidata,saida):
    nomes=defaultdict(list)
    proprietarios=defaultdict(set)
    for clube,link,pos,lista in FONTES:
        url=link if link.startswith('https:') else NOTICIAS+link
        for nome in lista.split('|'):
            nomes[clube].append({'nome':nome,'fonte':url,'posicao':pos})
            proprietarios[nome].add(clube)
    # Vínculos incompatíveis entre duas fontes da edição aguardam documento.
    clubes=[{'id':tid,'nome':n,'cidade':EDICAO['clubes'][n][0]} for n,tid in IDS.items()]
    fontes={tid:{'atletas':[p for p in nomes[n] if len(proprietarios[p['nome']])==1]} for n,tid in IDS.items()}
    bases={tid:(226000+(tid-79000)*32,)*2 for tid in IDS.values()}
    indices={tid:1530+tid-79000 for tid in IDS.values()}
    mundo=candidata/'SiderAddons/livecpk/_FL26Brasil'
    rel=montar_cadastros(mundo,candidata/'FL26 Mod Studio/FL26ModStudio.exe',saida,clubes,fontes,
                        pais=151,modelo=73564,bases_atletas=bases,indices_cadastro=indices,
                        federacao='Liga3 2026 · LINFA/FPF',rotulo='clubes-liga3')
    check(rel['reais']+rel['procedurais']==851,'Inscrições da Liga3 incompletas')
    return {k:rel[k] for k in ('cadastrados','reais','procedurais')}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('candidata',type=Path)
    p.add_argument('saida',type=Path)
    p.add_argument('--publicar',action='store_true')
    a=p.parse_args()
    c=a.candidata.resolve(strict=True)
    print(publicar_cadastros(c,a.saida) if a.publicar else montar(c,a.saida))
