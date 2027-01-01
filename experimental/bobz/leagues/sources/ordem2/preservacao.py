"""Compara o conteúdo integral das duas candidatas portáteis."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
import json
import os
from pathlib import Path
import sys


def listar(raiz):
    return {str(Path(pasta,nome).relative_to(raiz)) for pasta,_,nomes in os.walk(raiz) for nome in nomes}


def digest(p):
    with p.open('rb') as f:
        return file_digest(f,'sha256').hexdigest()


def conferir(antes,depois,saida):
    a,b=listar(antes),listar(depois)
    # O relatório declara a própria exclusão para permitir repetir a mesma conferência.
    b.discard(str(saida.relative_to(depois)))
    alterados={}
    iguais=0
    def comparar(rel):
        x=digest(antes/rel) if rel in a else None
        y=digest(depois/rel) if rel in b else None
        return rel,x,y
    with ThreadPoolExecutor(6) as pool:
        for rel,x,y in pool.map(comparar,sorted(a|b),buffersize=96):
            if x==y:
                iguais+=1
            else:
                alterados[rel]=[x,y]
    return {'origem':antes.name,'destino':depois.name,'excluido':str(saida.relative_to(depois)),
            'originais':len(a),'atuais_sem_relatorio':len(b),'iguais_em_sha256':iguais,
            'adicionados':len(b-a),'removidos':sorted(a-b),'diferencas_antes_depois':alterados}


if __name__=='__main__':
    anterior,atual=map(lambda s:Path(s).resolve(strict=True),sys.argv[1:])
    if anterior==atual or not atual.name.startswith('Ordem 2') or not anterior.name.startswith('Ordem 1'):
        raise ValueError('Selecione a Ordem 1 como origem e a Ordem 2 como destino')
    saida=atual/'Conferencia/ordem2/preservacao.json'
    dados=conferir(anterior,atual,saida)
    saida.write_text(json.dumps(dados,indent=1,ensure_ascii=False)+'\n','utf8')
    print({k:v for k,v in dados.items() if k!='diferencas_antes_depois'})
    if dados['removidos']:
        raise ValueError('Arquivos da candidata anterior ausentes')
