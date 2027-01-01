"""Compõe a Copa Paceña no CID 436 da cópia de desenvolvimento."""
import argparse
from collections import Counter
import ctypes
from datetime import date
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import zlib

from auditar import DIR, PROJECT, RECIPE, cid, index, table_dir, u32
from grades import DATAS, DESVIOS, GRADE, gerar, validar_dll

COPA = json.loads((DIR/'copa_bolivia_2026.json').read_text('utf8'))
LIGA = json.loads((DIR/'liga_bolivia_2026.json').read_text('utf8'))
GRUPO, FINAL, CID = 538, 4096, 436
ORIGEM_DLL = '43b7352cd302fde6c45c31dff498a9c0c3a5a98801162012211e5739bfedc41d'
ZIG = PROJECT/'.work/zig-0.15.2/ziglang/zig.exe'


def sha(dados):
    return hashlib.sha256(dados).hexdigest()


def preparar_dll(destino, adicionais=()):
    destino.mkdir(parents=True, exist_ok=True)
    fonte = destino/'brasil'
    shutil.copytree(PROJECT/'framework/src/brasil', fonte)
    capacidade = DIR.parent/'capacidade'
    shutil.copyfile(capacidade/'regulamentos.h', fonte/'regulamentos.h')
    def aplicar(patch):
        subprocess.run(['git','apply','--no-index','--whitespace=error',patch.resolve()],cwd=fonte,check=True)
    def compilar():
        subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s',
                        '-o','fl26brasil.dll','fl26swiss.c','-lkernel32'],cwd=fonte,check=True)
        return (fonte/'fl26brasil.dll').read_bytes()
    aplicar(capacidade/'bezinha-grade.patch')
    if sha(compilar()) != ORIGEM_DLL:
        raise ValueError('A fonte de controle não reproduziu a DLL da Ordem 1')
    for arquivo in (DIR/'paceña.patch', *adicionais):
        aplicar(arquivo)
    return compilar()


def ordinal(d):
    return (date.fromisoformat(d) - date(2026,1,1)).days


def configurar():
    grupos=COPA['grupos']
    times={i for g in grupos for i in g}
    if len(times)!=16 or len(grupos)!=4 or any(len(g)!=4 for g in grupos):
        raise ValueError('Grupos da Copa Paceña inválidos')
    jogos=COPA['jogos']
    grade=[GRUPO,0x300|16,8,64]
    datas=[GRUPO,8]
    desvios=[]
    adversarios=set()
    for r in range(1,15):
        rodada=[(ordinal(d),a,b) for n,d,a,b,*_ in jogos if n==r]
        dias=sorted(d for d,_,_ in rodada)
        base=dias[0]  # dia de abertura de cada rodada
        if r<=8:
            if Counter(t for _,a,b in rodada for t in (a,b))!=Counter(times):
                raise ValueError(f'Campo repetido ou ausente na rodada {r}')
            datas.append(base)
            for _,a,b in rodada:
                mesmo=any(a in g and b in g for g in grupos)
                if mesmo==(r in (2,4)) or (a,b) in adversarios:
                    raise ValueError(f'Clássico ou mando incorreto em {r}')
                adversarios.add((a,b))
                grade.extend((r,a,b))
        for d,a,b in rodada:
            if d!=base:
                desvios.extend((GRUPO if r<=8 else FINAL,a,b,base,d))
    if len(adversarios)!=64 or any((b,a) not in adversarios for a,b in adversarios):
        raise ValueError('Falta uma partida de volta nos grupos')
    chave=[GRUPO,FINAL,2026,2,datas[2],64,4,3]
    for g in grupos:chave.extend([4,*g])
    for rodada,pares in [(9,[(1,770),(513,258),(257,514),(769,2)]),
                          (11,[(32769,32770),(32771,32772)]),(13,[(32769,32770)])]:
        d1,d2=[min(ordinal(j[1]) for j in jogos if j[0]==r) for r in (rodada,rodada+1)]
        chave.extend((d1,d2,len(pares)))
        for a,b in pares:chave.extend((a,b))
    return grade,datas,desvios,chave


def montar_receita(original):
    grade,datas,desvios,chave=configurar()
    elite=[t for grupo in COPA['grupos'] for t in grupo]
    grade_liga,datas_liga,ajustes_liga=gerar(223,elite,LIGA['rodadas'],16,
            {8:ordinal('2026-05-16'),9:ordinal('2026-05-23'),10:ordinal('2026-05-30')})
    texto=original.decode('utf8').splitlines()
    if any(l.startswith((GRADE+'538 ', GRADE+'223 ', 'lphase 538 ')) for l in texto):
        raise ValueError('O RID boliviano já possui configuração de fases')
    if not any(l.startswith('league 223 ') and ' cup=538 ' in l and ' cuplow=0 cupn=16 ' in l for l in texto):
        raise ValueError('A inscrição da copa deve vir dos 16 da elite')
    def valores(it):return ' '.join(map(str,it))
    for pref,extra in ((DATAS,datas_liga+datas),(DESVIOS,ajustes_liga+desvios)):
        pos=[i for i,l in enumerate(texto) if l.startswith(pref)]
        if len(pos)!=1:raise ValueError('Diretiva divergente: '+pref)
        texto[pos[0]]+=' '+valores(extra)
    texto.extend([GRADE+valores(grade_liga),GRADE+valores(grade),'xline fl26_swiss_brregional '+valores(chave),
                  f'lphase {GRUPO} {FINAL} 2',f'lpname {FINAL} Fase final'])
    nl='\r\n' if b'\r\n' in original else '\n'
    return (nl.join(texto)+nl).encode('utf8')


def empacotar(path,linhas):
    dados=b''.join(linhas)
    cab=path.read_bytes()[:8]
    if cab[3:]!=b'WESYS':return dados
    z=zlib.compress(dados)
    return cab+struct.pack('<II',len(z),len(dados))+z


def montar_banco(mundo):
    db=table_dir(mundo)
    arq=db/'CompetitionRegulation.bin'
    regs=index(arq,'CompetitionRegulation')
    if FINAL in regs or FINAL-1024 in regs:raise ValueError('Par do mata-mata boliviano ocupado')
    modelo,origem=regs[223],regs[GRUPO]
    if cid(origem,8,2320)!=CID or origem[9]!=3 or modelo[9]!=4:
        raise ValueError('Regulamento boliviano é de outra edição')
    grupo=bytearray(origem)
    grupo[:20]=modelo[:20]
    grupo[:8]=struct.pack('<4H',0,GRUPO,0,0)
    grupo[8],grupo[2320]=CID&255,CID>>8
    regs[GRUPO]=grupo
    final=bytearray(regs[13])
    final[2:4]=FINAL.to_bytes(2,'little')
    for inicio in (0x14, 0x4b2):
        final[inicio:inicio+10*0x73]=origem[inicio:inicio+10*0x73]
    final[8],final[2320]=CID&255,CID>>8
    # O template nativo determina oito vagas, como as quartas da edição.
    if final[9]!=3 or final[11]&63!=8:raise ValueError('Template de quartas incompatível')
    regs[FINAL]=final
    alterados={arq:empacotar(arq,[regs[k] for k in sorted(regs)])}
    arq=db/'CompetitionEntry.bin'
    entradas=index(arq,'CompetitionEntry')
    elite=[u32(e,0) for e in entradas.values() if cid(e,8,11)==221]
    if set(elite)!={i for g in COPA['grupos'] for i in g} or len(elite)!=16:
        raise ValueError('Abertura da elite difere dos participantes da Copa de 2026')
    copa=[(k,e) for k,e in entradas.items() if cid(e,8,11)==CID]
    if len(copa)!=32 or set(elite)!={u32(e,0) for _,e in copa if u32(e,0) in elite}:
        raise ValueError('Inscrições antigas da copa boliviana divergentes')
    ordem=0
    for k,e in copa:
        if u32(e,0) in elite:
            ordem+=1
            row=bytearray(e);row[9]=ordem;entradas[k]=row
        else:del entradas[k]
    alterados[arq]=empacotar(arq,entradas.values())
    return alterados


def integrar(candidata,dll,esperado):
    candidata=Path(candidata);sider=candidata/'SiderAddons'
    mundo=sider/'livecpk/_FL26Brasil'
    alvos=(sider/'modules/fl26brasil.dll',candidata/'FL26 Mod Studio/pack/modules/fl26brasil.dll')
    provada=dll.read_bytes()
    if sha(provada)!=esperado or not all(sha(p.read_bytes())==ORIGEM_DLL for p in alvos):
        raise ValueError('DLL de origem ou de destino não coincide com a prova de compilação')
    receitas=(sider/'modules'/RECIPE,mundo/RECIPE)
    original=receitas[0].read_bytes()
    if original!=receitas[1].read_bytes():raise ValueError('Receitas divergentes antes da copa')
    texto=montar_receita(original)
    controles=validar_dll(dll,texto)
    reg=ctypes.CDLL(str(dll.resolve())).fl26_swiss_brregional
    reg.argtypes=(ctypes.POINTER(ctypes.c_uint32),ctypes.c_int)
    for linha in texto.decode('utf8').splitlines():
        if not linha.startswith('xline fl26_swiss_brregional '):continue
        vals=list(map(int,linha.split()[2:]))
        if reg((ctypes.c_uint32*len(vals))(*vals),len(vals)) != max(1,vals[7]):
            raise ValueError(f'O regulamento {vals[:2]} foi recusado')
    arquivos=montar_banco(mundo)
    arquivos.update(dict.fromkeys(receitas,texto));arquivos.update(dict.fromkeys(alvos,provada))
    antes={p:p.read_bytes() for p in arquivos}
    gravados=[]
    try:
        for p,buf in arquivos.items():
            with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
                f.write(buf)
            tmp=Path(f.name)
            try:tmp.replace(p)
            finally:tmp.unlink(missing_ok=True)
            gravados.append(p)
    except OSError:
        for p in gravados:p.write_bytes(antes[p])
        raise
    return {'cid':CID,'grupo':GRUPO,'mata_mata':FINAL,'jogos':78,'grupos':COPA['grupos'],
            'liga':{'rid':223,'jogos':240,'rodadas':30,'ultima_rodada_projetada':LIGA['data_projetada_rodada_30']},
            'controles_dll':controles,'sha256_dll':esperado,
            'sha256':{str(p.relative_to(candidata)):sha(b) for p,b in arquivos.items()}}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidata',type=Path)
    parser.add_argument('dll',type=Path)
    parser.add_argument('sha256')
    args=parser.parse_args()
    print(json.dumps(integrar(args.candidata,args.dll,args.sha256),ensure_ascii=False,indent=2))
