"""Cadastra os cinquenta representantes da Etapa Nacional e os elencos pesquisados."""
import argparse
from pathlib import Path

from abertura import check
from cadastros_piramides import montar_cadastros
from copa_peru import EDICAO

IDS={n:79100+i for i,n in enumerate(EDICAO['clubes'])}
ATLETAS={
    'ADA Cajabamba':[
        (0,'Luis Flores'),(None,'Jeanpool Tingal|Geremi Cavero|Jordan Alaya|Renzo Paredes|Jossimar Serrato|Andry Huaripata|Óscar Roncal|Jovic Navarro|Bruno Merino|Antony Cabanillas|Romel Bravo')],
    'Unión Minas de Pamputa':[
        (0,'Héctor Campos'),(None,'Leonardo De la Cruz|Farik Ventura|Kevin Rossell|Juan Pablo Carranza|José Zurita|Yhedzom Bobadilla|Zé Roberto Rosario|José Racchumick|Lionel Ramirez|Miguel Ramírez')],
    'Viargoca FC':[(0,'Gabriel Cateriano'),(None,'Fabrizzio Cancapa|Jean Pierre Valdivia')],
    'Sociedad Tiro N.° 28':[(None,'Rodrigo Torres')],
    'Bella Esperanza':[(None,'José Cotrina|Jorge Crisanto|Andrés Asín|Hugo Capillo|Jean Bustamante')],
    'Vinicunca FC':[(None,'Raúl Tito|Adderly Guzmán|Edward Cutimbo|Ameth Monteagudo|Rodrigo Tito')],
}
OUTRAS={
    'Viargoca FC':'https://www.atv.pe/noticia/copa-peru-ada-cajabamba-y-viargoca-fc-jugaran-la-final/',
    'Sociedad Tiro N.° 28':'https://www.atv.pe/noticia/copa-peru-ada-cajabamba-y-viargoca-fc-jugaran-la-final/',
    'Vinicunca FC':'https://diariodelcusco.pe/wp-content/uploads/2026/02/El-Diario-05-02-2026.pdf',
}


def montar(candidata,saida):
    times=[{'id':tid,'nome':n,'cidade':EDICAO['clubes'][n][2]} for n,tid in IDS.items()]
    fontes={tid:{'atletas':[{'nome':j,'fonte':OUTRAS.get(n,EDICAO['fontes']['transcricao']),'posicao':p}
                             for p,nomes in ATLETAS.get(n,()) for j in nomes.split('|')]} for n,tid in IDS.items()}
    bases={tid:(228000+(tid-79100)*32,)*2 for tid in IDS.values()}
    indices={tid:1570+tid-79100 for tid in IDS.values()}
    rel=montar_cadastros(candidata/'SiderAddons/livecpk/_FL26Brasil',candidata/'FL26 Mod Studio/FL26ModStudio.exe',
                        saida,times,fontes,pais=151,modelo=73564,bases_atletas=bases,indices_cadastro=indices,
                        federacao='Copa Perú 2026 · LINFA/FPF',rotulo='clubes-copa-peru')
    check(rel['reais']+rel['procedurais']==1150,'Inscrições da Copa Perú incompletas')
    return {k:rel[k] for k in ('cadastrados','reais','procedurais')}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('candidata',type=Path)
    p.add_argument('saida',type=Path)
    a=p.parse_args()
    print(montar(a.candidata.resolve(strict=True),a.saida))
