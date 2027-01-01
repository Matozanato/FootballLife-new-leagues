"""Reproduz o recorte público das 150 súmulas da FPF. Requer pypdfium2."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from functools import partial
import json
from pathlib import Path
import re
from urllib.request import Request, urlopen

URL = 'https://conteudo.fpf.org.br/sumulas/2026/74104/{}.pdf'
DIR = Path(__file__).resolve().parent
LINHA = re.compile(r'^(\d{1,2})\s+(.+?)\s+([TR])\s+([PA])\s+(\d+/\d+)\s*$')


def baixar(n,url=URL):
    for tentativa in range(3):
        try:
            with urlopen(Request(url.format(n),headers={'User-Agent':'Mozilla/5.0'}),timeout=15) as f:
                return n,f.read()
        except OSError:
            if tentativa==2:
                raise


def coletar(numeros=range(1,151),url=URL,campeonato='Paulista Sub23 - Segunda Divisão'):
    import pypdfium2 as pdf
    jogos, atletas, tecnicos, avisos = [], defaultdict(dict), {}, []
    placares = {}
    with ThreadPoolExecutor(4) as pool:
        for n,raw in pool.map(partial(baixar,url=url),numeros):
            # A extração do PDFium ocorre em uma thread. Descartamos a súmula após o recorte.
            with pdf.PdfDocument(raw) as d:
                p=d[0]
                tp=p.get_textpage()
                txt=tp.get_text_range().replace('\r','')
                rodada=re.search(re.escape(campeonato)+r' / 2026 Rodada:\s*(\d+)',txt)
                if not rodada or not re.search(rf'Jogo:\s*{n} / 2026',txt):
                    raise ValueError(f'Outra edição ou competição na súmula {n}')
                nomes=re.search(r'^Jogo: (.+?) X (.+)$',txt,re.M).groups()
                times=['São Carlos FC' if nome=='São Carlos FL' else nome for nome in nomes]
                data,estadio=re.search(r'^Data: (\d+/\d+/2026) Horário: [\d:]+ Estádio: (.+)$',txt,re.M).groups()
                jogos.append([n,int(rodada[1]),datetime.strptime(data,'%d/%m/%Y').date().isoformat(),*times,estadio])
                placar = re.search(r'Resultado do 2º Tempo:\s*(\d+)\s*X\s*(\d+)', txt)
                if placar:
                    placares[n] = list(map(int,placar.groups()))
                for lado,time in enumerate(times):
                    metade=p.get_width()/2
                    t=tp.get_text_bounded(lado*metade,0,(lado+1)*metade,p.get_height()).replace('\r','')
                    linhas=t.split('Registro',1)[-1].splitlines()
                    titulares=0
                    for linha in linhas:
                        m=LINHA.fullmatch(linha.strip())
                        if not m:
                            if re.match(r'^\s*\d+\s+\D',linha):
                                avisos.append([n,time,linha.strip()])
                            continue
                        camisa,nome,tr,pa,reg=m.groups()
                        titulares+=tr=='T'
                        if reg not in atletas[time]:
                            atletas[time][reg]=[nome,int(camisa),tr,pa,n,0,0]
                        atletas[time][reg][5]+=1
                        if camisa=='1' and tr=='T' and not atletas[time][reg][6]:
                            atletas[time][reg][6]=n
                    if titulares!=11:
                        avisos.append([n,time,f'{titulares} titulares'])
                    if time not in tecnicos:
                        pagina=d[1]
                        t2=pagina.get_textpage().get_text_bounded(lado*metade,0,(lado+1)*metade,pagina.get_height())
                        tecnico=re.search(r'^Técnico[ \t]+([^\r\n]+)',t2,re.M)
                        if tecnico and tecnico[1].strip():
                            tecnicos[time]=[tecnico[1].strip(),n]
    return {'fonte':url,'jogos':jogos,'placar_aos_90':placares,'atletas':dict(atletas),'tecnicos':tecnicos,'conferencia':avisos}


if __name__=='__main__':
    dados=coletar()
    (DIR/'sumulas_2026.json').write_text(json.dumps(dados,ensure_ascii=False,separators=(',',':'))+'\n','utf8')
    print(len(dados['jogos']),'partidas,',len(dados['atletas']),'clubes,',len(dados['conferencia']),'alertas')
