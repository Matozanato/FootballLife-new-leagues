"""Extrai fatos e referências do índice histórico da etapa departamental."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

from copa_peru import EDICAO
from copa_peru_clubes import IDS

INDICE='https://es.wikipedia.org/w/index.php?title=Ligas_Departamentales_de_F%C3%BAtbol_del_Per%C3%BA_2026&oldid=176466360'
FPF='https://fpf.org.pe/wp-content/uploads/2026/06/REGLAMENTO-COPA-PERU-2026.pdf'
CRUZAMENTOS={
    'Amazonas':{
        'Formato anunciado e dois grupos de primeira fase':'https://sqala.tv/actualidad/copa-peru-2026-asi-se-jugara-la-etapa-departamental-en-amazonas',
        'Oito clubes e quatro séries de ida e volta na programação das quartas':'https://sqala.tv/actualidad/copa-peru-en-amazonas-fechas-partidos-y-sedes-de-la-segunda-fase-de-la-etapa-departamental-2',
        'Classificação distrital e dispensa provincial em Chachapoyas':'https://www.sqala.tv/actualidad/copa-peru-2026-estos-son-los-doce-equipos-que-disputaran-la-etapa-departamental-de-amazonas',
        'Resultados da primeira rodada distrital de Chachapoyas':'https://sqala.tv/actualidad/resultados-de-copa-peru-jornada-del-1-de-marzo',
        'Resultados da terceira rodada distrital de Chachapoyas':'https://sqala.tv/actualidad/copa-peru-2026-etapa-distrital-jornada-15-de-marzo-en-amazonas',
        'Resultados da quarta rodada distrital de Chachapoyas':'https://sqala.tv/actualidad/copa-peru-resultados-de-la-jornada-del-22-de-marzo',
        'Fechamento do Apertura distrital de Chachapoyas':'https://sqala.tv/actualidad/copa-peru-resultados-de-la-jornada-29-de-marzo',
    },
    'Áncash':{'Cópia das bases que descreve séries e desempate, a reconciliar com o quadrangular aplicado':'https://www.studocu.com/pe/document/universidad-catolica-los-angeles-de-chimbote/comunicacion/disposiciones-generales-de-la-etapa-departamental-copa-peru-2026/167201013'},
    'Cajamarca':{'Confirmação dos convites a San Carlos e Juvenil San Juan pela presidência da liga':'https://radioilucan.com/noticias/-atencion-cutervo-tendra-dos-representantes-en-la-siguiente-fase-de-la-copa-peru'},
    'Apurímac':{
        'Tabela de 14 clubes, oito classificados e quatro pontos publicados para quem empatou duas vezes':'https://chaski.pe/detalle/copa-peru-2026-conozca-los-ocho-clasificados-a-la-siguiente-fase-de-la-liga-departamental-de-apurimac-2810',
        'Quadro das séries com dois desempates por pênaltis':'https://en.wikipedia.org/wiki/2026_Ligas_Departamentales_del_Per%C3%BA#Liga_Departamental_de_Apur%C3%ADmac',
        'Sorteio e quatro clubes da fase final':'https://www.chaski.pe/detalle/los-cuatro-grandes-del-futbol-apurimeno-ya-conocen-el-camino-hacia-la-etapa-nacional-2900',
    },
    'Arequipa':{
        'Sete vencedores e melhor perdedor, seguidos de quatro séries e seis rodadas':'https://diariocorreo.pe/deportes/copa-peru-etapa-departamental-en-arequipa-se-inicia-el-27-de-junio-noticia/',
        'Deportivo Colón como melhor perdedor':'https://deporteaqp.blogspot.com/2026/07/quedan-8-equipos-en-la-etapa.html',
        'Retirada de Colón e tabela final':'https://www.futbolperuano.com/copa-peru/noticias/arequipa-confirmo-a-su-segundo-clasificado-a-la-etapa-nacional-de-la-copa-peru-2026-598387',
        'Provincial de 40 clubes com repescagem por saldo na penúltima fase':'https://diariocorreo.pe/edicion/arequipa/copa-peru-en-arequipa-40-equipos-buscan-avanzar-a-la-etapa-departamental-noticia/',
    },
    'Callao':{'Campanha e decisão dos potes':'https://www.segundaperu.org/2026/09/50-equipos-50-historias-juventud.html',
              'Sorteio dos 16 participantes e primeira rodada':'https://prensachalaca.com/deportes/copa-peru-2026-estos-son-los-grupos-y-partidos-de-la-fecha-1-de-la-etapa-departamental-del-callao/',
              'Tabela distrital e quinta partida da sexta rodada de La Perla':'https://prensachalaca.com/deportes/copa-peru-resultados-fecha-6-la-perla/'},
    'Cusco':{'Seis grupos, critério para segundos e oito vagas nas quartas':'https://es.wikipedia.org/wiki/Etapa_departamental_del_Cusco_2026'},
    'Huánuco':{'Classificação e participantes provisórios em junho':'https://tudiariohuanuco.pe/deporte/provincias-definen-a-sus-clasificados-para-la-etapa-departamental-de-la-copa-peru/',
               'Convite a Constructores e repescagem em jogo único':'https://tudiariohuanuco.pe/deporte/constructores-de-uchiza-mantiene-la-fe-en-la-copa-peru/',
               'Série para ordenar os potes':'https://ahora.com.pe/deportes/huanuco-define-campeon-en-dos-finales'},
    'Huancavelica':{'Classificação antecipada e resultado divergente de Diablos–Heraldos':'https://www.futbolperuano.com/copa-peru/noticias/el-primer-clasificado-de-huancavelica-a-la-etapa-nacional-copa-peru-2026-595602'},
    'Ica':{'Seis vencedores, repescados e critério aplicado':'https://diariocorreo.pe/edicion/ica/copa-peru-2026-ocho-clasificados-a-los-cuartos-de-final-de-la-etapa-departamental-ica-noticia/',
           'Identidade de Defensor Municipal de Marcona':'https://diariolaopinion.pe/2026/07/20/dianderas-y-municipal-clasifican-a-siguiente-etapa-de-la-copa-peru/',
           'Bad Boys venceu a disputa por pênaltis em 5–4 na volta remarcada':'https://elcomercio-diariocorreo-prod.cdn.arcpublishing.com/edicion/ica/pisco-bad-boys-clasifica-a-semifinales-tras-una-epica-definicion-por-penales-noticia/',
           'Nasca provincial com 11 clubes, cinco séries, duas repescagens e uma vaga por sorteio':'https://diariolaopinion.pe/2026/05/06/este-domingo-inicia-la-etapa-provincial-de-la-copa-peru-luis-abe-miranda-en-nasca/',
           'Nasca distrital com os dois classificados e um descenso conhecido':'https://diariolaopinion.pe/2026/05/04/juventud-santa-fe-gano-el-titulo-del-torneo-de-primera-division-en-nasca/',
           'Cinco placares da ida da fase inicial de Nasca':'https://diariolaopinion.pe/2026/05/12/inicio-la-fiesta-de-la-etapa-provincial-de-la-copa-peru-en-nasca/',
           'Ida das quartas de Nasca':'https://diariolaopinion.pe/2026/05/26/copa-peru-2026-resultados-de-ida-de-los-cuartos-de-final-de-la-etapa-provincial-de-nasca-2/',
           'Volta das quartas de Nasca':'https://diariolaopinion.pe/2026/06/01/union-la-legua-derroto-a-nueva-esperanza-y-clasifico-a-semifinal-provincial-de-la-copa-peru-en-nasca/',
           'Ida das semifinais de Nasca':'https://diariolaopinion.pe/2026/06/15/deportes-nasca-defensor-municipal-gano-de-local-y-santa-fe-se-trajo-un-valioso-empate-de-vista-alegre/',
           'Volta das semifinais de Nasca e os dois classificados':'https://diariolaopinion.pe/2026/06/22/juventud-santa-fe-y-defensor-municipal-se-clasificaron-a-la-departamental-de-la-copa-peru/',
           'Final provincial de Nasca programada para 28/06':'https://diariolaopinion.pe/2026/06/25/etapa-provincial-de-la-copa-peru-luis-abe-miranda-finaliza-este-domingo-en-nasca/',
           'Relação nominal disciplinar da terceira rodada departamental':'https://atvdeportesica.blogspot.com/2026/07/tarjetas-amarilla-y-rojas-de-la-etapa_01349066852.html',
           'Relação nominal disciplinar da quarta rodada departamental':'https://atvdeportesica.blogspot.com/2026/08/tarjetas-amarilla-y-rojas-de-la-etapa.html',
           'Relação nominal disciplinar da sexta rodada departamental':'https://atvdeportesica.blogspot.com/2026/08/tarjetas-amarilla-y-rojas-de-la-etapa_0335694531.html',
           'Juventud Santa Fe campeão de Nasca':'https://www.futbolperuano.com/copa-peru/noticias/los-campeones-provinciales-de-la-copa-peru-2026-588555'},
    'Junín':{'Oito classificados e dois grupos da terceira fase':'https://diariocorreo.pe/edicion/huancayo/los-clasificados-a-la-tercera-fase-de-copa-peru-junin-ya-tiene-a-los-ocho-grandes-noticia/'},
    'La Libertad':{'Grupos e mandos da liga':'https://www.futbolperuano.com/copa-peru/noticias/fixture-de-la-liga-departamental-de-la-libertad-en-la-copa-peru-2026-588236',
                   'Final e pênaltis':'https://www.futboltrujillano.com/copa-peru-2026-sport-river-es-el-campeon-de-la-departamental/'},
    'Lambayeque':{
        'Cinco grupos de quatro e anúncio de formato':'https://www.futbolperuano.com/copa-peru/noticias/se-conformaron-los-grupos-liga-departamental-de-lambayeque-copa-peru-2026-588356',
        'Tabela geral com 16 classificados e cruzamento do primeiro ao décimo sexto':'https://www.enlacanchaperu.com/2026/07/copa-peru-quedaron-definidos-los.html',
        'Pênaltis nas quartas mesmo com placar agregado desigual':'https://www.futbolperuano.com/copa-peru/noticias/definidas-las-semifinales-liga-departamental-de-lambayeque-en-copa-peru-2026-595469',
        'Resultados e pênaltis dos oitavos':'https://www.futbolperuano.com/copa-peru/noticias/copa-peru-2026-resultados-de-los-partidos-de-vuelta-de-los-8vos-de-final-de-la-liga-departamental-lambayeque-593568',
        'Campeão e vice departamentais':'https://www.futbolperuano.com/copa-peru/noticias/copa-peru-cachorro-de-motupe-campeon-de-la-liga-departamental-de-lambayeque-598380',
        'Desempate por pênaltis em séries empatadas em pontos':'https://espanatimes.com/2026/08/17/cachorro-de-motupe-gano-y-quedo-cerca-de-la-etapa-nacional-de-la-copa-peru-2026/',
    },
    'Lima':{'Sorteio da liga departamental':'https://www.youtube.com/watch?v=uR_1WhwxLBw',
            'Divergência entre as bases e a seleção dos melhores perdedores':'https://etc.pe/se-aplico-el-reglamento-la-polemica-que-deja-la-etapa-departamental-de-lima/'},
    'Madre de Dios':{'Publicações do finalista reproduzidas':'https://www.findglocal.com/PE/Huepetuhe/101956664925864/F.C-La-MASIA-NACE',
                     'Campanha do campeão':'https://www.segundaperu.org/2026/09/50-equipos-50-historias-adevil-fc.html'},
    'Moquegua':{'Quatro clubes e quarta rodada segundo a direção local':'https://prensaregional.pe/cuarta-fecha-de-la-liga-de-ascenso-femenina-se-jugara-este-domingo-en-moquegua-e-ilo/',
                'Potes e origem provincial do campeão':'https://www.futbolperuano.com/copa-peru/noticias/copa-peru-el-campeon-de-moquegua-presento-a-su-nuevo-entrenador-597728'},
    'Pasco':{'Triangular final e duas vagas':'https://www.futbolperuano.com/copa-peru/noticias/copa-peru-2026-sociedad-tiro-28-y-academia-pepe-clasificaron-a-la-etapa-nacional-por-pasco-596425',
             'Tabela final de 6, 3 e 0 pontos':'https://ahora.com.pe/deportes/tiro-28-conquista-el-titulo-pasqueno'},
    'Piura':{'Oito grupos, oito líderes e quatro melhores segundos':'https://diariocorreo.pe/deportes/este-domingo-salen-los-clasificados-a-la-siguiente-fase-copa-peru-en-piura-noticia/',
             'Seis séries e repescagem de dois eliminados para as quartas':'https://diariocorreo.pe/deportes/listo-el-fixture-de-la-siguiente-fase-de-la-departamental-copa-peru-noticia/'},
    'Puno':{'Dois por grupo, dois melhores terceiros e 12 classificados':'https://www.futbolperuano.com/copa-peru/noticias/copa-peru-2026-quedaron-definidos-los-12-clasificados-a-la-segunda-fase-de-la-liga-departamental-de-puno-590809'},
    'San Martín':{'Final departamental filmada':'https://www.youtube.com/watch?v=ifZ1XLsTd2w',
                  'Os dois representantes na Nacional':'https://diariovoces.com.pe/sport-huaja-y-shanao-fc-se-enfrentan-en-la-etapa-nacional-de-la-copa-peru-2026/'},
    'Ucayali':{'Última rodada e os dois classificados do quadrangular':'https://diarioahora.pe/ucayali/deportes-pucallpa/bancos-y-municipal-avanzan-a-etapa-nacional-copa-peru/'},
}
CONFERIR={
    'Amazonas':'Confirmar nas bases assinadas o desempate total e a distribuição dos quartas de final. A ordem de origem resolve o empate no cenário de referência. Faltam a maior parte dos calendários distritais e provinciais.',
    'Áncash':'Três séries de ida e volta com 16, oito e quatro confrontos, antes do quadrangular. A carreira preserva as partidas que terminaram em W.O. na referência após a saída de Ayash Huamanín.',
    'Apurímac':'Ayerve e Apu Wipany venceram as séries nos pênaltis. A candidata reproduz os oito classificados publicados com sete vencedores e a melhor campanha entre os eliminados. O cálculo dos quatro pontos mostrados para os vencedores nos pênaltis ainda precisa de confirmação.',
    'Arequipa':'Sete vencedores e Deportivo Colón pela repescagem. Quatro séries alimentam um quadrangular de ida e volta. A retirada de Colón produziu dois W.O. na reta final.',
    'Cajamarca':'O presidente da liga confirmou dois convites. Na projeção, as vagas ficam com os perdedores das séries em que ambos caíram. A volta suspensa de Bracamoros–Arena Blanca recebe 0–0 de controle.',
    'Cusco':'Os seis líderes e o melhor segundo de cada metade avançam. O quadro detalhado compara os dois grupos de quatro em cada metade e recupera o placar Pilcopata–Urcos e os pênaltis da semifinal.',
    'Huancavelica':'Sport Águila, com saldo de −2, foi o único perdedor presente no quadrangular. O replay toma 3–0 para Heraldos contra Diablos, conforme a notícia local; o índice registra 4–0. O critério de repescagem para futuras campanhas aguarda bases publicadas.',
    'Huánuco':'A liga convidou Constructores de Uchiza para um jogo único contra o melhor eliminado da terceira fase. O replay usa as 24 inscrições observadas e projeta os critérios para duas campanhas alternativas de repescagem.',
    'Ica':'Em 2026, pontos, saldo e gols marcados explicam a repescagem publicada. Defensor Municipal de Marcona aparece como Deportivo Municipal na primeira fase do índice. A volta Santa Fe–Bad Boys foi suspensa e retomada, com 4–5 nos pênaltis.',
    'Junín':'Três de cada grupo e o melhor quarto passam para 16. O programa aplicado corta de 16 para oito e para quatro, superando o anúncio de hexagonal.',
    'Lambayeque':'A apuração local de 2026 diverge do art. 23 da FPF. As séries empatadas em pontos tiveram pênaltis inclusive com agregado desigual. A carreira aguarda o acionamento dessa disputa pelo motor. A fase de referência foi apurada à parte.',
    'Lima':'O replay usa os 16 classificados por tabela aplicados em julho, inclusive nas séries sob divergência de regulamento. As duas exclusões nos oitavos são representadas por resultados de controle.',
    'Loreto':'Quatro grupos em Datem e Requena. O programa registra o jogo extra em Requena B. Como o placar ficou sem confirmação, o replay usa um controle coerente com a vaga de Tarapacá.',
    'Pasco':'Os três vencedores das séries disputaram um triangular de turno único. A tabela final publicada foi Tiro 28 (6), Academia Pepe (3), ADT Tambo (0). Confirmar o critério de desempate da série e da tabela para resultados futuros.',
    'Piura':'Os oito líderes e quatro melhores segundos formam seis séries. Seis vencedores e os dois melhores eliminados jogam as quartas. A referência usa o quadro homologado com Torino e registra os placares de controle da fase de grupos.',
    'Puno':'Os dois primeiros dos cinco grupos e os dois melhores terceiros formam seis séries. O replay aplica a classificação homologada de CEFUT nos triangulares após recurso.',
    'Tumbes':'Os dois primeiros de cada grupo compõem o quadrangular. A data da terceira rodada é projetada; o replay usa os resultados administrativos publicados.',
    'Ucayali':'Os quatro vencedores das séries alimentam o quadrangular. O calendário usa as três datas do quadro da edição, com a terceira rodada confirmada pelo fechamento com nove pontos de Bancos.',
}
INTEGRADOS={'Amazonas','Áncash','Apurímac','Arequipa','Cajamarca','Callao','Cusco','Huancavelica','Huánuco','Ica','La Libertad','Madre de Dios','Moquegua',
            'Junín','Lima','Loreto','Pasco','Piura','Puno','San Martín','Tumbes','Ucayali'}


def linhas(tabela):
    return [r.find_all(['td','th'],recursive=False) for r in tabela.find_all('tr')
            if r.find_parent('table') is tabela]


def nomes(celula):
    for nota in celula.select('sup'):
        nota.decompose()
    for br in celula.find_all('br'):
        br.replace_with('\n')
    return [re.sub(r'\s+',' ',x).strip() for x in celula.get_text().split('\n') if x.strip()]


def grade(l):
    """Expande datas e grupos comuns a várias linhas do boletim indexado."""
    ativos={};saida=[]
    for i,fila in enumerate(l):
        atuais={col:celula for col,(ate,celula) in ativos.items() if i<ate}
        pos=0
        for c in fila:
            while pos in atuais:
                pos+=1
            valor=' '.join(nomes(c))
            largura=int(c.get('colspan',1));altura=int(c.get('rowspan',1))
            for col in range(pos,pos+largura):
                atuais[col]=valor
                if altura>1:
                    ativos[col]=(i+altura,valor)
            pos+=largura
        saida.append(atuais)
    return saida


def confrontos(l,cabecalho):
    gr=grade(l)
    col={nome:n for n,nome in gr[cabecalho].items()}
    r=[]
    for row in gr[cabecalho+1:]:
        m,v=(row.get(col[k],'') for k in ('Local','Visitante'))
        if not m or not v or m==v:
            continue
        raw=row.get(col['Resultado'],'')
        normal=re.fullmatch(r'(\d+)\s*[-–−]\s*(\d+)',raw)
        r.append({'local':m,'visitante':v,'dia':row.get(col.get('Fecha')) or None,
                  'placar':list(map(int,normal.groups())) if normal else None,
                  **({'anotacao':raw} if raw and not normal else {})})
    return r


def apurar_series(fase):
    """Recomputa as séries da primeira fase sem usar os classificados do índice."""
    idas,voltas=(t['confrontos'] for t in fase['tabelas'] if t['tipo']=='jogos')
    reversos={(r['visitante'],r['local']):r for r in voltas}
    assert len(idas)==len(voltas)==len(reversos)
    for ida in idas:
        a,b=ida['local'],ida['visitante']
        volta=reversos[a,b]
        x,y=ida['placar']
        penaltis=()
        if volta['placar']:
            z,w=volta['placar']
        else:
            gols=re.findall(r'\d+',volta['anotacao'])
            z,w,*penaltis=map(int,gols)
        pontos=[3*int(x>y)+int(x==y)+3*int(w>z)+int(w==z),
                3*int(y>x)+int(x==y)+3*int(z>w)+int(w==z)]
        gols=[x+w,y+z]
        saldo=gols[0]-gols[1]
        desempate=pontos[0]-pontos[1] or saldo
        if not desempate:
            penal_mandante,penal_visitante=penaltis
            desempate=penal_visitante-penal_mandante
        assert desempate
        clubes=(a,b)
        i=int(desempate<0)
        vice=1-i
        yield {'vence':clubes[i],'segundo':clubes[vice],
               'pontos_segundo':pontos[vice],'saldo_segundo':saldo if vice==0 else -saldo,
               'gols_segundo':gols[vice]}


def apuracao_referencia(dep,fases):
    series=list(apurar_series(fases[0]))
    decisao=[r for t in fases[1]['tabelas'] if t['tipo']=='jogos' for r in t['confrontos']]
    vencedores={s['vence'] for s in series}
    if dep=='Ica':
        segundos=sorted(series,key=lambda s:(s['pontos_segundo'],s['saldo_segundo'],s['gols_segundo']),reverse=True)
        repescados=[s['segundo'] for s in segundos[:2]]
        assert repescados==['Domingo Dianderas','C.D.J. Ccontac']
        alias={'Defensor Municipal':'Deportivo Municipal'}
        quartas={alias.get(r[lado],r[lado]) for r in decisao[:4] for lado in ('local','visitante')}
        assert quartas==vencedores|set(repescados)
        return {'series':series,'repescados':repescados,'ordem_segundos':segundos}
    pontos=Counter(dict.fromkeys(sorted(vencedores),0))
    assert len(vencedores)==len(decisao)==3
    confrontos={frozenset((r['local'],r['visitante'])) for r in decisao}
    assert len(confrontos)==3 and set().union(*confrontos)==vencedores
    for r in decisao:
        a,b=r['placar']
        pontos[r['local']]+=3*(a>b)+(a==b)
        pontos[r['visitante']]+=3*(b>a)+(a==b)
    assert pontos.most_common()==[('C.D. Sociedad Tiro 28',6),('Academia de Fútbol Pepe',3),
                                  ('Asociación Deportiva Tambo',0)]
    return {'series':series,'tabela_final':pontos.most_common()}


def vencedor_lambayeque(ida,volta,penaltis=None):
    a,b=ida
    c,d=volta
    vantagem=((a>b)-(a<b))+((d>c)-(d<c))
    if not vantagem and penaltis:
        vantagem=penaltis[1]-penaltis[0]
    return int(vantagem<0) if vantagem else None


def lambayeque_referencia(fases):
    aliases={'Bolognesi':'C.C.D. Bolognesi','San Martín':'C.D.U.J. San Martín',
             'Santa Rosa':'C.D. Santa Rosa','C.D.Santa Rosa':'C.D. Santa Rosa',
             'San Miguel':'C.D. San Miguel','Sport Tifón':'C.S.D. Sport Tifón',
             'Defensor Grau':'C.D. Defensor Grau','Sport Victoria':'C.D. Sport Victoria',
             'Dos de Mayo':'C.D. Dos de Mayo','San Juan Bautista':'F.C. San Juan Bautista',
             'Cruz de Chalpón':'C.C.D. Cruz de Chalpón','Sport Mulato':'Club Sport Mulato',
             'Vasco de Gama':'C.S.C.D. Vasco de Gama','Zelada Jr.':'Zelada Jr. F.C.'}
    grupos=[t['confrontos'] for t in fases[0]['tabelas'] if t['tipo']=='jogos']
    tabela=Counter(),Counter(),Counter()
    for rodada in grupos:
        for r in rodada:
            a,b=(aliases.get(r[k],r[k]) for k in ('local','visitante'))
            x,y=r['placar']
            for clube,feito,sofrido in ((a,x,y),(b,y,x)):
                tabela[0][clube]+=3*(feito>sofrido)+(feito==sofrido)
                tabela[1][clube]+=feito-sofrido
                tabela[2][clube]+=feito
    ordem=sorted(tabela[0],key=lambda c:tuple(t[c] for t in tabela),reverse=True)
    assert len(ordem)==20 and [len(r) for r in grupos]==[10]*3
    potes=[t['confrontos'] for t in fases[1]['tabelas'] if t['tipo']=='jogos']
    assert [len(t) for t in potes]==[8,8,4,4,2,2,1]
    definidos={frozenset((ordem[i],ordem[15-i])) for i in range(8)}
    observados={frozenset((r['local'],r['visitante'])) for r in potes[0]}
    assert definidos==observados
    disputas={('C.S.C.D. Tumi','C.S.D. Sport Tifón'):(5,4),
              ('C.D. San Miguel','C.D. Sport Victoria'):(4,3),
              ('Zelada Jr. F.C.','C.S.C.D. Tumi'):(2,4),
              ('Club Sport Mulato','C.D. San Miguel'):(6,5)}
    series=[]
    for idas,voltas in zip(potes[0:6:2],potes[1:6:2],strict=True):
        reversos={(r['visitante'],r['local']):r for r in voltas}
        apurados=[]
        for ida in idas:
            clubes=(ida['local'],ida['visitante'])
            volta=reversos[clubes]
            placar=volta['placar'] or list(map(int,re.findall(r'\d+',volta['anotacao'])[:2]))
            pen=disputas.get((volta['local'],volta['visitante']))
            assert (vencedor_lambayeque(ida['placar'],placar) is None)==bool(pen)
            vencedor=vencedor_lambayeque(ida['placar'],placar,pen)
            assert vencedor is not None
            apurados.append({'clubes_ida':clubes,'gols_ida':ida['placar'],'gols_volta':placar,
                             'penaltis_volta':pen,'vence':clubes[vencedor]})
        series.append(apurados)
    for apurados,proxima in zip(series,potes[2::2],strict=True):
        assert {r['vence'] for r in apurados}=={r[k] for r in proxima for k in ('local','visitante')}
    final,=potes[-1]
    assert final['placar']==[1,3]
    assert vencedor_lambayeque((1,0),(2,0)) is None
    assert vencedor_lambayeque((1,0),(2,0),(2,4))==0
    assert vencedor_lambayeque((1,0),(2,0),(4,2))==1
    return {'tabela':[(c,*(t[c] for t in tabela)) for c in ordem],'series':series,
            'final':final,'potes':[final['visitante'],final['local']]}


def extrair(html):
    from bs4 import BeautifulSoup
    raiz=BeautifulSoup(html,'html.parser',from_encoding='utf8')
    resultado={}
    for h in raiz.select('h2[id^=Liga_Departamental]'):
        dep=re.sub(r'^Liga Departamental (?:de |del )','',h.get_text(strip=True))
        if dep in ('Ayacucho','Tacna'):
            continue
        sec=h.find_parent('section')
        refs={}
        for a in sec.select('sup a[href*="#cite_note"]'):
            ref=raiz.find(id=a['href'].split('#')[-1])
            if ref:
                for link in ref.select('a.external[href]'):
                    refs[link['href']]=link.get_text(' ',strip=True).strip('«»')
        participantes=[]
        for row in linhas(sec.find('table'))[1:]:
            if len(row)!=3:
                continue
            area,clubes,acessos=map(nomes,row)
            participantes.append({'origem':' '.join(area),'clubes':clubes,'vias':acessos})
        fases=[]
        for secao in sec.find_all('section',recursive=False)[1:]:
            titulacao=[x.get_text(' ',strip=True) for x in secao.find_all(['h3','h4','h5'])]
            tabelas=[]
            for t in secao.find_all('table'):
                l=linhas(t)
                if not l:
                    continue
                for i,cols in enumerate(l[:2]):
                    labels=[c.get_text(' ',strip=True) for c in cols]
                    if labels[:2]==['Pos.','Equipo']:
                        tabelas.append({'tipo':'tabela','clubes':sum(len(r)>=9 for r in l[i+1:])})
                        break
                    if 'Llave' in labels and ('Global' in labels or ('Ida' in labels and 'Vuelta' in labels)):
                        tabelas.append({'tipo':'chaves','series':sum(len(r)>=4 for r in l[i+1:])})
                        break
                    if 'Local' in labels and 'Visitante' in labels:
                        if 'Resultado' not in labels:
                            break
                        jogos=confrontos(l,i)
                        tabelas.append({'tipo':'jogos','linhas':len(jogos),
                                        'com_placar':sum(j['placar'] is not None for j in jogos),
                                        'confrontos':jogos})
                        break
            fases.append({'titulos':titulacao,'tabelas':tabelas})
        nacionais=sorted((p,t,IDS[t]) for t,(d,p,_) in EDICAO['clubes'].items() if d==dep)
        if [p for p,_,_ in nacionais]!=[1,2] or not participantes or not fases:
            raise ValueError(f'Departamento incompleto no índice: {dep}')
        check_vias=all(len(t['clubes'])==len(t['vias']) for t in participantes)
        if not check_vias:
            raise ValueError(f'Origens incompletas: {dep}')
        lacunas=['Conferir bases locais, identidade dos clubes e vias de classificação.',
                 'Validar datas, resultados e exceções com fontes locais antes da instalação.']
        if not refs:
            lacunas.append('A revisão do índice não traz nota externa vinculada a esta seção.')
        if dep in CONFERIR:
            lacunas.append(CONFERIR[dep])
        if dep=='Callao':
            lacunas.append('Bellavista e Mi Perú aparecem com três classificados. Aplicar a exceção provincial da FPF e confirmar as bases locais dessas vagas.')
        if dep=='Amazonas':
            lacunas.append('As distritais de Chachapoyas e Jazán e as provinciais de Bongará, Bagua e Rodríguez de Mendoza têm calendários integrados de 2026. Dois clubes seguiram de Chachapoyas à departamental com a provincial dispensada. Os finalistas de Jazán alimentam duas entradas de Bongará.')
            lacunas.append('A distrital de Bagua publica 20 resultados. Faltam dois jogos do grupo B e a regra local de descenso. Utcubamba publica 17 entradas, com a ida Trapichillo–Barza duplicada e divergente e sem o critério de corte para a semifinal. A final de Luya tem placares que dão a vitória a Paujamarca, mas o anúncio da inscrição apresenta San Juan como campeão.')
            lacunas.append('As distritais de Copallín e San Nicolás alimentam Bagua e Rodríguez de Mendoza, respectivamente. O descenso de Copallín usa o quadro geral da fase inicial como projeção. Huambo tem dez de doze jogos de turno e returno e a campanha campeã publicada; faltam dois placares ou o ato que retirou os jogos.')
        if dep=='Huánuco':
            lacunas.append('O anúncio de 10/06 projetava 18 times. O quadro indexado tem 24. Conferir o sorteio e as mudanças de inscrição.')
        if dep=='Pasco':
            lacunas.append('A candidata liga as três séries ao triangular. As voltas de 25–26/07 usam 25/07 como data nominal.')
        if dep=='Ica':
            lacunas.append('A apuração departamental lê as duas vagas entre os seis segundos. Em Nasca faltam os resultados da volta da primeira fase e o placar da final para reproduzir a abertura provincial. A publicação da ida diverge do calendário das quartas ao datar a volta.')
            lacunas.append('As relações disciplinares identificam nomes com vínculo em 2026 para a conciliação dos elencos da abertura. Elas não completam os plantéis e incluem membros de comissão técnica.')
        resultado[dep]={'indice':INDICE+'#'+h['id'],'participantes':participantes,'fases':fases,
                        'potes_2026':nacionais,'referencias_locais':refs,
                        'candidata_2026':'integrado' if dep in INTEGRADOS else 'pendente',
                        'cruzamentos':CRUZAMENTOS.get(dep,{}),'lacunas':lacunas}
        if dep in ('Ica','Pasco'):
            resultado[dep]['apuracao_referencia']=apuracao_referencia(dep,fases)
        if dep=='Lambayeque':
            resultado[dep]['apuracao_referencia']=lambayeque_referencia(fases)
    if len(resultado)!=23:
        raise ValueError(f'Esperados 23 departamentos adicionais, vieram {len(resultado)}')
    return {'edicao':2026,'regulamento':FPF,'departamentos':resultado}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('html',type=Path);p.add_argument('saida',type=Path)
    a=p.parse_args()
    r=extrair(a.html.read_bytes())
    a.saida.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n','utf8')
    print(f"{len(r['departamentos'])} departamentos indexados")
