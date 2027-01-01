from collections import Counter
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from primera_nacional import DIR, EDICAO, replay, tabela


class PrimeraNacional(unittest.TestCase):
    def test_fase_regular(self):
        self.assertEqual(tabela(),EDICAO['tabelas'])
        self.assertEqual([len(v) for v in EDICAO['jogos'].values()],[306,306,36])
        self.assertEqual(Counter(j[0] for j in EDICAO['jogos']['I']),{7:18,25:18})

    def test_acessos_descensos_e_copa(self):
        for v,segundo in ((0,73362),(1,73334)):
            r=replay(v)
            self.assertEqual(r['acessos'],[71967,segundo])
            self.assertEqual(r['descensos'],[73353,73340,73348,73355])
            self.assertEqual([len(f['chaves']) for f in r['fases']],[1,7,4,2,1])
            self.assertTrue({73334,73344,73362}<={t for par in r['fases'][-2]['chaves'] for t in par})
            if v:
                self.assertEqual(r['placares']['final'][0]['penaltis'],segundo)
            self.assertEqual(len(r['copa_2027']),15)
            self.assertEqual(r['copa_2027'][-1],73347)


def testar(fonte,pasta):
    from primera_nacional_integrar import INTER, KO, ZIG, dia
    sys.path.insert(0,str(DIR/'uruguai'))
    from test_nativo import preparar_fonte
    src=pasta/'fonte';exe=pasta/'primera-nacional.exe'
    preparar_fonte(fonte,src,{
        'fl26swiss.c':{'static int rec_day(unsigned char* blk, uint16_t id)':'return id<=qtd?(int)dates[id]:-1;'},
        'primera_nacional_runtime.h':{'static void na_listar(uint16_t reg,const uint32_t* clubes)':
                                      'montar_inter(reg,clubes);return;'},
        'brasil_engine.h':{
            'static int br_make_kind_dates(uint16_t reg, uint8_t kind, uint32_t* cl, unsigned n, uint16_t d1, uint16_t d2,\n'
            '                              const uint16_t dates[][2], const char* what)':'return cadastrar(reg,kind,cl,n,dates);'},
    })
    subprocess.run([ZIG,'cc','-target','x86_64-windows-gnu','-O2','-UNDEBUG','-fno-sanitize=undefined',
                    '-I',src,DIR/'test_primera_nacional.c','-o',exe,'-lkernel32'],check=True)
    orig=EDICAO['jogos'];pares=[(a,b) for r,_,a,b,*_ in orig['I'] if r==7]
    historico={}
    for i,js in enumerate(([EDICAO['final']],*EDICAO['reduzido'])):
        for d,a,b,*_ in js:historico[i,a,b]=dia(d)
    refer=((318,0),(317,0),(324,330),(338,345),(352,359))
    for variante in (0,1):
        apurado=replay(variante)
        v=apurado['acessos']+apurado['descensos']+apurado['copa_2027']
        for g,(rid,k) in enumerate(zip((333,334),'AB',strict=True)):
            v.extend(sorted((i for i,*_ in EDICAO['tabelas'][g]),reverse=bool(variante)))
            rod={r:i for i,r in enumerate(sorted({r for r,*_ in orig[k]}),1)}
            for r,d,a,b,x,y,*_ in orig[k]:v.extend((rid,0,dia(d),a,b,x,y,0,0,rod[r]))
        for r,d,a,b,x,y,*_ in orig['I']:
            p=pares.index((a,b) if r==7 else (b,a))
            v.extend((INTER[p//9],0,dia(d),a,b,x,y,0,0,1 if r==7 else 2))
        for i,f in enumerate(apurado['fases']):
            for (a,b),placar in zip(f['chaves'],apurado['placares'][f['nome']],strict=True):
                for j,(x,y) in enumerate(placar['placares']):
                    h,o=(a,b) if (i<2 or j) else (b,a)
                    if h==b:x,y=y,x
                    pen=placar.get('penaltis') if j==len(placar['placares'])-1 else None
                    v.extend((KO,50+i,historico.get((i,h,o),refer[i][j]),h,o,x,y,
                              4 if pen==h else 3 if pen else 0,4 if pen==o else 3 if pen else 0,0))
        subprocess.run([exe],cwd=pasta,input=' '.join(map(str,v)),text=True,check=True)


if __name__=='__main__':
    if not unittest.main(argv=[sys.argv[0]],exit=False).result.wasSuccessful():
        sys.exit(1)
    if len(sys.argv)>1:
        from abertura import PROJECT
        with TemporaryDirectory(dir=PROJECT/'.work/ordem2-raiz/nacional') as tmp:
            testar(Path(sys.argv[1]).resolve(strict=True),Path(tmp))
