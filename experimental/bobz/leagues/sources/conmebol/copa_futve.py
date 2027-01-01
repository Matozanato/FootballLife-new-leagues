"""Monta as duas edições da Copa Venezuela pelo mesmo CID da copa nacional."""
import argparse
import ctypes
from datetime import date
import json
from pathlib import Path
import struct
from futve import DIR, DATAS, DESVIOS, GRADE, PROJECT, campo, check, index, table_dir, validar_dll
from integrar_piramides import RESERVAS, cid, serializar, u32

COPA=json.loads((DIR/'copa_futve_2026.json').read_bytes())
GRUPO,FINAL,CID=546,20480,444
PREFIXO='xline fl26_swiss_brregional '
LATE=' cupall=1 cuptop=228 cuplow=346 cupn=28'


def ordinal(iso):
    return (date.fromisoformat(iso)-date(2026,1,1)).days


def formato(ano):
    grupos=[[i for i in grupo if ano>2026 or i!=73623] for grupo in COPA['grupos']]
    ids=[i for grupo in grupos for i in grupo]
    datas=[GRUPO,6]
    desvios=[]
    grade=[GRUPO,0x300|len(ids)|(0x400 if len(ids)%2 else 0),6,54 if ano==2026 else 60]
    historicos=set()
    rodadas=COPA['jogos']
    for r in range(1,7):
        partidas=[(ordinal(d),a,b) for n,d,a,b,*_ in rodadas if n==r]
        dia=min(d for d,*_ in partidas)
        datas.append(dia)
        if ano>2026:
            ocupados={i for _,a,b in partidas for i in (a,b)}
            faltou,=set(grupos[0])-{73623}-ocupados
            mandos=(faltou,73623) if (faltou,73623) not in historicos else (73623,faltou)
            partidas.append((dia,*mandos))
        presentes=set()
        for d,a,b in partidas:
            check(a not in presentes and b not in presentes and a!=b and (a,b) not in historicos and
                  any(a in g and b in g for g in grupos),'Partida de grupo inválida')
            presentes.update((a,b))
            historicos.add((a,b))
            grade.extend((r,a,b))
            if d!=dia:
                desvios.extend((GRUPO,a,b,dia,d))
    check(historicos=={(a,b) for g in grupos for a in g for b in g if a!=b},'Grupos incompletos')
    chave=[GRUPO,FINAL,ano,1,datas[2],len(historicos),1,4,len(ids),*ids]
    for data,pares in [('2026-10-21',[(1,16),(2,9),(4,14),(6,11),(7,15),(5,10),(3,13),(8,12)]),
                       ('2026-11-18',[(0x8001,0x8002),(0x8003,0x8004),(0x8005,0x8006),(0x8007,0x8008)]),
                       ('2026-11-25',[(0x8002,0x8001),(0x8004,0x8003)]),
                       ('2026-12-02',[(0x8001,0x8002)])]:
        chave.extend((ordinal(data),0,len(pares)))
        chave.extend(i for p in pares for i in p)
    return grade,datas,desvios,chave


def montar(original):
    linhas=original.decode().splitlines()
    novo=[]
    for ano in (2026,2027):
        grade,datas,desvios,chave=formato(ano)
        novo.extend((GRADE+' '.join(map(str,grade)),PREFIXO+' '.join(map(str,chave))))
    novo+=['lphase 546 20480 2','lpname 546 Fase de grupos','lpname 20480 Fase final']
    existentes=[l for l in linhas if l.startswith((GRADE+'546 ',PREFIXO+'546 ','lphase 546 ','lpname 546 ','lpname 20480 '))]
    check(not existentes or existentes==novo,'Configuração anterior da Copa Venezuela desconhecida')
    i,=[i for i,l in enumerate(linhas) if l.startswith('league 228 ')]
    check(' cup=546 ' in linhas[i] and (LATE in linhas[i] or existentes),'Inscrição nacional não reconhecida')
    linhas[i]=linhas[i].replace(LATE,'')
    # Sem cuptop/cuplow e sem above, a elite deixa o ingresso inteiramente a cargo de brregional.
    check(all(k not in linhas[i] for k in (' cuptop=',' cuplow=',' above=',' cupall=',' cupn=')),
          'O mesmo campo tem duas origens')
    _,datas,desvios,_=formato(2026)
    for pref,extra in ((DATAS,datas),(DESVIOS,desvios)):
        i,=[i for i,l in enumerate(linhas) if l.startswith(pref)]
        nums=list(map(int,linhas[i][len(pref):].split()))
        if pref==DATAS:
            blocos=[]
            j=0
            while j<len(nums):
                tam=2+nums[j+1]
                check(j+tam<=len(nums),'Calendário truncado')
                if nums[j]==GRUPO:
                    blocos+=nums[j:j+tam]
                j+=tam
        else:
            blocos=[n for j in range(1,len(nums),5) if nums[j]==GRUPO for n in nums[j:j+5]]
        check(blocos==extra if existentes else not blocos,'Datas da Copa Venezuela divergentes')
        if not existentes and extra:
            linhas[i]+=' '+' '.join(map(str,extra))
    if not existentes:
        linhas+=novo
    sep='\r\n' if b'\r\n' in original else '\n'
    return (sep.join(linhas)+sep).encode()


def integrar(alvo):
    alvo=alvo.resolve(strict=True)
    check(alvo.is_relative_to(PROJECT/'.work') or
          (alvo.parent==PROJECT/'entregas' and alvo.name.startswith('Ordem 2')), 'Selecione uma candidata de desenvolvimento')
    mod=alvo/'SiderAddons/modules'
    mundo=alvo/'SiderAddons/livecpk/_FL26Brasil'
    receita=mod/'fl26world.txt'
    raw=receita.read_bytes()
    check(raw==(mundo/'fl26world.txt').read_bytes(),'Receitas divergentes')
    texto=montar(raw)
    check(any(l.startswith(GRADE+'228 ') for l in texto.decode().splitlines()),'Integre a grade da elite antes da copa')
    db=table_dir(mundo)
    arq=db/'CompetitionRegulation.bin'
    regs=index(arq,'CompetitionRegulation')
    origem=regs[GRUPO]
    check(cid(origem,8,2320)==CID and 19456 not in regs,'Par da Copa Venezuela ocupado')
    grupo=bytearray(origem)
    grupo[:20]=regs[228][:20]
    grupo[:8]=struct.pack('<4H',0,GRUPO,0,0)
    grupo[8],grupo[2320]=CID&255,CID>>8
    grupo[11]=(grupo[11]&0xc0)|19
    final=bytearray(regs[720])
    final[:8]=struct.pack('<4H',0,FINAL,0,0)
    final[8],final[2320]=CID&255,CID>>8
    final[11]=(final[11]&0xc0)|16
    flags=struct.unpack_from('<I',final,16)[0]
    struct.pack_into('<I',final,16,(flags & ~((1<<24)|(1<<25))) | (1<<27))
    for o in (0x14,0x4b2):
        final[o:o+10*115]=origem[o:o+10*115]
    check((origem[9]==3 and (origem[11]&63)==28 and FINAL not in regs) or
          (origem==grupo and regs.get(FINAL)==final),'Registro esportivo inesperado')
    regs[GRUPO],regs[FINAL]=grupo,final
    arquivos={arq:serializar(arq,(regs[i] for i in sorted(regs)))}
    arq=db/'CompetitionEntry.bin'
    inscritos=list(index(arq,'CompetitionEntry').values())
    linhas,antes=campo(inscritos,CID)
    ids=formato(2026)[3][9:28]
    if antes!=ids:
        _,elite=campo(inscritos,236);_,inferior=campo(inscritos,339)
        check(len(antes)==28 and set(antes)==set(elite+inferior)-RESERVAS,'Inscritos anteriores da Copa divergem')
        campos={u32(l,4):i for l,i in zip(linhas,ids)}
        remover={u32(l,4) for l in linhas[len(ids):]}
        inscritos=[struct.pack('<I',campos[u32(l,4)])+l[4:] if u32(l,4) in campos else l
                   for l in inscritos if u32(l,4) not in remover]
    arquivos[arq]=serializar(arq,inscritos)
    arquivos.update(dict.fromkeys([receita,mundo/'fl26world.txt'],texto))
    dll=ctypes.CDLL(str(mod/'fl26brasil.dll'))
    for ano in (2026,2027):
        v=formato(ano)[3]
        check(dll.fl26_swiss_brregional((ctypes.c_uint32*len(v))(*v),len(v))==4,'A DLL não aceitou a Copa')
    controles=validar_dll(mod/'fl26brasil.dll',texto)
    for p,b in arquivos.items():
        if p.read_bytes()!=b:
            tmp=p.with_suffix('.copa.tmp');tmp.write_bytes(b);tmp.replace(p)
    return {'grupos_2026':19,'grupos_2027_projetados':20,'diretos':8,'fases':4,'controles':controles}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('candidata',type=Path)
    print(integrar(p.parse_args().candidata))
