"""Completa as vagas após a conciliação do elenco, com a convenção dos estaduais."""
from collections import Counter
from itertools import product
from random import Random
import struct

from abertura import check
from bezinha.montar import bits, fixed, normalizar, texto

TAG=' (p)'
# A referência dos novos clubes da ordem 2 é de 23 inscrições.
POSICOES=(0,0,1,1,1,1,2,2,3,3,4,4,5,5,5,6,7,8,9,10,11,12,12)


def banco_nomes(jogadores,pais):
    ocupados=set()
    prenomes=set()
    sobrenomes=set()
    for r in jogadores.values():
        for off in (68,129,190,251):
            nome=texto(r,off,61)
            if nome:
                ocupados.add(normalizar(nome.removesuffix(TAG)))
        if bits(r,233,9)!=pais:
            continue
        nome=texto(r,68,61)
        partes=nome.split()
        if len(partes)>=2 and not nome.endswith(TAG) and all(len(x)>2 and x.isalpha() for x in (partes[0],partes[-1])):
            prenomes.add(partes[0].title())
            sobrenomes.add(partes[-1].title())
    check(prenomes and sobrenomes,'País sem nomes de referência')
    return sorted(prenomes),sorted(sobrenomes),ocupados


def gerar_dados(tid,posicoes_reais,nomes,limite=23):
    """Retorna (nome marcado, posição PES); passe o mesmo banco de nomes aos clubes."""
    prenomes,sobrenomes,ocupados=nomes
    rng=Random(tid)
    atual=Counter(posicoes_reais)
    alvo=Counter(POSICOES)
    faltam=max(0,limite-sum(atual.values()),2-atual[0])
    check(sum(atual.values())+faltam<=45,'Elenco excede o limite de inscrição')
    registros=[]
    for _ in range(faltam):
        pos=0 if atual[0]<2 else min(range(1,13), key=lambda p:(atual[p]/alvo[p],p))
        for tentativa in range(129):
            if tentativa==128:
                opcoes=product(prenomes,sobrenomes)
            else:
                opcoes=[(rng.choice(prenomes),rng.choice(sobrenomes))]
            nome=next((f'{p} {s}' for p,s in opcoes if normalizar(f'{p} {s}') not in ocupados
                       and len((f'{p} {s}'+TAG).encode())<61),None)
            if nome:break
        check(nome,'Nomes disponíveis esgotados')
        ocupados.add(normalizar(nome))
        atual[pos]+=1
        registros.append((nome+TAG,pos))
    return registros


def registro(modelo,pid,nome,editor):
    """Mesmas variações e limites do gerador dos estaduais; modelo da posição e do país."""
    check(0<pid<=262143 and nome.endswith(TAG) and len(nome.encode())<61,'Identidade procedural inválida')
    rng=Random(pid)
    row=bytearray(modelo)
    struct.pack_into('<I',row,8,pid)
    for off in (68,129,190,251):fixed(row,off,61,nome.encode())
    variacoes={'Age':(3,17,39),'Height (cm)':(5,160,205),'Weight (kg)':(5,55,108)}
    variacoes.update({k:(3,40,99) for k,(_,nbits,base) in editor.FIELDS.items() if (nbits,base)==(6,40)})
    for campo,(delta,lo,hi) in variacoes.items():
        v=editor.getf(modelo,campo)+rng.randint(-delta,delta)
        editor.setf(row,campo,min(max(v,lo),hi))
    return bytes(row)
