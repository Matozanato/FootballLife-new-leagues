"""Inscrições e grades das séries A da Copa Nacional de Clubes do Interior."""
from datetime import date
from ofi import OFI,abertura,classificar,equipes
from divisional_d import ordinal

A,CHAVE_A=50176,51200
B,CHAVE_B=52224,53248
CIDA,CIDB=826,827


def campo_a(projetar):
    grupos={s:[] for s in 'ABCDEFGH'}
    for jogo in OFI['jogos']['A']:
        if jogo['fase']!='grupos':continue
        for tid in (jogo['local'],jogo['visitante']):
            if tid not in grupos[jogo['serie']]:grupos[jogo['serie']].append(tid)
    if not projetar:return grupos
    r=classificar()
    vagas=abertura(r['A']['copa_auf_e_permanencia'],r['B']['semifinalistas'],OFI['vagas_departamentais_projetadas_2027'])
    # Preserva os adversários de cada região onde couber e aproxima os substitutos
    # do local da vaga perdida. A OFI ainda fará o sorteio de 2027.
    substitutos={78820:78884,78800:78836,78819:78849,78821:78873,78801:78850,78826:78874,78815:78872}
    velho={t for g in grupos.values() for t in g}
    if set(substitutos)!=velho-set(vagas) or set(substitutos.values())!=set(vagas)-velho:
        raise ValueError((velho-set(vagas),set(vagas)-velho))
    return {s:[substitutos.get(t,t) for t in g] for s,g in grupos.items()}


def config_a(projetar=True):
    real=campo_a(False)
    grupos=campo_a(projetar)
    troca={a:b for s in real for a,b in zip(real[s],grupos[s],strict=True)}
    primeiro=ordinal('2026-05-08') if projetar else ordinal('2026-05-09')
    grade=[A,32|256|512,6,96]
    for j in sorted((j for j in OFI['jogos']['A'] if j['fase']=='grupos'),
                    key=lambda j:(j['rodada'],j['serie'],j['local'])):
        grade.extend((j['rodada'],troca[j['local']],troca[j['visitante']]))
    datas=[A,6,*(primeiro+7*i for i in range(6))]
    # 2027 inicia 8/9 de maio. As datas posteriores usam os intervalos de 2026.
    chave=[A,CHAVE_A,2026,2,primeiro,96,8,4]
    for g in grupos.values():chave.extend((4,*g))
    cruzamentos=[(i*256+1,(i^1)*256+2) for i in range(8)]
    if not projetar:
        # O comunicado oficial de junho programou 1C–1D e 2C–2D nesta edição.
        cruzamentos[2:4]=[(2*256+1,3*256+1),(2*256+2,3*256+2)]
    for fase,pares in enumerate((cruzamentos,[(1,8),(2,7),(3,6),(4,5)],[(1,4),(2,3)],[(1,2)])):
        dia=primeiro+42+14*fase
        chave.extend((dia,dia+7,len(pares)|0x1000))
        for a,b in pares:chave.extend((a|(32768 if fase else 0),b|(32768 if fase else 0)))
    return grupos,grade,datas,chave


def receita_a(original):
    grupos,grade,datas,chave=config_a()
    linhas=original.decode('utf8').splitlines()
    if any(l.startswith(f'league {A} ') for l in linhas):raise ValueError('OFI A já inscrita')
    i,=[i for i,s in enumerate(linhas) if s.startswith('xline fl26_swiss_br_dates ')]
    numeros=lambda v:' '.join(map(str,v))
    linhas[i]+=' '+numeros(datas)
    linhas.extend([f'league {A} cid={CIDA} region=97 country=152 conf=4 slot=207 tier=5 promote=0 demote=0 clubs=32 legs=2 cal=1 kickoff={datas[2]} name=Copa Nacional de Clubes A',
                   'xline fl26_swiss_brgrid '+numeros(grade),'xline fl26_swiss_brregional '+numeros(chave),
                   f'lphase {A} {CHAVE_A} 2',f'lpname {CHAVE_A} Copa Nacional de Clubes A - Fase final'])
    nl='\r\n' if b'\r\n' in original else '\n'
    return (nl.join(linhas)+nl).encode('utf8')
