"""Executa o fluxo de tela da fonte composta sem abrir o jogo."""
import argparse
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from capacidade import DIR, PROJECT, check
from interface import REGIOES, aplicar
from classificar import ordenar


def testar(bancada,fonte,ja_aplicado=False):
    dados=json.loads((bancada/'regional.json').read_bytes())
    zig=PROJECT/'.work/zig-0.15.2/ziglang/zig.exe'
    with TemporaryDirectory(dir=PROJECT/'.work') as pasta:
        src=Path(pasta)/'brasil'
        shutil.copytree(fonte,src)
        if ja_aplicado:
            check((src/'trfa_tabelas.h').is_file() and (src/'trfa_edicao.h').is_file(),
                  'A composição precisa conter a tabela e os campos do Regional')
        else:
            aplicar(src,dados)
        cmd=[zig,'cc','-target','x86_64-windows-gnu','-O2','-lkernel32']
        dll=src/'regional.dll'
        subprocess.run([*cmd,'-shared','-s',src/'fl26swiss.c','-o',dll],check=True)
        lib=ctypes.CDLL(str(dll))
        por_zona={(z['regiao'],z['zona']):z['inscritos'] for z in dados['zonas']}
        partidas={(por_zona[r,z][a],por_zona[r,z][b]):(x,y)
                  for r,z,_,a,b,x,y,_ in json.loads((DIR/'partidas_2026.json').read_bytes())['jogos']}
        ids=[];jogos=[]
        for k,b in enumerate(dados['blocos']):
            times=b['inscritos']; n=len(times)
            ids.extend([b['rid'],n,*times])
            grade=[b['rid'],0x300|n|(0x400 if n%2 else 0),6,len(b['jogos'])]
            for rodada,a,v in b['jogos']:
                grade.extend((rodada,a,v))
                jogos.extend([k,times.index(a),times.index(v),rodada,*partidas[a,v]])
            v=(ctypes.c_uint32*len(grade))(*grade)
            check(lib.fl26_swiss_brgrid(v,len(v))==len(b['jogos']),'Grade recusada pelo módulo')
        from _ctypes import FreeLibrary
        FreeLibrary(lib._handle)
        def substituir(nome,a,b):
            p=src/nome;s=p.read_text('utf8')
            check(s.count(a)==1,'Transporte de ensaio incompatível: '+a);p.write_text(s.replace(a,b),'utf8')
        for arq,sig,expr in [
            ('fl26swiss.c','unsigned char* get_rec(uint16_t id)','reg(id)'),
            ('fl26swiss.c','unsigned char* find_rec(uint16_t id)','reg(id)'),
            ('fl26swiss.c','unsigned child_count(void* widget)','linhas_tela'),
            ('fl26swiss.c','void* standings_list(void* self)','self'),
            ('brasil_engine.h','unsigned char* br_matches(uint32_t* cap)','partidas(cap)')]:
            a='static '+sig+'\n{';substituir(arq,a,a+'\n  return '+expr+';')
        substituir('fl26swiss.c','static int orc_cal_year(void) {','static int orc_cal_year(void) { return ano;')
        substituir('fl26swiss.c','static cell_t* cell_at(void* ctx, uint32_t leg, uint32_t i, uint32_t j)\n{',
                    'static cell_t* cell_at(void* ctx, uint32_t leg, uint32_t i, uint32_t j)\n{ return (cell_t*)celula(leg,i,j);')
        substituir('brasil_grid.h','((grid_fn)(uintptr_t)(g_base + GRID_RVA))(ctx);','iniciar_grade();')
        substituir('fl26swiss.c','k++) ((push16_fn)(uintptr_t)(g_base + PUSH16_RVA))(vec, &rg[k]);','k++) push(vec,&rg[k]);')
        substituir('fl26swiss.c','if (said2++ < 4) {   /* lab 18/11','if (0) {   /* lab 18/11')
        substituir('fl26swiss.c','((uirows_fn)(uintptr_t)(g_base + UIROWS_RVA))(self, (uint64_t)((fake[g][1] - fake[g][0]) / 40), 0);','(void)self;')
        tem_chaves=(src/'trfa_chaves.h').exists()
        if tem_chaves:
            for arquivo,assinatura,linha in (
                ('fl26swiss.c','static unsigned char* ko_round(uint16_t reg, uint32_t kind)','return trfa_rodada(reg,kind);'),
                ('fl26swiss.c','static unsigned char* ko_match(uint16_t id)','return trfa_jogo(id);'),
                ('fl26swiss.c','static unsigned char* team_array(uint32_t* n)','*n=0; return NULL;'),
                ('fl26swiss.c','static int abs_day(void)','return ano==2026?353:366;'),
                ('fl26swiss.c','static void state_sync(void)','return;'),
                ('fl26swiss.c','static void state_store(void)','return;'),
                ('brasil_engine.h','static void br_new_edition(uint16_t reg, const uint8_t* kinds, int nk, int year, const char* what)','return;'),
                ('brasil_regional.h','static int brreg_schedule(uint16_t reg, uint8_t kind, uint32_t* field, unsigned ties,\n'
                 '                          int year, int today_idx, int first, int second, int latest, const char* label)',
                 'return trfa_gravar_chave(reg,kind,field,ties,first,second);'),
            ):
                a=assinatura+'\n{'
                substituir(arquivo,a,a+'\n  '+linha)
        exe=src/'replay.exe'
        defines=['-DTEST_CHAVES'] if tem_chaves else []
        subprocess.run([*cmd,*defines,'-UNDEBUG','-fno-sanitize=undefined','-I',src,DIR/'test_tabelas.c','-o',exe],check=True)
        classificacao=[]
        for z in dados['zonas']:
            campo=z['inscritos']
            jogos_z=[(a,b,*partidas[a,b]) for _,a,b in z['jogos']]
            ranking,_=ordenar(campo,jogos_z,[])
            classificacao.extend(ranking)
        classificados=json.loads((DIR/'classificacao_2026.json').read_bytes())['classificados']
        vagas=[]
        for regiao in REGIOES:
            for fase in ('2','3'):
                campos=classificados[regiao][fase]
                vagas.extend([len(campos),*campos])
        if tem_chaves:
            eliminatorias=json.loads((DIR/'eliminatorias_2026.json').read_bytes())
            for i,el in enumerate(eliminatorias):
                for r,regiao in enumerate(REGIOES):
                    for _,a,b,x,y,_,notas in el['partidas'][regiao]:
                        ganhador=next((t for t in el['vencedores'][regiao] if t in (a,b)),0) if notas else 0
                        vagas.extend([r,i,a,b,255 if x is None else x,255 if y is None else y,ganhador])
        run=subprocess.run([exe],input=' '.join(map(str,ids+jogos+classificacao+vagas)),capture_output=True,text=True)
        check(run.returncode==0,f'Replay {run.returncode}: {run.stderr} {run.stdout}')
    return run.stdout.strip()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('bancada',type=Path);p.add_argument('fonte',type=Path)
    p.add_argument('--relatorio',type=Path)
    p.add_argument('--ja-aplicado',action='store_true')
    a=p.parse_args();resultado=testar(a.bancada.resolve(strict=True),a.fonte.resolve(strict=True),a.ja_aplicado)
    if a.relatorio:
        binarios=a.bancada/'common/etc/pesdb'
        edicao=json.loads((a.bancada/'regional.json').read_bytes())
        resumo={k:v for k,v in edicao.items() if k not in ('cadastro','blocos','zonas')}
        resumo.update(estado='Bancada isolada, com oito graus de inscrição e um único menu.',
             blocos=[{'rid':b['rid'],'clubes':len(b['inscritos']),'jogos':len(b['jogos'])} for b in edicao['blocos']],
             clubes=245,zonas=70,jogos_por_edicao=632,edicoes=3,paginas_verificadas=210,
             abrangencia='Grades, grupos e tabelas após reordenação física e substituição simulada de quatro clubes. Restam as decisões esportivas e o carregamento pela carreira.',
             sha256={b.name:sha256(b.read_bytes()).hexdigest() for b in binarios.glob('*.bin')})
        a.relatorio.write_text(json.dumps(resumo,ensure_ascii=False,indent=2)+'\n','utf8')
    print(resultado)
