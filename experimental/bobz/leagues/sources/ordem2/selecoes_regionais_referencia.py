"""Compõe clubes de referência para as convocações regionais da Ordem 2."""
import argparse
from collections import defaultdict
from ctypes import WinDLL, c_int, c_uint32
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import subprocess
from tempfile import TemporaryDirectory

from abertura import PROJECT, check, index, table_dir, u32, validate
from bezinha.montar import bits, texto
from cadastros_piramides import montar_cadastros, publicar_cadastros
from ofi_selecoes_2026 import conferir
from procedurais import TAG
from selecoes_regionais_integrar import DIR, ZIG


CLUBES_OFI = {
    'Artigas Capital': ('San Eugenio FC', 'Artigas'),
    'Cerro Largo Capital': ('Melo Wanderers CDS', 'Melo'),
    'Rivera Interior': ('Ceibal (Vichadero)', 'Vichadero'),
    'Durazno Interior': ('Sarandí FC', 'Sarandí del Yí'),
    'Treinta y Tres Interior': ('Santa Clara FC', 'Santa Clara de Olimar'),
}


def ler(path):
    return json.loads(path.read_bytes())


def salvar(path, dados):
    path.write_text(json.dumps(dados, ensure_ascii=False, indent=1)+'\n', 'utf8')


def entradas_ofi(mapa, fontes):
    for i, (setor, (nome, cidade)) in enumerate(CLUBES_OFI.items(), 80350):
        v = fontes['setores'][setor]
        clube, = (c for c in v['clubes'] if c['clube'] == nome)
        check(not clube['coincidencias_team_bin'] and v['fontes'], f'Colisão ou fonte ausente em {setor}')
        time = mapa['competitions']['ofi']['teams'][setor]
        atletas = [{'nome': a['nome'], 'posicao': a.get('posicao'), 'fonte': a.get('fonte',v['fontes'][0])}
                   for a in clube['jogadores_com_clube_publicado']]
        yield time, {'id': i, 'nome': nome, 'cidade': cidade, 'nome_pes': nome}, {'atletas': atletas}


def entradas_ufi(mapa, fontes):
    for i, liga in enumerate(fontes.get('complemento', fontes['clubes_documentados']), 80355):
        nome = liga['clube_de_referencia']
        setor = liga['nome_na_chave']
        check(liga['team_id'] is None and nome in liga['clubes'], f'Filiação UFI divergente em {setor}')
        atletas = list(liga.get('atletas', ())) + [{'nome': a['nome'], 'posicao': 0, 'fonte': a['fontes'][0]}
                   for a in fontes['goleiros'] if a['nome_na_chave'] == setor and a['clube_2026'] == nome]
        time = mapa['competitions']['ufi']['teams'][setor]
        yield time, {'id': liga.get('novo_team_id',i), 'nome': nome,
                     'cidade': liga.get('cidade',setor), 'nome_pes': nome}, {'atletas': atletas}


def preparar(candidata, palco, manifest, serie, mata_mata, fed='ofi'):
    conf = candidata/'Conferencia/ordem2'
    provas, grupos, eliminatorias = map(ler, (manifest, serie, mata_mata))
    vencedores = conferir(grupos, eliminatorias)
    mapa = ler(conf/'selecoes-regionais.json')
    afiliar = entradas_ofi if fed == 'ofi' else entradas_ufi
    afiliados, clubes, fontes = zip(*afiliar(mapa, provas), strict=True)
    mundo = candidata/'SiderAddons/livecpk/_FL26Brasil'
    db = table_dir(mundo)
    ocupados = set().union(*(index(db/(n+'.bin'), n) for n in ('Player','PlayerAssignment')))
    livres = [i for i in range(241640,262122,32) if ocupados.isdisjoint(range(i,i+23))]
    tecnicos = index(db/'Coach.bin','Coach')
    taticas = set(index(db/'Tactics.bin','Tactics'))
    taticas.update(struct.unpack_from('<I',r)[0] for r in index(db/'TacticsFormation.bin','TacticsFormation').values())
    indices = [i for i in range(2350,2500) if 275000+i not in tecnicos and
               taticas.isdisjoint((48000+2*i,48001+2*i))]
    ids = [c['id'] for c in clubes]
    complemento = fed=='ufi' and 'complemento' in provas
    rotulo = f'clubes-selecoes-{fed}' + ('-complemento' if complemento else '')
    check(len(livres) >= len(ids) and len(indices) >= len(ids) and
          set(ids).isdisjoint(index(db/'Team.bin','Team')), 'Cadastro OFI sem espaço na candidata')
    pais, modelo = (152,73591) if fed == 'ofi' else (150,78727)
    resumo = montar_cadastros(
        mundo, candidata/'FL26 Mod Studio/FL26ModStudio.exe', palco, clubes,
        dict(zip(ids,fontes,strict=True)), pais=pais, modelo=modelo,
        bases_atletas={tid:(pid,pid) for tid,pid in zip(ids,livres[:len(ids)],strict=True)},
        indices_cadastro=dict(zip(ids,indices[:len(ids)],strict=True)),
        federacao=f'{fed.upper()} · clube filiado de referência', rotulo=rotulo)
    world = palco/'fl26world.txt'
    raw = world.read_bytes()
    for t, clube in zip(afiliados, ids, strict=True):
        antes = f'xline fl26_swiss_sr_filiacao {t} 0'.encode()
        check(raw.count(antes) == 1, f'Filiação já presente no setor {t}')
        raw = raw.replace(antes, f'xline fl26_swiss_sr_filiacao {t} 1 {clube}'.encode())
    db_p = table_dir(palco)
    jogadores = index(db_p/'Player.bin', 'Player')
    vinculos = defaultdict(set)
    for r in index(db_p/'PlayerAssignment.bin', 'PlayerAssignment').values():
        vinculos[u32(r,8)].add(u32(r,4))
    marcados = sorted(pid for clube in ids for pid in vinculos[clube] if texto(jogadores[pid],68,61).endswith(TAG))
    sep = b'\r\n' if b'\r\n' in raw else b'\n'
    xline = b'xline fl26_swiss_sr_procedurais '
    raw = raw.rstrip(b'\r\n')+sep+xline+b' '.join(str(pid).encode() for pid in marcados)+sep
    world.write_bytes(raw)
    for item in mapa['squads']['filiacoes']:
        if item[0] in afiliados:
            check(item[1:] == [0], 'Filiação anterior inesperada')
            item[1:] = [1,ids[afiliados.index(item[0])]]
    mapa['squads']['procedurais_com_marcador'] += len(marcados)
    anteriores = ler(conf/'referencia-selecoes-2026.json')['clubes'] if complemento else {}
    dados = {'edicao': 2026, 'clubes': anteriores | dict(zip(map(str,afiliados), ids, strict=True)),
             'jogos_serie': grupos['total_confrontos'], 'jogos_eliminatorias': len(eliminatorias['jogos']),
             'vencedores': vencedores, 'filiacoes': {}, 'projecao': True,
             'sha256_receita':sha256(raw).hexdigest()}
    if complemento:
        ligas_ufi = mapa['competitions']['ufi']['teams']
        dados['vinculos_historicos_projetados'] = {
            str(ligas_ufi[r['nome_na_chave']]):r['novo_team_id'] for r in provas['complemento']
            if r.get('vinculo_historico')
        }
    for t, n, *campo in mapa['squads']['filiacoes']:
        pool = {pid for clube in campo for pid in vinculos[clube] if pid in jogadores}
        gks = sum(bits(jogadores[pid],434,4) == 0 for pid in pool)
        apto = gks >= 2 and len(pool)-gks >= 16
        check(n == len(campo) and (t >= 80235 or apto), f'Setor {t} sem elenco de referência')
        dados['filiacoes'][t] = {'clubes':campo, 'atletas_no_banco':len(pool), 'goleiros':gks, 'apto':apto}
    check(len(dados['filiacoes']) == 67 and len(marcados) == resumo['procedurais'], 'Cobertura regional divergente')
    validar(candidata,palco)
    rel = palco/'Conferencia'
    salvar(rel/'selecoes-regionais.json', mapa)
    salvar(rel/'referencia-selecoes-2026.json', dados)
    salvar(rel/'ofi-eliminatorias-2026.json', eliminatorias)
    salvar(rel/('ofi-cinco-setores.json' if fed=='ofi' else 'ufi-filiacoes-2026.json'), provas)
    for nome in ('copa-peru-tabelas.json','copa-peru-departamentos.json'):
        r = ler(conf/nome)
        r['sha256_receita'] = dados['sha256_receita']
        salvar(rel/nome, r)
    return resumo


def validar(candidata, palco):
    a = candidata/'SiderAddons/livecpk/_FL26Brasil'
    validate(a, palco)
    atual = (a/'fl26world.txt').read_text('utf8').splitlines()
    novo = (palco/'fl26world.txt').read_text('utf8').splitlines()
    delta = set(atual)^set(novo)
    check(all(re.match(r'(xline fl26_swiss_sr_(filiacao|procedurais) |game fl27 teams=)', r) for r in delta),
          'A atualização OFI modificou outra competição')


def conferir_filiacoes(candidata, mapa, dados, fonte=None):
    s=candidata/'SiderAddons'
    mundo=s/'livecpk/_FL26Brasil'
    raw=(mundo/'fl26world.txt').read_bytes()
    check(sha256(raw).hexdigest()==dados['sha256_receita'], 'Receita regional difere da prova')
    linhas=raw.decode('utf8').splitlines()
    prefixo='xline fl26_swiss_sr_filiacao '
    vetores=[list(map(int,l[len(prefixo):].split())) for l in linhas if l.startswith(prefixo)]
    check(vetores==mapa['squads']['filiacoes'], 'Filiações dos BINs divergem da receita')
    mod=WinDLL(str(s/'modules/fl26brasil.dll'))
    gravar=mod.fl26_swiss_sr_filiacao
    gravar.restype=c_int
    registrar=mod.fl26_swiss_sr_procedurais
    registrar.restype=c_int
    marcados=set()
    prefixo_proc='xline fl26_swiss_sr_procedurais '
    for l in linhas:
        if l.startswith(prefixo_proc):
            pids=list(map(int,l[len(prefixo_proc):].split()))
            check(marcados.isdisjoint(pids) and registrar((c_uint32*len(pids))(*pids),len(pids))==len(pids),
                  'Leitor nativo recusou os procedurais da convocação')
            marcados.update(pids)
    db=table_dir(mundo)
    times=index(db/'Team.bin','Team')
    registros=index(db/'Player.bin','Player')
    vinculos=defaultdict(set)
    for r in index(db/'PlayerAssignment.bin','PlayerAssignment').values():
        vinculos[u32(r,8)].add(u32(r,4))
    prontos={'OFI':0,'UFI':0}
    usadas=set()
    pools={}
    for v in vetores:
        tid,n,*clubes=v
        fed,pais=('OFI',152) if tid<80235 else ('UFI',150)
        check(bits(times[tid],562,9)==pais and n==len(clubes) and usadas.isdisjoint(clubes) and
              all(bits(times[c],562,9)==pais and not times[c][83]&128 for c in clubes),
              'Filiação cruzada, duplicada ou fora da federação')
        usadas.update(clubes)
        check(gravar((c_uint32*len(v))(*v),len(v))==1,'Leitor nativo recusou filiação válida')
        elenco={p for c in clubes for p in vinculos[c]}
        check(sum(len(vinculos[c]) for c in clubes)==len(elenco), 'Atleta repetido no campo de uma seleção')
        pools[tid]=elenco
        gks=sum(bits(registros[p],434,4)==0 for p in elenco)
        apto=gks>=2 and len(elenco)-gks>=16
        check(dados['filiacoes'][str(tid)]=={'clubes':clubes,'atletas_no_banco':len(elenco),
              'goleiros':gks,'apto':apto}, 'Releitura da convocação diverge')
        prontos[fed]+=apto
    check(prontos['OFI']==35 and prontos['UFI']>=21, 'Capacidade projetada de convocações divergente')
    historicos=dados.get('vinculos_historicos_projetados',{})
    check(all(int(t)>=80235 and dados['filiacoes'][t]['apto'] and
              dados['filiacoes'][t]['clubes']==[c] and dados['clubes'][t]==c for t,c in historicos.items()),
          'Filiação histórica projetada fora da lista de referência')
    if fonte is not None and sum(prontos.values())==67:
        entrada=[67]
        for tid,elenco in sorted(pools.items()):
            entrada.extend((tid,len(elenco)))
            for pid in sorted(elenco):
                row=registros[pid]
                check((pid in marcados)==texto(row,68,61).endswith(TAG), 'Tag de procedural da convocação diverge')
                entrada.extend((pid,int(bits(row,434,4)==0),int(pid in marcados),0))
        with TemporaryDirectory(dir=PROJECT/'.work') as tmp:
            exe=Path(tmp)/'convocacoes.exe'
            subprocess.run([ZIG,'cc','-O2','-UNDEBUG','-I',fonte,DIR/'test_selecoes_regionais_runtime.c',
                            '-o',exe],check=True)
            subprocess.run([exe,'--banco'],input=' '.join(map(str,entrada)),encoding='utf8',check=True)
    return prontos


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for nome in ('candidata','palco','manifest','serie','mata_mata'):
        p.add_argument(nome,type=Path)
    p.add_argument('--publicar',action='store_true')
    p.add_argument('--ufi',action='store_true')
    o = p.parse_args()
    c,b,m,s,k = (getattr(o,n).resolve() for n in ('candidata','palco','manifest','serie','mata_mata'))
    if o.publicar:
        validar(c,b)
        print(publicar_cadastros(c,b))
    else:
        r = preparar(c,b,m,s,k,'ufi' if o.ufi else 'ofi')
        print({k:r[k] for k in ('cadastrados','reais','procedurais')})
