"""Integra as grades regulares da Liga e do Torneo BetPlay publicadas pela DIMAYOR."""
import argparse
from collections import Counter
from datetime import date
import json
from pathlib import Path
from futve import DIR, PROJECT, campo, check, index, mesclar_grade, table_dir, validar_dll


DADOS=json.loads((DIR/'betplay_2026.json').read_bytes())
EDICOES={168:('A1',),169:('A2',),340:('B1','B2')}
ORIGEM=date(2026,1,1)


def ordinal(iso):
    return (date.fromisoformat(iso)-ORIGEM).days


def regulamento(rid,inscritos):
    nomes=EDICOES[rid];n=16 if rid==340 else 20
    check(len(inscritos)==len(set(inscritos))==n,'Número de inscritos divergente')
    grade=[rid,0x100|(0x200 if len(nomes)==2 else 0)|n,(n-1)*len(nomes),n*(n-1)*len(nomes)//2]
    datas=[rid,grade[2]];ajustes=[];pares=set()
    for semestre,t in enumerate(nomes):
        tabela={k:[0]*7 for k in inscritos}
        jogos=DADOS[t]['jogos']
        for j in range(1,n):
            rodada=[(ordinal(d),h,a,x,y) for k,d,h,a,x,y in jogos if k==j]
            check(Counter(c for _,h,a,_,_ in rodada for c in (h,a))==Counter(inscritos),f'Inscritos da rodada {t}/{j} divergem')
            momentos=sorted(d for d,*_ in rodada)
            base=momentos[len(momentos)//2]
            # A quinta rodada foi adiada em ambos os torneios pela emergência de agosto de 2026.
            # A data entre a 4ª e a 6ª mantém a ordem do molde anual. Em 2026 cada jogo usa a data real.
            if j==5 and t in ('A2','B2'):
                base=ordinal('2026-08-15' if t=='A2' else '2026-08-22')
            check(len(datas)==2 or base>datas[-1],f'Calendário fora de ordem em {t}/{j}')
            datas.append(base)
            for dia,h,a,x,y in rodada:
                check(h!=a and (h,a) not in pares and (semestre or (a,h) not in pares),'Duelo duplicado')
                pares.add((h,a));grade.extend((j+semestre*(n-1),h,a))
                if dia!=base:ajustes.extend((rid,h,a,base,dia))
                for c,gf,gc in ((h,x,y),(a,y,x)):
                    tab=tabela[c]
                    tab[0]+=3 if gf>gc else int(gf==gc);tab[1]+=1
                    tab[2 if gf>gc else 3 if gf==gc else 4]+=1;tab[5]+=gf;tab[6]+=gc
        check(tabela=={c:est for c,*est in DADOS[t]['tabela']},f'Pontos ou gols divergentes em {t}')
    check(len(pares)==grade[3] and (rid!=340 or all((v,h) in pares for h,v in pares)),f'Grade incompleta {rid}')
    return grade,datas,ajustes


def integrar(alvo):
    alvo=alvo.resolve(strict=True)
    check(alvo.is_relative_to(PROJECT/'.work') or
          (alvo.parent==PROJECT/'entregas' and alvo.name.startswith('Ordem 2')),'Selecione uma cópia de desenvolvimento')
    mundo=alvo/'SiderAddons/livecpk/_FL26Brasil';mod=alvo/'SiderAddons/modules'
    arquivos=[mod/'fl26world.txt',mundo/'fl26world.txt']
    db=table_dir(mundo);inscritos=list(index(db/'CompetitionEntry.bin','CompetitionEntry').values())
    texto=arquivos[0].read_bytes()
    check(texto==arquivos[1].read_bytes(),'Receitas divergentes')
    estatisticas={}
    for rid in EDICOES:
        _,ids=campo(inscritos,226 if rid==340 else 122)
        grade,datas,desvios=regulamento(rid,ids)
        texto=mesclar_grade(texto,rid,grade,datas,desvios,adaptar_rcal=rid==340)
        estatisticas[rid]={'jogos':grade[3],'rodadas':grade[2],'datas_individuais':len(desvios)//5}
    controles=validar_dll(mod/'fl26brasil.dll',texto)
    for p in arquivos:
        if p.read_bytes()!=texto:
            tmp=p.with_suffix('.betplay.tmp');tmp.write_bytes(texto);tmp.replace(p)
    return {'colombia':estatisticas,'receita_completa':controles}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('candidata',type=Path)
    print(json.dumps(integrar(p.parse_args().candidata),indent=2,ensure_ascii=False))
