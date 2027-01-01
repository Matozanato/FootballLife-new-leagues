"""Confere os quatro checkpoints históricos e a titularidade dos RIDs colombianos."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from integrar_piramides import ORIGEM, PROJECT, cid, index, table_dir

sys.path.insert(0,str(PROJECT/'expansao/capacidade'))
from test_saves_legados import ler_tabela, sha


def verificar(alvo,codecs):
    regfile=lambda base:table_dir(base/'SiderAddons/livecpk/_FL26Brasil')/'CompetitionRegulation.bin'
    antes=index(regfile(ORIGEM),'CompetitionRegulation')
    depois=index(regfile(alvo),'CompetitionRegulation')
    atuais=(119,160,161,168,169)
    assert 1193 not in antes and cid(depois[1193],8,2320)==122
    for r in atuais:assert depois[r]==antes[r] and cid(depois[r],8,2320)==122
    relatorio=PROJECT/'.work/exp-capacidade-rid/leitura-save/quatro-carreiras.json'
    provas=[]
    for item in json.loads(relatorio.read_bytes()):
        slot=Path(item['slot'])
        assert sha(slot)==item['save_sha256']
        with tempfile.TemporaryDirectory(dir=PROJECT/'.work/ordem2-andes') as pasta:
            pasta=Path(pasta)
            shutil.copyfile(slot,pasta/'slot')
            (pasta/'dec').mkdir()
            subprocess.run([codecs.resolve()/'decrypter21FL27.exe','slot','dec'],cwd=pasta,
                           capture_output=True,check=True,timeout=120)
            dat=pasta/'dec/data.dat'
            assert sha(dat)==item['dados_sha256']
            inicio,salvos,vagas=ler_tabela(dat)
            assert 1193 not in salvos and all(salvos.get(r)==122 for r in atuais)
            assert (inicio,len(salvos),vagas)==(item['inicio_tabela'],item['regulamentos'],item['vagas'])
        assert sha(slot)==item['save_sha256']
        provas.append(dict(slot=slot.name,sha256=item['save_sha256'],regulamentos=len(salvos),
                           vagas=vagas,rid1193_livre=True,cid122=list(atuais)))
    assert len(provas)==4
    return provas


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('candidata',type=Path)
    p.add_argument('codecs',type=Path,default=Path('<PES EDITOR>/Lib'),nargs='?')
    args=p.parse_args()
    print(json.dumps(verificar(args.candidata.resolve(),args.codecs),indent=2))
