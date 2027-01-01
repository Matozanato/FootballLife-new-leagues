"""Lê participantes e fichas públicas de edição, conservando identificadores e URL de origem."""
import html
import re
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import urlopen


POSICOES = {
    'Goalkeeper': 0, 'Centre-Back': 1, 'Left-Back': 2, 'Right-Back': 3,
    'Defensive Midfield': 4, 'Central Midfield': 5, 'Left Midfield': 6,
    'Right Midfield': 7, 'Attacking Midfield': 8, 'Left Winger': 9,
    'Right Winger': 10, 'Second Striker': 11, 'Centre-Forward': 12,
    'Defender': 1, 'Midfielder': 5, 'Midfield': 5, 'Striker': 12, 'Attack': 12,
}


def pagina(url, cache):
    cache = Path(cache)
    if not cache.is_file():
        with urlopen(url, timeout=25) as resposta:
            dados = resposta.read()
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_bytes(dados)
    return cache.read_text('utf8')


def participantes(texto, url):
    """Lista nome e URL da ficha só para clubes da tabela do torneio."""
    itens = re.findall(r'<td class="links no-border-links hauptlink">\s*<a title="([^"]+)" href="([^"]+/startseite/verein/\d+)(?:/[^"]*)?"', texto)
    return {int(link.rsplit('/', 1)[1]): (html.unescape(nome).strip(), urljoin(url, link)) for nome, link in itens}


def elenco(link, temporada, cache):
    clube = int(link.rsplit('/', 1)[1])
    url = link.replace('/startseite/', '/kader/') + f'/saison_id/{temporada}/plus/1'
    texto = pagina(url, Path(cache) / f'{clube}-{temporada}.html')
    def limpar(valor):
        return html.unescape(re.sub('<[^>]+>', '', valor)).strip()
    cabecalho = re.search(r'<title>([^<]+)</title>', texto)
    selecao = re.search(r'<option\b[^>]*selected="selected"\s*value="(\d+)"', texto)
    if not cabecalho or (selecao and int(selecao[1]) != temporada):
        raise ValueError(f'Temporada incompatível em {url}')
    escudo = re.search(r'https://[^"]+/wappen/head/' + str(clube) + r'\.png[^"]*', texto)
    atletas = []
    for celula in re.split(r'<td class="zentriert rueckennummer\b', texto)[1:]:
        conteudo = celula.split('</table>', 1)[0]
        perfil = re.search(r'<a href="([^"]+/profil/spieler/(\d+))"[^>]*>(.*?)</a>', conteudo, re.S)
        posicao = re.search(r'</a>\s*</td>\s*</tr>\s*<tr>\s*<td>\s*([^<>]+)</td>', conteudo)
        camisa = re.search(r'class=(?:"rn_nummer"|rn_nummer)>(.*?)</div>', conteudo)
        if not perfil or not posicao:
            raise ValueError(f'Ficha individual incompleta em {url}')
        if (pos := limpar(posicao[1])) not in POSICOES and pos not in ('Missing', 'Unknown', '-'):
            raise ValueError(f'Posição desconhecida em {url}: {pos}')
        numero = limpar(camisa[1]) if camisa else ''
        restante = celula.split('</table>', 1)[1].split('</tr>', 1)[0]
        nacionalidades = re.findall(r'<img [^>]*title="([^"]+)"[^>]*class="flaggenrahmen"', restante)
        atual = re.findall(r'<td class="zentriert"><a title="[^"]*" href="[^"]+/startseite/verein/(\d+)"', restante)
        atletas.append(dict(id=int(perfil[2]), nome=limpar(perfil[3]), pos=POSICOES.get(pos),
                            camisa=int(numero) if numero.isdigit() else None,
                            pais=[limpar(n) for n in nacionalidades], atual=int(atual[0]) if atual else None,
                            perfil=urljoin(url, perfil[1])))
    if len({x['id'] for x in atletas}) != len(atletas):
        raise ValueError(f'Ficha repetida em {url}')
    if not atletas and 'squad' not in cabecalho[1].lower():
        raise ValueError(f'Página de elenco indisponível em {url}')
    return dict(fonte=url, pagina=limpar(cabecalho[1]), escudo=escudo[0] if escudo else None, atletas=atletas)
