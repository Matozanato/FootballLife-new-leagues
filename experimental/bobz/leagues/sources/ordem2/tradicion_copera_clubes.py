"""Concilia os 23 clubes e completa as vagas de elenco identificadas na pesquisa."""
import argparse
from pathlib import Path

from cadastros_piramides import montar_cadastros
from tradicion_copera import EDICAO

CIDADES={
    'Dos de Mayo':'Cajabamba','Inmaculada Huarcos FC':'San Vicente de Cañete',
    'León de Huánuco':'Huánuco','San Martín Occidente':'Paita','Bagua FC':'Bagua','Chosica FC':'Chosica',
    'Sport Áncash':'Huaraz','UNMSM':'Lima','Social Venus':'Huacho','Diablos Rojos':'Huancavelica',
    'Deportivo Maristas':'Huacho','Miguel Grau':'Abancay','UNISPA':'Espinar','Coronel Bolognesi':'Tacna',
    'Atlético Huracán':'Moquegua','Sportivo Huracán':'Arequipa','Alfredo Salinas':'Espinar',
    'Regatas Lima':'San Isidro','Deportivo Municipal':'Lima','Municipal de Chacos':'San Rafael',
    'Colegio Comercio':'Pucallpa','José Gálvez FBC':'Chimbote','Barranco City':'Barranco',
}
EXISTENTES={'Atlético Huracán':79107,'Miguel Grau':79135,'Sport Áncash':79141}
IDS={t:EXISTENTES.get(t,79720+i) for i,t in enumerate(t for g in EDICAO['grupos'].values() for t in g)}
FP='https://www.futbolperuano.com/tradicion-copera/'
SQ='https://www.sqala.tv/deportes/tradicion-copera-2026?tab=tabla'
BOLO='https://diariocorreo.pe/edicion/tacna/tacna-bolo-recibe-esta-tarde-sportivo-huracan-por-torneo-tradicion-copera-noticia/'
POPULARES={
    'UNMSM':'Universidad Nacional Mayor de San Marcos',
    'UNISPA':'Unión Social de Pacopata',
    'Colegio Comercio':'Social Deportivo Colegio Comercio N.º 64',
}
ATLETAS=(
    ('Dos de Mayo',FP+'tradicion-copera-dos-de-mayo-se-refuerza-con-un-ex-universitario-607906',12,151,'Joao Villamarín'),
    ('Chosica FC',FP+'chosica-fc-el-sorpresivo-nuevo-integrante-de-tradicion-copera-en-este-2026-606345',2,151,'Jersson Vásquez'),
    ('León de Huánuco',FP+'leon-de-huanuco-se-refuerza-con-defensa-colombiano-para-tradicion-copera-607068',1,148,'Jhon Tapia'),
    ('León de Huánuco',FP+'los-jugadores-de-leon-de-huanuco-para-tradicion-copera-602080',1,151,'Jordy Santamaría|Oliver Rivera'),
    ('León de Huánuco',FP+'los-jugadores-de-leon-de-huanuco-para-tradicion-copera-602080',5,151,'Jean Lucas Leiva|Rivaldo Serna'),
    ('León de Huánuco',FP+'los-jugadores-de-leon-de-huanuco-para-tradicion-copera-602080',12,151,'Yeison Vinces'),
    ('León de Huánuco',SQ,None,151,'Kevin Anderson Mejía Epifanía'),
    ('Bagua FC',SQ,None,151,'Oliver Pérez Pajares|Robinson Jhordy Salas del Águila|Deyner Ordóñez Rivero'),
    ('Inmaculada Huarcos FC',SQ,None,151,'Gianfranco Joel Livia|Sandro Richard Montesinos Cordova'),
    ('San Martín Occidente','https://ovacion.pe/noticias/tradicion-copera/tradicion-copera-san-martin-occidente-anuncia-seis-refuerzos',
     None,151,'César Guzmán|Imanol González|Jesús Yovera|Lluen Talledo|Edgar Cruz|Isaac Alburqueque|Jesús Barco|Joe Cedrón|Roberto Cunya|Luis García|Paolo Mauricio|Bregslie López|Jean Piero Sandoval|Alfredo Zapata|Luis Fernando Celi'),
    ('UNMSM',FP+'club-deportivo-san-marcos-arma-su-plantel-para-tradicion-copera-2026-y-presenta-a-sus-primeras-13-contrataciones-607213',
     None,151,'Ángel Collantes|Walter Sáenz|José Lara|Paolo Escobedo|Franco Allain|Renzo Collantes|Juan Miguel Vega|Víctor Yáñez|Marcos Lobaton|Johan Sulca Magallanes|Marcos Esteban Araujo|Giuliano Cárdenas|Jhonatan Chamba'),
    ('Social Venus',FP+'tradicion-copera-venus-de-huacho-presento-a-sus-ocho-refuerzos-604862',
      None,151,'Willy Pretel|Fabricio Minetto|Michael Escudero|Daniel Romero|Joao Farias|Jossimar Ossio|Luis Chevez|Paul Granda'),
    ('UNISPA',FP+'unispa-presento-a-su-plantel-para-debutar-en-el-campeonato-nacional-tradicion-copera-610164',
     None,151,'Alfredo André Carrillo|Siles Martínez|Alexandro Villanueva|Edson López|Willian Navarro|Máximo Arancibia|Jeremy Salas|Alex Julián Viollaz|Edward Tafur|Edgar Pezo|Jhomel Vargas|Fabricio Medueño|Yordy Kana|César Barco|Luis Aguirre|Fabián García|Juan Mayo|Edilfonso Aquepucho|Gustavo Alencastre|Gilmar Legario|Nicolás Sáenz|Jani Atau|Jeferson Abras|Leo Loayza|Pedro Zúñiga'),
    ('Coronel Bolognesi',BOLO,0,151,'Jhonideyvi Barrera|Elliot Chipana'),
    ('Coronel Bolognesi',BOLO,1,151,'Jesús Amarillo|Joe Iparraguirre|Adriano García|Carlos Salazar|Renato Trigueros|José Calderón|César Tintaya'),
    ('Coronel Bolognesi',BOLO,5,151,'Diego Ricra|Nelson Chaparro|Alexander Llanos|Yordan Quintanilla'),
    ('Coronel Bolognesi',BOLO,5,147,'Diego Rosales'),
    ('Coronel Bolognesi',BOLO,5,148,'William Colorado'),
    ('Coronel Bolognesi',BOLO,12,151,'Christian Mayta|Wesly Barrera|Diego Mostto|Luis Campos|Juan Nina|Fabrizio Roca'),
    ('Sportivo Huracán',FP+'sportivo-huracan-confirmo-la-llegada-de-12-refuerzos-para-tradicion-copera-610597',
     0,151,'Adrián Escalante'),
    ('Sportivo Huracán',FP+'sportivo-huracan-confirmo-la-llegada-de-12-refuerzos-para-tradicion-copera-610597',
     1,151,'Dino Saldaña|Sebastián López|Eloy Quilla|Joshua Palao|Gerardo Salgado|Renzo Condori'),
    ('Sportivo Huracán',FP+'sportivo-huracan-confirmo-la-llegada-de-12-refuerzos-para-tradicion-copera-610597',
     5,151,'Marcelo Cervantes'),
    ('Sportivo Huracán',FP+'sportivo-huracan-confirmo-la-llegada-de-12-refuerzos-para-tradicion-copera-610597',
     12,151,'Sergio Ojeda|Eduardo Torres|Sebastián Santana|Diego Ocros'),
    ('Deportivo Municipal',FP+'deportivo-municipal-se-sigue-reforzando-para-el-torneo-tradicion-copera-612162',
     10,151,'José Bustamante Abad'),
    ('Municipal de Chacos','https://ahora.com.pe/deportes/municipal-de-chacos-refuerza-su-plantel',0,151,'José Lozada'),
    ('Municipal de Chacos','https://ahora.com.pe/deportes/municipal-de-chacos-refuerza-su-plantel',1,151,'Kerín López|Edinson Chávez'),
    ('Municipal de Chacos','https://ahora.com.pe/deportes/municipal-de-chacos-refuerza-su-plantel',5,151,'Josimar Vargas'),
    ('Municipal de Chacos','https://ahora.com.pe/deportes/municipal-de-chacos-refuerza-su-plantel',12,151,'Ricardo Valdez Grifa'),
    ('Colegio Comercio','https://diarioahora.pe/wp-content/uploads/2026/10/EDICION-IMPRESA-AHORA-28.10.2026.pdf',None,151,'Jordan Flores'),
    ('José Gálvez FBC',FP+'jose-galvez-suma-un-nuevo-refuerzo-para-disputar-tradicion-copera-602301',None,151,
     'Roberto Capristano|Freddy Castro De La Cruz|Daniel Azañero|Frank Muñoz|Alexander Sánchez|Miguel Barragán|Jordy Sandoval|Fabio Oré|Jair Arroyo|Marcos Camacho|Andree Cruz'),
)


def montar(candidata,saida):
    clubes=[{'id':i,'nome':POPULARES.get(t,t),'cidade':CIDADES[t]} for t,i in IDS.items() if t not in EXISTENTES]
    fontes={c['id']:{'atletas':[]} for c in clubes}
    for t,url,pos,pais,nomes in ATLETAS:
        fontes[IDS[t]]['atletas'].extend({'nome':n,'fonte':url,'posicao':pos,'pais':pais} for n in nomes.split('|'))
    fontes[IDS['Coronel Bolognesi']]['tecnico']={'nome':'Juan Carlos Nieto','fonte':BOLO}
    rel=montar_cadastros(candidata/'SiderAddons/livecpk/_FL26Brasil',candidata/'FL26 Mod Studio/FL26ModStudio.exe',
                        saida,clubes,fontes,pais=151,modelo=73564,
                        bases_atletas={c['id']:(238000+32*i,)*2 for i,c in enumerate(clubes)},
                        indices_cadastro={c['id']:2360+i for i,c in enumerate(clubes)},
                        federacao='Tradición Copera 2026/27 · LINFA/FPF',rotulo='clubes-tradicion-copera')
    return {k:rel[k] for k in ('cadastrados','reais','procedurais')}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('candidata',type=Path)
    p.add_argument('saida',type=Path)
    a=p.parse_args()
    print(montar(a.candidata.resolve(strict=True),a.saida.resolve()))
