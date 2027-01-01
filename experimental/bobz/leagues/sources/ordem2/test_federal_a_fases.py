from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from federal_a_fases import ORIGEM, RESULTADOS, abertura, eliminatorias


class FederalA(unittest.TestCase):
    def test_quatro_zonas_e_fases(self):
        a=abertura()
        self.assertEqual([len(z) for z in a['primeira']],[10,9,9,9])
        self.assertEqual([len(z) for z in a['segunda_e_revalida']],[9,9,9,10])
        self.assertEqual(len({t for z in a['segunda_e_revalida'] for t in z}),37)
        self.assertEqual(a['classificacoes'],[[t[0] for t in z] for z in RESULTADOS['tabelas'].values()])
        self.assertEqual(a['quartas'],[(77921,77900),(2540,77906),(77903,3008),(77918,77922)])
        self.assertEqual(set(a['descensos']),{77917,77919,77935,77936})

    def test_campeonato_e_revalida(self):
        historico=eliminatorias(abertura())
        self.assertEqual(historico['primeiro_acesso'],77900)
        self.assertEqual(historico['vice_campeonato'],77922)
        self.assertEqual([len(f) for f in historico['cruces_revalida']],[12,7,4,2])
        self.assertEqual(historico['final_revalida'],(2540,77922))
        self.assertEqual(eliminatorias(abertura(),(1,1))['final_revalida'],(77916,77904))


if __name__=='__main__':
    if not unittest.main(argv=[sys.argv[0]],exit=False).result.wasSuccessful():
        sys.exit(1)
    if len(sys.argv)>1:
        from federal_a_fases_integrar import CAM, DIR, GRUPOS, PRIMEIRA, PROJECT, REV, ZIG, dia, grade
        sys.path.insert(0,str(DIR/'uruguai'))
        from test_nativo import preparar_fonte
        with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/federal-fases') as tmp:
            pasta=Path(tmp);src=pasta/'fonte';exe=pasta/'federal-a.exe'
            preparar_fonte(Path(sys.argv[1]).resolve(strict=True),src,{
                'fl26swiss.c':{'static int rec_day(unsigned char* blk, uint16_t id)':
                              'return id<=qtd?(int)dates[id]:-1;'},
                'federal_a_runtime.h':{'static void fa_listar(uint16_t reg,const uint32_t* clubes,unsigned n)':
                                       'montar_grupos(reg,clubes,n);return;'},
                'brasil_engine.h':{
                    'static int br_make_kind_dates(uint16_t reg, uint8_t kind, uint32_t* cl, unsigned n, uint16_t d1, uint16_t d2,\n'
                    '                              const uint16_t dates[][2], const char* what)':
                    'return cadastrar(reg,kind,cl,n,dates);'},
            })
            subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                            '-I',src,DIR/'test_federal_a_fases.c','-o',exe,'-lkernel32'],check=True)
            for variante in (0,1):
                sol=eliminatorias(abertura(),(variante,variante))
                primeiro,segundo=sol['final_revalida']
                numeros=[segundo if variante else primeiro]
                for zona in range(1,5):
                    numeros.extend(sorted((tid for tid,z in ORIGEM.items() if z==zona),reverse=bool(variante)))
                for d,a,b,g,h in RESULTADOS['primeira_fase']:
                    numeros.extend((PRIMEIRA[ORIGEM[a]-1],0,dia(d),a,b,g,h,0,0,0))
                placares={(a,b):(g,h) for _,a,b,g,h in RESULTADOS['segunda_e_revalida']}
                for rid,(_,jogos) in zip(GRUPOS,grade(),strict=True):
                    for rodada,d,a,b in jogos:
                        numeros.extend((rid,0,d,a,b,*placares[a,b],0,0,rodada))
                t=RESULTADOS['fase_titulo']
                r=RESULTADOS['revalida']
                for rid,fase,jogos in ((CAM,50,t[:8]),(CAM,51,t[8:12]),(CAM,52,t[-1:]),
                                       *((REV,50+i,[j for dupla in f for j in dupla]) for i,f in enumerate(r[:4])),
                                       (REV,53,sol['voltas_semis_projetadas']),
                                       (REV,54,[('2026-12-06',primeiro,segundo,1,0),
                                                ('2026-12-13',segundo,primeiro,2*variante,0)])):
                    for d,a,b,g,h in jogos:
                        numeros.extend((rid,fase,dia(d),a,b,g,h,0,0,0))
                numeros.extend((REV,57,dia('2026-09-27'),77930,77936,1,1,2,0,0))
                subprocess.run([exe],cwd=pasta,input=' '.join(map(str,numeros)),text=True,check=True)
