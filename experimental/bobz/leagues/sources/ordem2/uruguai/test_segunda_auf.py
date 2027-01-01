from collections import Counter
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from segunda_auf import SEGUNDA, apurar_2026, playoff, serie


class SegundaAUF(unittest.TestCase):
    def test_placements(self):
        apurado=apurar_2026()
        self.assertEqual(apurado['anual'],SEGUNDA['anual'])
        self.assertEqual(apurado['diretos'],[73591,73590])
        self.assertEqual(apurado['competencia'],73588)
        self.assertEqual(apurado['finalistas'],[73593,73589])
        ida,volta=SEGUNDA['jogos']['playoffs'][4:]
        for desfecho, vencedor in (((1,0,0,0),73593),((2,0,5,4),73589),((3,0,0,0),73589)):
            self.assertEqual(serie(ida,[*volta[:4],*desfecho]),vencedor)

    def test_competencia_conserva_apenas_as_vagas_restantes(self):
        campo=list(range(1,15))
        self.assertEqual(playoff(campo,1),[(6,3),(5,4)])
        self.assertEqual(playoff(campo,4),[(6,3),(5,4)])
        self.assertEqual(playoff(campo,14),[(14,3),(5,4)])

    def test_mandos_e_folgas(self):
        fase=SEGUNDA['jogos']
        for k in ('competencia_a','competencia_b'):
            jogos=fase[k]
            self.assertEqual(Counter(r for r,*_ in jogos),{r:3 for r in range(1,8)})
            self.assertEqual(len({tuple(sorted(j[2:4])) for j in jogos}),21)
            self.assertEqual(set(Counter(t for j in jogos for t in j[2:4]).values()),{6})
        self.assertEqual(Counter(r for r,*_ in fase['regular']),{r:7 for r in range(1,27)})
        self.assertEqual(len({tuple(j[2:4]) for j in fase['regular']}),182)


if __name__=='__main__':
    if not unittest.main(argv=[sys.argv[0]],exit=False).result.wasSuccessful():
        sys.exit(1)
    if len(sys.argv)>1:
        from caliente_integrar import PROJECT, ZIG, dia
        from test_nativo import preparar_fonte
        from primera_auf import DIR
        with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/primera-auf') as tmp:
            pasta=Path(tmp);src=pasta/'fonte';exe=pasta/'segunda-auf.exe'
            preparar_fonte(Path(sys.argv[1]).resolve(strict=True),src,{
                'fl26swiss.c':{'static int rec_day(unsigned char* blk, uint16_t id)':
                              'return id<=qtd?(int)dates[id]:-1;'},
                'segunda_auf_runtime.h':{'static void ur2_listar(const uint32_t* clubes)':
                                         'montar_grupos(clubes);return;'},
                'brasil_engine.h':{
                    'static int br_make_kind_dates(uint16_t reg, uint8_t kind, uint32_t* cl, unsigned n, uint16_t d1, uint16_t d2,\n'
                    '                              const uint16_t dates[][2], const char* what)':
                    'return cadastrar(reg,kind,cl,n,dates);'},
                'historico_b.h':{'static int auf_season_store(int year,auf_season_row_t* rows,int save)':
                                 'return save;'},
            })
            join=Path(sys.argv[2]).resolve(strict=True) if len(sys.argv)>2 else src
            subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                            '-I',src,'-I',join,DIR/'test_segunda_auf.c','-o',exe,'-lkernel32'],check=True)
            j=SEGUNDA['jogos']
            for v in (0,1):
                numeros=[v]
                for time,pt,*_ in SEGUNDA['anual']:
                    numeros.extend((time,pt))
                jogos=j['regular']+j['competencia_a']+j['competencia_b']
                jogos+=[[50,*j['competencia_final'][0][1:]]]
                jogos.extend([51 if x[0]<3 else 52,*x[1:]] for x in j['playoffs'][:-1])
                jogos.append([52,*j['playoffs'][-1][1:4],3 if v else 1,0])
                for r,d,a,b,x,y,*_ in jogos:
                    numeros.extend((r,dia(d),a,b,x,y))
                subprocess.run([exe],cwd=pasta,input=' '.join(map(str,numeros)),text=True,check=True)
