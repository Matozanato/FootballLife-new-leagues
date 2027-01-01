"""Prepara os elencos de Tacna e Ayacucho em um banco separado."""
import argparse
from ctypes import WinDLL, c_uint32, c_int, POINTER
from datetime import date
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from abertura import check, index, table_dir
from cadastros_piramides import montar_cadastros
from caliente_integrar import ZIG
from copa_peru_clubes import IDS
from copa_peru_local import CHAVES, DIN, LOC, NAT, PROVINCIAS, SOC, TOT, VEN, ayacucho

LDFA='https://ldfa.pe/index.php/noticias/programas-documentos/'
BOLETINS={
    2:'868-etapa-departamental-copa-peru-2025-tarjetas-amarillas-y-rojas-2-fecha',
    3:'874-etapa-departamental-copa-peru-2026-tarjetas-amarillas-y-rojas-3-fecha',
    4:'880-etapa-departamental-copa-peru-2026-tarjetas-amarillas-y-rojas-4fecha',
    5:'885-etapa-departamental-copa-peru-2026-tarjetas-amarillas-y-rojas-5-fechacha',
    6:'893-etapa-departamental-copa-peru-2026-tarjetas-amarillas-y-rojas-6-fecha',
    7:'899-etapa-departamental-copa-peru-2026-tarjetas-anarillas-y-rojas-7-fecha',
    8:'906-etapa-departamental-copa-peru-2026-tarjetas-amarillas-y-rojas-8-fecha',
}
ATLETAS={
    1:{3:'Franklin Victor Loayza Salazar|Carlos Enrique Cardenas Najarro|Roel Galindo Taipe',
       5:'Ever Eli Lozano Rafaele|Jhon Elvis Pillaca Huallanca|Wilmer Jesús Vilca Llactahuaman'},
    2:{2:'Jhon Edison Vargas Oré',3:'Ricardo Aldair Alburqueque Cuadros|Max Edison Quispe Poma'},
    3:{6:'Leonardo Perez Peralta|Yermi Arone Huicho|Jhovany Figueroa Bohorquez|Franks Ccahuin Yanasupo',
       7:'Royer Quispe Meneses',8:'Jhon Beker Hilario Rosas|Roy Frank Tello Huanaco'},
    4:{2:'Russvel Jair Quispe Saavedra|Erick Pablo Perez Contreras',
       3:'Saul Jhosmel Mauricio Contreras|Aldo Brayan Allcca Vera|Jhon Antony Choque Cosiatado|Jean Pierre Mario Guzman Martinez',
       4:'Fabian Pinillos Cuadros'},
    6:{2:'Lucio Alberto Torres Congachi',3:'Cristian Jhon Obregon Barrios|Renzo Junior Cordero Cconislla',
       4:'Gian Franco Camargo Ñahuis',6:'Ulises Moises Palomino Cayo|Ely Fran Prado Oré|Diego Fernandez Quispe'},
    7:{2:'Yerson Tenorio Berrocal|Donee Ivan Prado Vizcarra',3:'Miguel Angel Campos De La Cruz',
       4:'Linder De La Cruz Alarcon'},
    8:{2:'Keder Baez Pozo',3:'Luis Enrique Rivas Salazar|John Claudio Mamani Sanchez|Edson Aldair Lopez Rubina|'
       'Jhoneby Jeyson Orosco Vargas|Alfredo Andre Carrillo Reggiardo',5:'Luis Enrique Campos Mendiola|Gustavo Fernando Ramos Laguna',
       7:'Marco Antonio Muñoz Medrano|Henry Dyvis Marcañaupa Ñahui|Hugo Luis Rodrigo Ramos Joyo',
       8:'Enrique Achahuanco Monzon|Cristian David Martinez Limaco'},
    9:{2:'Adriano Daniel Gonzales Perez|Stefano Arturo Chavez Camacho|Juan Angel Olarte Pumahuallcca|'
       'Wilmer Pariona Quispe|Grove Deyvi Simbron Pancorbo',3:'Pavel Diego Huamaní Barboza|Waldir Oliver Gozme Sosa',
       4:'Luis Cisneros Quispe|Darwin Rubio Fernandez|Alcides Gamboa Mendoza|Mirko Mendoza Muñoz'},
    10:{2:'Max Junior Tineo Quispe',3:'Brayan Urbano Morales|Mathias Agustin Chiroque Morales|Jon Wilder Moreno Pisco',
        4:'Jouber Huamani Alcantara',6:'Max Jheremy Soto Pozo|Cristian Edgar Rojas Contreras'},
    11:{2:'Yhimi Chancos Medina|Miguel Ander Rojas Huamán|Yeferson Calixto Alanya',
        3:'Edson Villalobos Condori|Merlys Giomar Mejía García|Edward Yupanqui Ayala',4:'Maggeber Aliaga Beltran|Ferrey Zamora Romero'},
    12:{2:'Jhimmy Rodriguez Arango|Juan Kevin Barzola Escriba',3:'Javier Paquiyauri Guillen'},
    13:{2:'Edilson Acantara Alfaro',3:'Jherald José Quispe Gómez|Andy Jonathan Barrientos Auccapuclla|'
        'Cristhian Paul Curi Rubina|Uriel Melquiades Ayala Mendoza',4:'Anthony Esteban Mantilla Garcia'},
    14:{2:'Alexis Junior Pomahuallca Escudero',3:'Franklin Oswaldo Rivera Perez|Maycol Juan de Dios Vivanco De La Paz'},
    16:{2:'Luis Ignacio Flores Hinostroza',3:'Yorman Santos Rojas Mendoza'},
    17:{2:'Alexander Diaz Sanchez|Erick Hernan Benito Cahuana|Jorge Angel Yañacc Espinoza'},
}
CIDADES=('Carhuanca','Aranhuay','Pichari','Ninabamba','Patibamba','Chilcayocc','Los Morochucos','Jesús Nazareno',
         'Luricocha','Manitea','Chuschi','Colca','Apongo','Morcolla','Andrés A. Cáceres','Pomacocha','Anco','Anco')


def configuracao_ayacucho(equipes):
    def dia(m,d):
        return (date(2026,m,d)-date(2026,1,1)).days
    fases=[dia(7,4),dia(7,11),8,*(j for i in range(1,9) for j in (i,17-i)),
           dia(7,18),dia(7,26),4,*(32768+j for j in (1,8,2,7,3,6,4,5)),
           dia(8,1),dia(8,8),2,*(32768+j for j in (1,4,2,3)),dia(8,16),0,1,32769,32770]
    return [63015,64039,2026,2,dia(6,20),18,1,4,18,*equipes,*fases]


def montar(candidata,saida):
    a=ayacucho()
    novos=[(nome,cidade,i) for i,(nome,cidade) in enumerate(zip(a['clubes'],CIDADES,strict=True),1) if nome not in IDS]
    novos.extend((nome,cidade,0) for nome,cidade in ((SOC,'Candarave'),(TOT,'Candarave'),(DIN,'Ilabaya'),(LOC,'Locumba')))
    existentes={t:IDS[t] for t in (*a['vagas_nacionais'],NAT,VEN)}
    check(len(novos)==20 and set(existentes)==set(a['vagas_nacionais'])|set(PROVINCIAS['Tacna']),
          'Os quatro classificados da nacional devem conservar o mesmo cadastro')
    times=[{'id':79840+i,'nome':n,'cidade':cidade} for i,(n,cidade,_) in enumerate(novos)]
    fontes={t['id']:{'atletas':[{'nome':atleta,'fonte':LDFA+BOLETINS[d],'posicao':None}
                                for d,lista in ATLETAS.get(i,{}).items() for atleta in lista.split('|')]}
            for t,(_,_,i) in zip(times,novos,strict=True)}
    rel=montar_cadastros(candidata/'SiderAddons/livecpk/_FL26Brasil',candidata/'FL26 Mod Studio/FL26ModStudio.exe',
                        saida,times,fontes,pais=151,modelo=73564,rotulo='clubes-copa-peru-locais',
                        bases_atletas={t['id']:(241000+32*i,)*2 for i,t in enumerate(times)},
                        indices_cadastro={t['id']:1920+i for i,t in enumerate(times)},
                        federacao='Etapas departamentais de 2026 · LINFA/FPF e LDFA')
    check(rel['reais']+rel['procedurais']==460,'Inscrição departamental incompleta')
    return {'clubes_reaproveitados':existentes,**{k:rel[k] for k in ('cadastrados','reais','procedurais')}}


def ensaiar(banco,fonte):
    a=ayacucho()
    ids={**IDS,**{t:79840+i for i,t in enumerate([t for t in a['clubes'] if t not in IDS]+[SOC,TOT,DIN,LOC])}}
    check(set(ids.values())<=index(table_dir(banco)/'Team.bin','Team').keys(),'Clubes dos mandos fora do banco')
    equipes=[ids[t] for t in a['clubes']]
    ay=[(equipes[i-1],equipes[j-1]) for i,j,*_ in a['primeira_fase']]
    rodadas={63014:[[(ids[s[leg][0]],ids[s[leg][1]]) for s in CHAVES] for leg in (0,1)],
             63015:[ay,[(y,x) for x,y in ay]]}
    controle={}
    with TemporaryDirectory(dir=banco.parent) as tmp:
        exe=Path(tmp)/'mandos.exe'
        subprocess.run([ZIG,'cc','-O2','-I',fonte,Path(__file__).with_name('prova_peru.c'),'-o',exe],check=True)
        for rid,r in rodadas.items():
            n=sum(map(len,r));v=[rid,n|768,2,n]
            v.extend(i for rodada,partidas in enumerate(r,1) for x,y in partidas for i in (rodada,x,y))
            log=subprocess.check_output([exe,str(rid)],input=' '.join(map(str,v)),text=True,encoding='utf8')
            controle[rid]={'jogos':n,'mandos':r,'leitura':log.strip()}
    # O leitor recebe as janelas das quatro chaves. Os ajustes individuais de mando ainda são da etapa local.
    cfg=configuracao_ayacucho(equipes)
    fn=WinDLL(str(fonte/'fl26brasil.dll')).fl26_swiss_brregional
    fn.argtypes=[POINTER(c_uint32),c_int];fn.restype=c_int
    check(fn((c_uint32*len(cfg))(*cfg),len(cfg))==4,'Chave de Ayacucho rejeitada pelo leitor nativo')
    return {'mandos':controle,'cfg_ayacucho':cfg,'fases_ayacucho_lidas':4}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('candidata',type=Path);p.add_argument('saida',type=Path)
    p.add_argument('--ensaiar',type=Path,metavar='FONTE')
    a=p.parse_args()
    if a.ensaiar:
        banco=a.saida.resolve(strict=True)
        r=ensaiar(banco,a.ensaiar.resolve(strict=True))
        (banco.parent/'mandos-departamentais.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n','utf8')
        print([v['leitura'] for v in r['mandos'].values()],r['fases_ayacucho_lidas'])
    else:
        print(montar(a.candidata.resolve(strict=True),a.saida))
