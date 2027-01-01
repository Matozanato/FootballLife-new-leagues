"""Reconstrói Tacna e Ayacucho e confere a entrada dos finalistas na Etapa Nacional."""
import argparse
from datetime import date
import json
from pathlib import Path

from abertura import check
from copa_peru import EDICAO, pontos, vencedor

FONTES={
    'regulamento_fpf':'https://fpf.org.pe/wp-content/uploads/2026/06/REGLAMENTO-COPA-PERU-2026.pdf',
    'provincial_primeira_rodada':'https://radiouno.pe/noticias/272006/copa-peru-dejo-goles-y-emociones-como-homenaje-a-don-enrique-puma/',
    'programacao_departamental':'https://radiolaestacion.com.pe/index.php/deportes/arranca-el-futbol-macho-listos-los-encuentros-para-la-primera-fecha-de-la-etapa-departamental-de-la-copa-peru-en-tacna',
    'final_organizador':'https://vaope.com/eventos/futbol/vendaval-de-azul-vs-asoc-virgen-de-la-natividad-en-la-gran-final-de-la-etapa-departamental-de-copa-peru-2026',
    'quadros_republicados':'https://es.wikipedia.org/wiki/Ligas_Departamentales_de_F%C3%BAtbol_del_Per%C3%BA_2026#Liga_Departamental_de_Tacna',
    'confirmacao_tacna_1':'https://www.segundaperu.org/2026/09/50-equipos-50-historias-virgen-de-la.html',
}
NAT='Virgen de la Natividad';VEN='Vendaval Azul';SOC='Social Santa Cruz'
LOC='Municipal de Locumba';DIN='Dínamo de Solabaya';TOT='Unión Totora'

PROVINCIAS={'Candarave':(SOC,TOT),'Jorge Basadre':(DIN,LOC),'Tacna':(NAT,VEN)}
CHAVES=[((VEN,DIN,0,0),(DIN,VEN,0,2)),((LOC,SOC,1,3),(SOC,LOC,1,2)),
        ((TOT,NAT,0,1),(NAT,TOT,8,1))]
QUADRANGULAR=[('2026-07-26',NAT,LOC,3,0),('2026-07-26',SOC,VEN,1,2),
              ('2026-08-01',VEN,LOC,5,1),('2026-08-01',SOC,NAT,1,2),('2026-08-09',NAT,VEN,1,1)]


def distrital(ordem, lima=False):
    check(2<=len(ordem)<=(20 if lima else 16) and len(set(ordem))==len(ordem),'Quadro distrital inválido')
    return ordem[:2 if len(ordem)>=6 else 1],ordem[-2:]


def classificar(campo, jogos, pendente):
    check(len(set(campo))==4,'Quadrangular precisa de quatro clubes distintos')
    tabela={t:[0,0,0,0] for t in campo}
    vistos=set()
    for dia,a,b,x,y in jogos:
        check(date(2026,6,21)<=date.fromisoformat(dia)<=date(2026,8,23) and a in tabela and b in tabela
              and a!=b and min(x,y)>=0 and frozenset((a,b)) not in vistos,'Partida departamental inválida')
        vistos.add(frozenset((a,b)))
        for c,m,n in ((a,x,y),(b,y,x)):
            p=tabela[c];p[0]+=pontos(m,n);p[1]+=m-n;p[2]+=m;p[3]+=1
    falta={frozenset((a,b)) for i,a in enumerate(campo) for b in campo[i+1:]}-vistos
    check(falta=={frozenset(pendente)},'A única partida faltante deve ser a registrada como não programada')
    rank=sorted(tabela,key=lambda t:tabela[t][:3],reverse=True)
    check(tabela[rank[1]][0]>max(tabela[t][0]+(3 if t in pendente else 0) for t in rank[2:]),
          'Partida ausente pode decidir a vaga')
    return rank,tabela


def conferir():
    iniciais=[t for par in PROVINCIAS.values() for t in par]
    check(sorted(iniciais)==sorted(t for ida,_ in CHAVES for t in ida[:2]),'As chaves precisam receber os seis classificados')
    vencedores=[];eliminados=[]
    for ida,volta in CHAVES:
        jogos=[(d,*j,None,None,None) for d,j in zip(('2026-07-12','2026-07-18'),(ida,volta),strict=True)]
        ganha=vencedor(jogos);vencedores.append(ganha)
        perde=ida[1] if ganha==ida[0] else ida[0]
        par=[(x,y) if a==perde else (y,x) for a,b,x,y in (ida,volta)]
        eliminados.append((sum(pontos(x,y) for x,y in par),sum(x-y for x,y in par),perde))
    # A posição de Locumba consta no boletim republicado. A fórmula para futuros repescados é provisória.
    quarto=max(eliminados)[2]
    rank,tabela=classificar([*vencedores,quarto],QUADRANGULAR,(SOC,LOC))
    check((quarto,rank)==(LOC,[VEN,NAT,SOC,LOC]) and tabela[VEN]==[7,5,8,3] and tabela[NAT]==[7,4,6,3],
          'A classificação de Tacna diverge')
    final=('2026-08-23',NAT,VEN,1,1,4,2,None)
    esperado=[t for t,(d,_,_) in sorted(EDICAO['clubes'].items(),key=lambda x:x[1][1]) if d=='Tacna']
    check([vencedor([final]),VEN]==esperado,'Os potes nacionais de Tacna divergem da decisão')
    alternativa=(*final[:5],2,4,None)
    check(vencedor([alternativa])==VEN,'Uma vitória alternativa deve trocar o campeão departamental')
    for n,vagas in ((5,1),(6,2),(16,2),(20,2)):
        campo=list(range(1,n+1));up,down=distrital(campo,n==20)
        check(up==campo[:vagas] and down==campo[-2:],'A fronteira distrital diverge do regulamento')
    return {'edicao':2026,'departamento':'Tacna','provinciais':PROVINCIAS,'chaves':CHAVES,
            'quadrangular':QUADRANGULAR,'tabela':tabela,'sem_programacao':[SOC,LOC],'final':final,
            'vagas_nacionais':esperado,'fontes':FONTES,
            'limites':'A prova distrital usa campos de tamanho simulado. O recorte provincial registra os seis classificados '
            'e a confirmação parcial dos mandos. A fase departamental foi reconstituída de fontes públicas.'}


def ayacucho():
    clubes=('CD Erasmo Berrocal','Unión Municipal de Aranhuay','Federico Villarreal','FC Valle Ninabamba',
            'FC Defensor Patibamba','CD San Pedro de Chilcayocc','Real Coraspampa','FC Mercado de Productores',
            'Villa Barboza FC','Los Lobos de Manitea','Sport Ochoa Canchacancha','AD Sport Colca',
            'Defensor Ccullupata','Atlético Tintay','Por la Santa FC','Sport Quillque','AD Rocchacc',
            'Atlético Unión La Victoria')
    provincias={'Huamanga':(8,15),'Huanta':(2,9),'Cangallo':(7,11),'Vilcas Huamán':(1,16),
                'La Mar':(5,4),'VRAEM':(10,3),'Fajardo':(13,12),'Churcampa':(17,18),'Sucre':(6,14)}
    abre=[(18,1,0,4,3,0),(3,17,3,0,0,3),(16,2,1,2,5,0),(15,5,0,2,1,0),(11,10,1,0,1,0),
          (6,13,2,1,3,4),(9,8,1,2,1,2),(12,7,0,0,3,0),(4,14,2,0,1,2)]
    oitavas=[(16,1,0,2,6,4),(15,2,2,1,1,1),(14,3,1,4,3,0),(13,4,1,2,3,1),
             (5,12,7,0,0,2),(11,6,2,2,3,1),(10,7,3,0,2,0),(9,8,0,2,2,2)]
    quartas=[(1,8,1,1,5,2),(15,10,2,0,2,0,4,5),(6,3,2,2,1,0),(4,5,0,2,2,0)]
    semis=[(8,5,1,1,4,2),(15,3,2,1,1,0,2,4)]

    def partidas(series):
        for a,b,x,y,v,w,*pen in series:
            p,q=pen or (None,None)
            yield (None,a,b,x,y,None,None,None),(None,b,a,v,w,p,q,None)

    tabela={i:[0,0,0] for i in range(1,19)}
    for ida,volta in partidas(abre):
        for _,a,b,x,y,*_ in (ida,volta):
            for c,m,n in ((a,x,y),(b,y,x)):
                p=tabela[c];p[0]+=pontos(m,n);p[1]+=m-n;p[2]+=m
    check(sorted(c for par in provincias.values() for c in par)==list(tabela),'Campo provincial de Ayacucho inválido')
    check(sorted(tabela,key=tabela.get,reverse=True)==list(tabela),'Totais ou ordem publicada de Ayacucho divergentes')
    check([set(j[:2]) for j in oitavas]==[{i,17-i} for i in range(1,9)],'Chave de oitavas de Ayacucho divergente')
    classificados=[vencedor(serie) for serie in partidas(oitavas)]
    for f in (quartas,semis):
        check({t for j in f for t in j[:2]}==set(classificados),'Chave sem os vencedores da fase anterior')
        classificados=[vencedor(serie) for serie in partidas(f)]
    final=('2026-08-16',15,5,1,0,None,None,None)
    check(set(final[1:3])==set(classificados),'Final sem os vencedores das semifinais')
    esperado=[t for t,(d,_,_) in sorted(EDICAO['clubes'].items(),key=lambda x:x[1][1]) if d=='Ayacucho']
    check([clubes[vencedor([final])-1],clubes[4]]==esperado,'Os potes nacionais de Ayacucho divergem')
    fontes={
        'inscritos':'https://ldfa.pe/index.php/noticias/programas-documentos/856-etapa-departamental-copa-peru-2026-ayacucho-1-fecha',
        'primeira_ida':'https://www.ldfa.pe/index.php/noticias/programas-documentos/860-etapa-departamental-copa-peru-2026-ayacucho-2-fecha',
        'primeira_volta':'https://ldfa.pe/index.php/noticias/programas-documentos/865-etapa-departamental-copa-peru-2026-ayacucho-3-fecha',
        'oitavas':'https://www.ldfa.pe/index.php/noticias/programas-documentos?start=30',
        'quartas':'https://ldfa.pe/index.php/noticias/programas-documentos/884-etapa-departamental-copa-peru-2026-ayacucho-6-fecha',
        'semis_e_final':'https://ldfa.pe/index.php/noticias/programas-documentos/905-etapa-departamental-copa-peru-2026-la-gran-final',
    }
    return {'edicao':2026,'departamento':'Ayacucho','clubes':clubes,'provincias':provincias,
            'tabela':tabela,'primeira_fase':abre,'oitavas':oitavas,'quartas':quartas,'semifinais':semis,
            'final':final,'vagas_nacionais':esperado,'fontes':fontes,
            'ocorrencias':['Ochoa–Los Lobos foi antecipado para 20/06, antes da janela padrão.',
                          'A volta de Federico Villarreal–Atlético Tintay foi registrada como W.O.',
                          'As posições 8/9 e 10/11 empatam nos totais. A ordem publicada rege os cruzamentos.',
                          'O recurso da semifinal Mercado–Patibamba foi indeferido na resolução 024.']}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--saida',type=Path)
    p.add_argument('--saida-ayacucho',type=Path);a=p.parse_args()
    r=conferir();ay=ayacucho()
    if a.saida:
        a.saida.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n','utf8')
    if a.saida_ayacucho:
        a.saida_ayacucho.write_text(json.dumps(ay,ensure_ascii=False,indent=2)+'\n','utf8')
    print('Tacna: seis classificados provinciais, 12 jogos departamentais e dois inscritos nos potes da Etapa Nacional.')
    print('Ayacucho: 18 clubes de nove províncias, 47 jogos e dois inscritos nos potes da Etapa Nacional.')
