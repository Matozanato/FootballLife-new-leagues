"""Compõe os campos departamentais de referência de Ayacucho e Tacna."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
import struct

from abertura import check, cid, index, table_dir, validate
from caliente_integrar import PROJECT
from caliente_publicar import conferir, testar as ler_blocos
from copa_peru_carreira import REFERENCIAS, campos_referencia, leitor, testar_leitor, testar as testar_rotas
from copa_peru_locais_clubes import ensaiar, montar as montar_clubes
from pacena import empacotar
from promocional_virada import gravar

AYACUCHO, TACNA = 846, 847
LIGA_AY, LIGA_TA, GRUPO_TA, FINAL_AY, FINAL_TA = 63015, 63014, 63016, 64039, 64040


def receita(raw,rel):
    linhas=raw.decode('utf8').splitlines()
    i,=[i for i,l in enumerate(linhas) if l.startswith('xline fl26_swiss_br_dates ')]
    linhas[i]+=' 63014 2 192 198 63015 2 170 177 63016 3 206 212 220'
    for cid_,reg,final,n,dia,nome in (
        (AYACUCHO,LIGA_AY,FINAL_AY,18,170,'Ayacucho'),
        (TACNA,LIGA_TA,FINAL_TA,6,192,'Tacna'),
    ):
        linhas.extend((
            f'league {reg} cid={cid_} region=96 country=151 conf=4 slot=206 tier=4 '
            f'promote=0 demote=0 clubs={n} legs=2 cal=1 kickoff={dia} name=Copa Perú Departamental · {nome}',
            f'fieldblock {cid_} 2026 {reg} 1 {n} {n}',
            f'lphase {reg} {final} 2',f'lpname {final} {nome} · Eliminatorias',
        ))
        rodadas=rel['mandos'][reg]['mandos']
        g=[reg,n|768,2,sum(map(len,rodadas))]
        g.extend(t for r,pares in enumerate(rodadas,1) for a,b in pares for t in (r,a,b))
        linhas.append('xline fl26_swiss_brgrid '+' '.join(map(str,g)))
    linhas.extend((f'lphase {LIGA_TA} {GRUPO_TA} 5',f'lpname {GRUPO_TA} Tacna · Cuadrangular',
                   'xline fl26_swiss_brregional '+' '.join(map(str,rel['cfg_ayacucho']))))
    linhas.extend('xline fl26_swiss_peru_etapa '+' '.join(map(str,r))
                  for r in REFERENCIAS if r[3] in (LIGA_TA,LIGA_AY))
    sep='\r\n' if b'\r\n' in raw else '\n'
    return (sep.join(linhas)+sep).encode('utf8')


def montar(candidata,palco,fonte,join):
    montar_clubes(candidata,palco)
    rel=ensaiar(palco,fonte)
    db=table_dir(palco)
    nomes=('Competition','CompetitionRegulation','CompetitionEntry')
    co,re,en=[index(db/(k+'.bin'),k) for k in nomes]
    ca,ay=campos_referencia()[3:5]
    check({AYACUCHO,TACNA}.isdisjoint(co) and
          {LIGA_AY,FINAL_AY,LIGA_TA,GRUPO_TA,FINAL_TA}.isdisjoint(re),'Faixa peruana já ocupada')
    modelo=next(v for v in en.values() if cid(v,8,11)==833)
    for k,nome,regs,equipes in (
        (AYACUCHO,'AYACUCHO',((LIGA_AY,62984,18),(FINAL_AY,64008,16)),ay),
        (TACNA,'TACNA',((LIGA_TA,62984,6),(GRUPO_TA,62984,4),(FINAL_TA,64008,2)),ca),
    ):
        row=bytearray(co[833]);row[5],row[7]=k&255,k>>8
        row[8:]=f'PERU_DEPARTAMENTAL_{nome}'.encode().ljust(len(row)-8,b'\0');co[k]=bytes(row)
        for rid,base,n in regs:
            row=bytearray(re[base]);struct.pack_into('<4H',row,0,0,rid,0,0)
            row[8],row[2320]=k&255,k>>8;row[11]=(row[11]&192)|n
            row[20:135]=f'Copa Perú Departamental · {nome.title()}'.encode().ljust(115,b'\0')
            re[rid]=bytes(row)
        ultimo=max(en)
        for i,t in enumerate(equipes,1):
            row=bytearray(modelo);row[8],row[9],row[11]=k&255,i,k>>8
            struct.pack_into('<II',row,0,t,ultimo+i);en[ultimo+i]=bytes(row)
    for nome,tab in zip(nomes,(co,re,en),strict=True):
        p=db/(nome+'.bin');p.write_bytes(empacotar(p,[tab[i] for i in sorted(tab)]))
    p=palco/'fl26world.txt';raw=receita(p.read_bytes(),rel);p.write_bytes(raw)
    return conferir_banco(candidata,palco,fonte,join)


def conferir_banco(candidata,palco,fonte,join):
    s=candidata/'SiderAddons';m=s/'livecpk/_FL26Brasil'
    raw=(palco/'fl26world.txt').read_bytes()
    rel=ensaiar(palco,fonte)
    ca,ay=campos_referencia()[3:5]
    blocos=[[AYACUCHO,2026,LIGA_AY,1,18,18],[TACNA,2026,LIGA_TA,1,6,6]]
    banco=validate(m,palco)
    campos=[ler_blocos(join,palco,[v],s/'modules/brasil_config.lua')[0] for v in blocos]
    check([r[6:] for r in campos]==[ay,ca],'Os campos locais relidos divergem das inscrições')
    leitor_instalavel=leitor((s/'modules/brasil_config.lua').read_bytes())
    testar_leitor(leitor_instalavel)
    from lupa.luajit21 import LuaRuntime
    lua=LuaRuntime();mod=lua.execute(leitor_instalavel)
    parse=lua.eval('function(m,s) return m.parse(s:gmatch("[^\\r\\n]+")) end')
    cfg=parse(mod,raw.decode('utf8'))
    efetivas=[list(t[2].values()) for t in cfg['swiss'].values() if t[1]=='fl26_swiss_peru_etapa']
    check(efetivas==[r for r in REFERENCIAS if r[3] in (LIGA_TA,LIGA_AY)],'Rotas departamentais efetivas divergem')
    clubes=json.loads((palco/'Conferencia/cadastros-clubes-copa-peru-locais.json').read_bytes())
    rel.update({'fonte':str(fonte.relative_to(PROJECT)),'clubes':clubes,'blocos':blocos,
                'rids':[LIGA_TA,LIGA_AY,GRUPO_TA,FINAL_AY,FINAL_TA],'banco':banco['registros'],
                'controles':conferir(fonte/'fl26brasil.dll',raw),'rotas_efetivas':efetivas,'replay':testar_rotas(fonte),
                'limites':['Os calendários e participantes são de referência de 2026.',
                           'Tacna joga seis partidas no quadrangular da carreira. A sexta não foi programada na edição histórica.',
                           'O Fechamento de Tacna usa repescagem por pontos, saldo e gols como projeção.',
                           'As duas rotas estão habilitadas na edição de referência. Carreiras abertas depois das duas '
                           'etapas, sem partidas departamentais, mantêm o campo nacional de referência.']})
    f=palco/'Conferencia/copa-peru-departamentos.json'
    f.write_text(json.dumps(rel,ensure_ascii=False,indent=2)+'\n','utf8')
    return rel


def publicar(candidata,palco,fonte,origem,*,jogadores_conciliados=None):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),'Selecione a candidata')
    s=candidata/'SiderAddons';m=s/'livecpk/_FL26Brasil';dll='fl26brasil.dll'
    caminhos=(s/'modules'/dll,candidata/'FL26 Mod Studio/pack/modules'/dll)
    lua=(s/'modules/brasil_config.lua',candidata/'FL26 Mod Studio/pack/modules/brasil_config.lua')
    check(all(p.read_bytes()==(origem/dll).read_bytes() for p in caminhos),'DLL anterior divergente')
    check(lua[0].read_bytes()==lua[1].read_bytes(),'Leitores Lua divergentes')
    validate(m,palco,jogadores_conciliados=jogadores_conciliados)
    novos={p:(fonte/dll).read_bytes() for p in caminhos}
    loader=leitor(lua[0].read_bytes())
    testar_leitor(loader);novos.update(dict.fromkeys(lua,loader))
    conf=candidata/'Conferencia/ordem2'
    for p in palco.rglob('*'):
        if p.is_file():
            r=p.relative_to(palco)
            novos[conf/p.name if r.parts[0]=='Conferencia' else m/r]=p.read_bytes()
    novos[s/'modules/fl26world.txt']=novos[m/'fl26world.txt']
    rel=json.loads(novos[conf/'copa-peru-departamentos.json'])
    rel['sha256_dll']=sha256(novos[caminhos[0]]).hexdigest()
    rel['sha256_receita']=sha256(novos[m/'fl26world.txt']).hexdigest()
    novos[conf/'copa-peru-departamentos.json']=(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()
    antes={p:p.read_bytes() if p.exists() else None for p in novos}
    return len(gravar({p:x for p,x in novos.items() if x!=antes[p]},antes))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for nome in ('candidata','palco','fonte','join'):
        p.add_argument(nome,type=Path)
    p.add_argument('--publicar',type=Path,metavar='FONTE_ANTERIOR')
    p.add_argument('--conferir',action='store_true')
    a=p.parse_args();c=a.candidata.resolve(strict=True);b=a.palco.resolve();f=a.fonte.resolve(strict=True)
    if a.publicar: print(publicar(c,b,f,a.publicar.resolve(strict=True)))
    elif a.conferir: print(conferir_banco(c,b,f,a.join.resolve(strict=True))['rids'])
    else: print(montar(c,b,f,a.join.resolve(strict=True))['rids'])
