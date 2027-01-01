"""Prova os campos de referência do Regional Amateur 2027 nos oito RIDs instalados."""
import argparse
from collections import Counter, defaultdict
from ctypes import WinDLL, c_int, c_uint32
from fractions import Fraction
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from capacidade import check
from abertura_argentina import conferir
from caliente_integrar import ZIG
from selecoes_regionais_integrar import trocar
from interface import REGIOES
from promocional_virada import grade_circular

RIDS=tuple(range(33792,48129,2048))
FONTE='https://afacffa.com.ar/novedades-del-encuentro-de-dirigentes-los-principales-anuncios-para-el-futbol-del-interior/'


def montar(zonas,inscritos,interior):
    inscritos=set(inscritos);interior=set(interior)
    mapa={t:z['regiao'] for z in zonas for t in z['inscritos']}
    check(inscritos<=mapa.keys() and not inscritos&interior,'Regional e Interior têm inscrição incompatível')
    grupos=defaultdict(list);isolados=defaultdict(list)
    for z in zonas:
        r=z['regiao']
        times=[t for t in z['inscritos'] if t in inscritos]
        if len(times)>=2:
            grupos[r].append(times)
        elif times:
            isolados[r].extend(times)
    for r in REGIOES:
        solo=isolados[r]
        while solo:
            menores=[g for g in grupos[r] if len(g)<4]
            if len(solo)>=2:
                grupos[r].append(solo[:min(4,len(solo))]);del solo[:4]
            elif menores:
                min(menores,key=len).append(solo.pop())
            else:
                check(grupos[r],'Clube isolado sem zona na região')
                grupos[r].append([grupos[r][0].pop(),solo.pop()])
    blocos={r:[] for r in RIDS}
    campo=[{'regiao':r,'zona':i,'clubes':g} for r in REGIOES for i,g in enumerate(grupos[r],1)]
    for z in sorted(campo,key=lambda z:-len(z['clubes'])):
        rid=min(blocos,key=lambda r:len(blocos[r]))
        ids=z['clubes']
        check(2<=len(ids)<=4 and len(blocos[rid])+len(ids)<=32,'Zona excede o orçamento do leitor')
        z.update(rid=rid,indices=list(range(len(blocos[rid]),len(blocos[rid])+len(ids))))
        blocos[rid].extend(ids)
    ocupantes=[t for ids in blocos.values() for t in ids]
    check(len(ocupantes)==len(inscritos) and set(ocupantes)==inscritos,'Perda de participantes na regionalização')
    return campo,blocos


def grades(areas,blocos):
    jornadas=defaultdict(list)
    for zona in areas:
        r=zona['rid']
        _,_,rodadas,_,*g=grade_circular(r,zona['clubes'])
        for dia,a,b in zip(g[0::3],g[1::3],g[2::3],strict=True):
            if dia>rodadas//2:
                dia+=3-rodadas//2
            jornadas[r].append((dia,a,b))
    return [[r,0x300|len(ids)|(0x400 if len(ids)%2 else 0),6,len(jornadas[r]),
             *(v for j in sorted(jornadas[r]) for v in j)] for r,ids in blocos.items()]


def conferir_capacidade(dll,vetores):
    from _ctypes import FreeLibrary
    modulo=WinDLL(str(dll.resolve(strict=True)))
    fn=modulo.fl26_swiss_brgrid
    fn.restype=c_int
    try:
        for v in vetores:
            dados=(c_uint32*len(v))(*v)
            check(fn(dados,len(v))==v[3],f'O módulo recusou o campo projetado do RID {v[0]}')
    finally:
        FreeLibrary(modulo._handle)


def classificar(areas,simular):
    por_regiao=defaultdict(list)
    jogos=[]
    for g in areas:
        clubes=g['clubes'];tabela={t:[0,0,0,0] for t in clubes}
        for local in clubes:
            for visitante in clubes:
                if local==visitante:continue
                x,y=simular(local,visitante)
                jogos.append((g['rid'],local,visitante,x,y))
                a,b=tabela[local],tabela[visitante]
                a[0]+=3*(x>y)+(x==y);b[0]+=3*(x<y)+(x==y)
                a[1]+=x-y;b[1]+=y-x
                a[2]+=x;b[2]+=y;b[3]+=y
        def metrica(t):
            return tuple(Fraction(v,2*(len(clubes)-1)) for v in tabela[t])
        for pos,t in enumerate(sorted(clubes,key=metrica,reverse=True)):
            por_regiao[g['regiao']].append((pos,metrica(t),t))
    cortes={}
    for regiao in REGIOES:
        linhas=sorted(por_regiao[regiao],key=lambda a:(-a[0],a[1]),reverse=True)
        check(len(linhas)>=8 and (len(linhas)==8 or linhas[7][:2]!=linhas[8][:2]),
              f'{regiao}: a oitava vaga aguarda desempate')
        cortes[regiao]=[t for _,_,t in linhas[:8]]
    return cortes,jogos


def ensaiar(candidata,banco,dll):
    zonas=json.loads((banco/'regional.json').read_bytes())['zonas']
    cenarios=conferir(candidata,banco)['cenarios']
    resultados=[]
    for i,c in enumerate(cenarios):
        campos=c['campos']
        areas,blocos=montar(zonas,campos['regional'],campos['interior'])
        forca={t:i+1 for i,t in enumerate(sorted(campos['regional']))}
        def placar(a,b):
            favorito=min(a,b) if i==0 else max(a,b)
            gols=forca[favorito]
            return (gols,0) if favorito==a else (0,gols)
        vetores=grades(areas,blocos)
        conferir_capacidade(dll,vetores)
        classificados,jogos=classificar(areas,placar)
        duelos={}
        acessos=[]
        for r,ids in classificados.items():
            fases=[]
            for n in (8,4):
                pares=[(ids[j],ids[n-1-j]) for j in range(n//2)]
                fase=[{'clubes':[a,b],'ida':placar(a,b),'volta':placar(b,a)} for a,b in pares]
                ids=[j['clubes'][int(j['ida'][1]>j['ida'][0])] for j in fase]
                fases.append(fase)
            acessos.extend(ids)
            duelos[r]={'fases':fases,'acessos_interior':ids}
        assert len(set(acessos))==16 and set(acessos)<=set(campos['regional'])
        assert len(jogos)==sum(len(g['clubes'])*(len(g['clubes'])-1) for g in areas)
        assert len({(a,b) for _,a,b,_,_ in jogos})==len(jogos)
        resultados.append({'zonas':areas,'blocos':blocos,'tamanho_por_regiao':dict(Counter(z['regiao'] for z in areas)),
                           'jogos':jogos,'grades_nativas':vetores,'classificados':classificados,'chaves':duelos,'acessos_interior':acessos})
    assert set(resultados[0]['acessos_interior'])!=set(resultados[1]['acessos_interior'])
    return {'edicao':2027,'oficial':False,'fonte':FONTE,'cenarios':resultados,
            'hipotese':'Continuidade de 181 clubes após a transição de 2026. Zonas originais preservadas '
            'quando têm ao menos dois inscritos. O corte projetado mantém prioridade para melhores posições '
            'dos grupos, com pontos, saldo e gols relativos. As duas séries de cada semifinal definem os '
            '16 acessos ao Interior anunciados pelo Conselho Federal. Sorteio, admissões e calendário são provisórios.'}


def gerar_carreira(origem,fonte,candidata,dados):
    from shutil import copytree, copy2, ignore_patterns
    copytree(origem,fonte,ignore=ignore_patterns('*.dll','*.lib','*.exe','*.obj','*.pdb'))
    ed=dados['cenarios'][0]
    campos={int(r):c for r,c in ed['blocos'].items()}
    interior=json.loads((candidata/'Conferencia/ordem2/interior-argentina.json').read_bytes())['campo_de_referencia']
    entradas=[x for g in interior for x in g]
    assert len(entradas)==64 and not set(entradas)&{t for ids in campos.values() for t in ids}

    def nums(v):
        return ','.join(map(str,v))

    h=[f'#define TRFA27_ZONAS {len(ed["zonas"])}',
       f'static const uint8_t trfa27_sizes[8]={{{nums(len(campos[r]) for r in RIDS)}}};',
       f'static const uint32_t trfa27_interior[64]={{{nums(entradas)}}};',
       'static const uint32_t trfa27_fields[8][32]={'+','.join('{'+nums(campos[r])+'}' for r in RIDS)+'};']
    ordenacao={}
    for i,v in enumerate(ed['grades_nativas']):
        ids=dict.fromkeys(x for triplet in zip(v[4::3],v[5::3],v[6::3],strict=True) for x in triplet[1:])
        ordenacao[v[0]]=list(ids)
        h.append(f'static const uint32_t trfa27_grade_{i}[]={{{nums(v)}}};')
    h.append('static const uint32_t* const trfa27_grade[8]={'+','.join(f'trfa27_grade_{i}' for i in range(8))+'};')
    h.append('static const trfa_zone_t trfa27_zonas[TRFA27_ZONAS]={')
    for z in ed['zonas']:
        r=z['rid'];reg=REGIOES.index(z['regiao'])
        i=nums(ordenacao[r].index(t) for t in z['clubes'])
        nome=json.dumps(f"{z['regiao']} - Zona {z['zona']}",ensure_ascii=False)
        h.append(f'  {{{r},{reg},{len(z["clubes"])},{{{i}}},{nome}}},')
    (fonte/'trfa_2027_edicao.h').write_text('\n'.join(h+['};','']),'utf8')
    copy2(Path(__file__).with_name('trfa_2027_runtime.h'),fonte)
    for n,a,b in (
       ('trfa_tabelas.h','#include "trfa_edicao.h"','#include "trfa_edicao.h"\n#include "trfa_2027_edicao.h"\n'
        'static int trfa27_campos(void);\nstatic int trfa27_carregar_grade(void);'),
       ('trfa_tabelas.h','static const brreg_t trfa_menu=','static brreg_t trfa_menu='),
       ('trfa_tabelas.h','  if (comp!=TRFA_CID) return 0;','  if (comp!=TRFA_CID) return 0;\n'
        '  if (orc_cal_year()==2027 && trfa27_campos()) { trfa_menu.ngroups=TRFA27_ZONAS;return 1; }\n'
        '  trfa_menu.ngroups=70;'),
       ('trfa_tabelas.h','  if (!trfa_read(tabelas,trfa_zones,70,orc_cal_year())) return 0;',
        '  int ano=orc_cal_year();\n  int proj=ano==2027 && trfa27_campos();\n'
        '  unsigned n_zonas=proj?TRFA27_ZONAS:70;\n  const trfa_zone_t* zonas=proj?trfa27_zonas:trfa_zones;\n'
        '  if (proj && !trfa27_carregar_grade()) return 0;\n'
        '  if (!trfa_read(tabelas,zonas,n_zonas,ano)) return 0;'),
       ('trfa_tabelas.h','  for (unsigned z=0;z<70;z++) {\n    unsigned n=trfa_zones[z].count;',
        '  for (unsigned z=0;z<n_zonas;z++) {\n    unsigned n=zonas[z].count;'),
       ('fl26swiss.c','  if (rid==PE_LOCAL_NACIONAL || rid==PE_LOCAL_NACIONAL+1) return 390;',
        '  if (rid==TRFA27_FECHO || rid==PE_LOCAL_NACIONAL || rid==PE_LOCAL_NACIONAL+1) return 390;'),
       ('fl26swiss.c','nm=trfa_zones[pg_grp[g]].name;',
        'nm=(trfa_menu.ngroups==TRFA27_ZONAS?trfa27_zonas:trfa_zones)[pg_grp[g]].name;'),
       ('trfa_chaves.h','static int trfa_resultado(', '#include "trfa_2027_runtime.h"\n\nstatic int trfa_resultado('),
       ('trfa_chaves.h','static void trfa_tick(int ano,int dia)\n{',
        'static void trfa_tick(int ano,int dia)\n{\n  if (ano==2027) {trfa27_tick(ano,dia);return;}'),
    ):
        p=fonte/n
        p.write_text(trocar(p.read_text('utf8'),a,b),'utf8')
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s',
                    '-o','fl26brasil.dll','fl26swiss.c','-lkernel32'],cwd=fonte,check=True)


def testar_leitor(fonte,dados):
    from shutil import copytree, ignore_patterns
    with TemporaryDirectory(dir=fonte.parent) as t:
        bancada=Path(t)
        src=bancada/'fonte'
        copytree(fonte,src,ignore=ignore_patterns('*.dll','*.lib','*.exe'))
        for arq,assinatura,corpo in (
           ('fl26swiss.c','static unsigned char* get_rec(uint16_t id)\n{','return reg(id);'),
           ('fl26swiss.c','static int orc_cal_year(void) {','return ano;'),
           ('brasil_engine.h','static unsigned char* br_matches(uint32_t* cap)\n{','return partidas(cap);'),
        ):
            p=src/arq
            p.write_text(trocar(p.read_text('utf8'),assinatura,assinatura+'\n  '+corpo),'utf8')
        exe=bancada/'trfa-projecao.exe'
        subprocess.run([ZIG,'cc','-O2','-UNDEBUG','-fno-sanitize=undefined','-I',src,
                        Path(__file__).with_name('test_regional_2027.c'),'-o',exe,'-lkernel32'],check=True)
        for i,c in enumerate(dados['cenarios']):
            entrada=[v for grade in c['grades_nativas'] for v in (grade[0],len(grade),*grade)]
            entrada.extend((len(c['jogos']),*(v for j in c['jogos'] for v in j),len(c['zonas'])))
            for z in c['zonas']:
                campo=z['clubes']
                entrada.extend((z['rid'],len(campo),*campo,*sorted(campo,reverse=bool(i))))
            print(subprocess.check_output([exe],input=' '.join(map(str,entrada)),encoding='utf8').strip())


def testar_carreira(fonte,dados):
    from shutil import copytree, ignore_patterns
    with TemporaryDirectory(dir=fonte.parent) as t:
        pasta=Path(t);src=pasta/'fonte'
        copytree(fonte,src,ignore=ignore_patterns('*.dll','*.lib','*.exe','*.pdb'))
        for arq,assinatura,corpo in (
           ('fl26swiss.c','static unsigned char* get_rec(uint16_t id)\n{','return reg(id);'),
           ('fl26swiss.c','static int orc_cal_year(void) {','return ano;'),
           ('fl26swiss.c','static unsigned char* ko_round(uint16_t reg, uint32_t kind)\n{','return rodada(reg,kind);'),
           ('fl26swiss.c','static unsigned char* ko_match(uint16_t id)\n{','return jogo(id);'),
           ('fl26swiss.c','static unsigned char* team_array(uint32_t* n)\n{','*n=0; return NULL;'),
           ('fl26swiss.c','static int game_date(void)\n{','return ano*365+dia;'),
           ('fl26swiss.c','static uint32_t state_user(void)\n{','return 71967u<<14;'),
           ('fl26swiss.c','static const char* state_path(void)\n{','return "regional-2027.estado";'),
           ('fl26swiss.c','static int today(void)\n{','return dia;'),
           ('fl26swiss.c','static int abs_day(void)\n{','return ano*365+dia;'),
           ('fl26swiss.c','static void orc_list(uint16_t reg, const uint32_t* cl, unsigned n)\n{','campo(reg,cl,n);return;'),
           ('brasil_engine.h','static uint32_t br_registered_team(uint32_t id)\n{','return id<<14;'),
           ('brasil_engine.h','static unsigned char* br_matches(uint32_t* cap)\n{','return partidas(cap);'),
           ('brasil_engine.h','static void br_new_edition(uint16_t reg, const uint8_t* kinds, int nk, int year, const char* what)\n{','return;'),
           ('trfa_2027_runtime.h','static void trfa27_registrar(uint16_t r)\n{','registrar(r);return;'),
           ('brasil_regional.h','static int brreg_schedule(uint16_t reg, uint8_t kind, uint32_t* field, unsigned ties,\n'
             '                          int year, int today_idx, int first, int second, int latest, const char* label)\n{',
             'return gravar(reg,kind,field,ties,first,second);'),
        ):
            p=src/arq
            p.write_text(trocar(p.read_text('utf8'),assinatura,assinatura+'\n  '+corpo),'utf8')
        exe=pasta/'trfa-2027.exe'
        subprocess.run([ZIG,'cc','-O2','-UNDEBUG','-fno-sanitize=undefined','-I',src,
                        Path(__file__).with_name('test_regional_2027_carreira.c'),'-o',exe,'-lkernel32'],check=True)
        campo=dados['cenarios'][0]
        clubes=sorted(t for ids in campo['blocos'].values() for t in ids)
        forca={t:i+1 for i,t in enumerate(clubes)}
        for v,decidir in enumerate((min,max)):
            def placar(a,b):
                t=decidir(a,b)
                return (forca[t],0) if t==a else (0,forca[t])
            cortes,_=classificar(campo['zonas'],placar)
            acessos=[]
            for times in cortes.values():
                nas_quartas=[decidir(times[i],times[7-i]) for i in range(4)]
                acessos.extend(decidir(nas_quartas[i],nas_quartas[3-i]) for i in range(2))
            entrada=[v,*clubes,*acessos]
            execucao=pasta/str(v)
            execucao.mkdir()
            print(subprocess.check_output([exe],cwd=execucao,input=' '.join(map(str,entrada)),encoding='utf8').strip())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for n in ('candidata','banco','saida'):parser.add_argument(n,type=Path)
    parser.add_argument('--fonte',type=Path)
    a=parser.parse_args()
    dados=ensaiar(a.candidata,a.banco,a.candidata/'SiderAddons/modules/fl26brasil.dll')
    if a.fonte:testar_leitor(a.fonte.resolve(strict=True),dados)
    a.saida.write_text(json.dumps(dados,ensure_ascii=False,indent=1)+'\n','utf8')
    for c in dados['cenarios']:
        print(len(c['zonas']),len(c['jogos']),[len(v) for v in c['blocos'].values()],c['acessos_interior'])

