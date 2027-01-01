"""Instala o regulamento e a receita do Reducido sobre uma candidata com o módulo correspondente."""
import argparse
import ctypes
import hashlib
from datetime import date
from pathlib import Path
import struct
import sys
from integrar_piramides import ORIGEM, PROJECT, campo, check, cid, index, serializar, table_dir

sys.path.insert(0, str(PROJECT / "framework"))
from editor_modules import EditorModules

NOME = "Primera B Metropolitana - Reducido"
RID1359_PRIMEIRA_BANCADA = "3d50d77173b2f6a2cc96a0b44f7f4d71dc4e05a99684f05a67be2ccc8aa19b29"


def jornadas():
    datas = {2: [14,21,28], 3: [3,7,14,21,28], 4: [4,11,14,18,25],
             5: [2,9,16,23,30], 6: [6,13,20,27], 7: [4,11,14,18,25],
             8: [1,8,15,22,25,29], 9: [5,12,19,26], 10: [3,10,17,24,31]}
    return [(date(2026,m,d)-date(2026,1,1)).days for m,dias in datas.items() for d in dias]


def formato(ids):
    return [335,1359,2026,2,jornadas()[0],462,1,3,22,*ids,
            310,317,4,2,9,3,8,4,7,5,6,
            324,331,0x1000 | 2,0x8001,0x8004,0x8002,0x8003,
            338,345,0x1000 | 1,0x8001,0x8002]


def receita_reducido(raw, spec):
    sep="\r\n" if b"\r\n" in raw else "\n"
    linhas=raw.decode().splitlines()
    old="rcal 335 51 339 0 0 96 16"
    new="rcal 335 44 303 0 0 32 2"
    check(linhas.count(old)+linhas.count(new)==1,"Calendário-base inesperado na B Metropolitana")
    if old in linhas:
        linhas[linhas.index(old)]=new
    prefixo="xline fl26_swiss_br_dates "
    encontrados=[i for i,l in enumerate(linhas) if l.startswith(prefixo)]
    check(len(encontrados)==1,"Registro de datas nacionais divergente")
    i=encontrados[0]
    nums=list(map(int,linhas[i][len(prefixo):].split()))
    p=0
    existentes=[]
    while p<len(nums):
        check(p+2<=len(nums) and 0<nums[p+1]<=52 and p+2+nums[p+1]<=len(nums),"Calendário truncado")
        if nums[p]==335:
            existentes.append(nums[p+2:p+2+nums[p+1]])
        p+=2+nums[p+1]
    dias=jornadas()
    check(not existentes or existentes==[dias],"Dois calendários para a B Metropolitana")
    if not existentes:
        linhas[i]+=" 335 42 "+" ".join(map(str,dias))
    entradas="335:2,335:9,335:3,335:8,335:4,335:7,335:5,335:6"
    for chave, linha in [
        ("xline fl26_swiss_brregional 335 ", "xline fl26_swiss_brregional "+" ".join(map(str,spec))),
        ("poff 1359 ",f"poff 1359 up=334 low=335 hold=335:2 entry={entradas}"),
        ("lphase 335 1359 ","lphase 335 1359 2"), ("lpname 1359 ","lpname 1359 Reducido")]:
        prévias=[l for l in linhas if l.startswith(chave)]
        check(prévias in ([],[linha]),f"Diretiva de outra versão: {chave}")
        if not prévias: linhas.append(linha)
    return (sep.join(linhas)+sep).encode()


def integrar_reducido(alvo):
    alvo=alvo.resolve(strict=True)
    check(alvo.is_relative_to(PROJECT/'.work') or
          (alvo.parent==PROJECT/'entregas' and alvo.name.startswith('Ordem 2')), "Destino de desenvolvimento esperado")
    sider=alvo/'SiderAddons'
    mundo=sider/'livecpk/_FL26Brasil'
    db=table_dir(mundo)
    reg=db/'CompetitionRegulation.bin'
    registros=index(reg,'CompetitionRegulation')
    original=registros[335]
    check(cid(original,8,2320)==220 and original[11]&63==22, "B Metropolitana incompatível")
    dados=bytearray(registros[720])
    check(dados[9]==3 and dados[11]&63==4,"Modelo de mata-mata incompatível")
    struct.pack_into("<H",dados,2,1359)
    dados[8],dados[2320]=220,0
    dados[11]=dados[11]&0xc0 | 8
    regras=struct.unpack_from("<I",dados,16)[0]
    struct.pack_into("<I",dados,16,(regras & ~((1<<24)|(1<<25))) | (1<<27))
    loader=EditorModules(ORIGEM/'FL26 Mod Studio/FL26ModStudio.exe')
    sys.meta_path.insert(0,loader)
    try:
        import mkleague as mk
        mk.put_names(dados,0,NOME)
        check(all(dados[mk.name_at(i):mk.name_at(i)+mk.NAME_SLOT].split(b'\0',1)[0]==NOME.encode()
                  for i in range(20)), "Nome do Reducido incompleto")
    finally:
        sys.meta_path.remove(loader)
    check(dados[1170:1202]==registros[720][1170:1202] and cid(dados,8,2320)==220,
          "Metadados entre blocos de nomes ou CID divergentes")
    anterior=registros.get(1359)
    check(anterior is None or anterior==dados or hashlib.sha256(anterior).hexdigest()==RID1359_PRIMEIRA_BANCADA,
          "RID secundário 1359 ocupado")
    registros[1359]=dados
    ids=campo(list(index(db/'CompetitionEntry.bin','CompetitionEntry').values()),220)[1]
    spec=formato(ids)
    stage=ctypes.CDLL(str(sider/'modules/fl26brasil.dll'))
    buf=(ctypes.c_uint32*len(spec))(*spec)
    check(stage.fl26_swiss_brregional(buf,len(spec))>0, "O módulo regional instalado não aceita o Reducido de 462 jogos")
    receitas=[mundo/'fl26world.txt',sider/'modules/fl26world.txt']
    texto=receita_reducido(receitas[0].read_bytes(),spec)
    check(texto==receita_reducido(receitas[1].read_bytes(),spec),"Receita Sider/LiveCPK divergente")
    for path,conteudo in [(reg,serializar(reg,[registros[i] for i in sorted(registros)])),
                          (receitas[0],texto),(receitas[1],texto)]:
        if path.read_bytes()!=conteudo:
            tmp=path.with_suffix(path.suffix+'.reducido.tmp')
            tmp.write_bytes(conteudo)
            tmp.replace(path)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('candidata',type=Path)
    integrar_reducido(p.parse_args().candidata)
