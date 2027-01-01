"""Compõe e verifica a B Metropolitana com campos de 20 a 24 clubes."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from abertura_argentina import conferir
from capacidade import DIR, PROJECT, check
from caliente_integrar import ZIG
from caliente_publicar import conferir as conferir_receita, gravar
from promocional_virada import grade_circular, validate

SWISS_MANIFESTOS=('fl26_swiss_interior_inscritos','fl26_swiss_peru_inscritos','fl26_swiss_peru_etapa',
                 'fl26_swiss_peru_grupos')
JOIN_MANIFESTOS=('fl26_join_argentina_inscricoes','fl26_join_anfa_admissoes','fl26_join_apf_interligas')


def leitor(raw):
    sep=b'\r\n' if b'\r\n' in raw else b'\n'
    if sep==b'\r\n':
        raw=raw.replace(b'\r\n',b'\n').replace(b'\n',sep)
    for tabela,nomes in (('swiss_exports',SWISS_MANIFESTOS),('join_exports',JOIN_MANIFESTOS)):
        a=f'local {tabela} = {{'.encode()+sep
        check(raw.count(a)==1,'Tabela de manifestos Lua divergente')
        linhas=[f'    {nome} = true,'.encode()+sep for nome in nomes]
        raw=raw.replace(a,a+b''.join(linha for linha in linhas if linha not in raw))
    a=b'            local key = symbol'+sep
    antigo=b'                assert(#data == 11, "rota local da Copa Peru invalida")'
    grupos=b'                assert(#data == (data[3] == 6 and 15 or 11), "rota local da Copa Peru invalida")'
    provinciais=(b'                assert(#data == (data[3] == 6 and 15 or 11)'
                 b' or (#data == 12 and data[2] == 2 and data[3] == 2), "rota local da Copa Peru invalida")')
    distritais=(b'                assert(#data == (data[3] == 6 and 15 or 11)'
                b' or (#data == 12 and data[2] <= 2 and data[3] == 2), "rota local da Copa Peru invalida")')
    rotas=(b'                assert(#data == (data[3] == 6 and (data[2] == 1 and 16 or 15) or 11)'
          b' or (#data == 12 and data[2] <= 2 and data[3] == 2), "rota local da Copa Peru invalida")')
    etapa_distrital=(b'                assert(#data == (data[3] == 6 and (data[2] == 1 and 16 or 15) or 11)'
          b' or (#data == 12 and (data[2] <= 2 and data[3] == 2'
          b' or data[2] == 1 and data[3] == 1 and data[7] >= 6)), "rota local da Copa Peru invalida")')
    etapa_arequipa=etapa_distrital.replace(b'data[7] >= 6))',
        b'data[7] >= 6 or data[2] == 2 and data[3] == 1 and data[4] == 63080 and data[8] == 63029))')
    novo=etapa_arequipa.replace(b')), "rota local',b')) or (#data == 13 and data[2] == 2 and data[3] == 5'
                                b' and data[4] == 63082 and data[8] == 63041), "rota local')
    for forma in (antigo,grupos,provinciais,distritais,rotas,etapa_distrital,etapa_arequipa):
        raw=raw.replace(forma,novo)
    b=(b'            if symbol == "fl26_swiss_peru_etapa" then'+sep+novo+sep+
       b'                key = symbol .. ":" .. data[1] .. ":" .. data[4]'+sep+
       b'            end'+sep)
    check(raw.count(a)==1,'Chave de chamada Brasil divergente')
    if b not in raw:
        raw=raw.replace(a,a+b)
    grupo=b'            if symbol == "fl26_swiss_peru_grupos" then'+sep
    if grupo not in raw:
        raw=raw.replace(a+b,a+b+grupo+
            b'                assert(data[5] and #data == 8 + data[5], "passagem de grupos da Copa Peru invalida")'+sep+
            b'                key = symbol .. ":" .. data[1] .. ":" .. data[3]'+sep+b'            end'+sep)
    return raw


def testar_leitor(raw):
    sys.path.insert(0,str(PROJECT/'.work/ordem2-brasil/lua_vm'))
    from lupa.luajit21 import LuaRuntime
    lua=LuaRuntime();mod=lua.execute(raw)
    parse=lua.eval('function(m,s) return m.parse(s:gmatch("[^\\r\\n]+")) end')
    amostras={'fl26_swiss_peru_etapa':'2026 3 3 63014 64040 1 6 65475 48 0 192',
              'fl26_swiss_peru_grupos':'2026 63049 63050 4 2 3 6 0 1 2'}
    nomes_swiss=tuple(n for n in SWISS_MANIFESTOS if (n+' = true').encode() in raw)
    entradas=[*(f'xline {n} '+amostras.get(n,'2027 79840') for n in nomes_swiss),
              *(f'jline {n} 2028 79840' for n in JOIN_MANIFESTOS)]
    out=parse(mod,'\n'.join(entradas))
    for chave,nomes in (('swiss',nomes_swiss),('join',JOIN_MANIFESTOS)):
        check([x[1] for x in out[chave].values() if x[1] in nomes]==list(nomes),'Manifesto perdido no leitor Lua')
    prefixo='xline fl26_swiss_peru_etapa '
    rotas=['2026 3 3 63014 64040 1 6 65475 48 0 192','2026 3 4 63015 64039 1 18 65475 36 0 170']
    if b'#data == (data[3] == 6 and' in raw:
        rotas.append('2026 3 6 63037 63038 6 8 65475 22 0 178 257 2 258 1')
    if b'#data == 12 and data[2] <= 2' in raw or b'#data == 12 and (data[2] <= 2' in raw:
        rotas.extend(('2026 2 2 63042 64066 1 5 63023 5 0 129 7','2026 1 2 63043 64067 1 6 63023 1 1 59 0'))
    if b'data[2] == 1 and 16 or 15' in raw:
        rotas.append('2026 1 6 63059 63060 6 8 63055 4 0 52 258 2 1 257 0')
    if b'data[7] >= 6' in raw:
        rotas.append('2026 1 1 63074 63074 55 11 63076 0 0 59 10')
    if b'data[4] == 63080 and data[8] == 63029' in raw:
        rotas.append('2026 2 1 63080 63080 15 6 63029 3 0 154 12')
    if b'data[4] == 63082 and data[8] == 63041' in raw:
        rotas.append('2026 2 5 63082 63083 6 20 63041 0 0 120 3 4')
    if b'local tabela_utc' in raw:
        rotas.extend(('2027 1 1 63234 63234 28 8 63236 0 0 52 1 2','2027 1 1 63235 63235 10 5 63236 7 0 52 8'))
    for rota in rotas:
        chamadas=list(parse(mod,prefixo+rota)['swiss'].values())
        check(len(chamadas)==1 and chamadas[0][1]=='fl26_swiss_peru_etapa' and
              list(chamadas[0][2].values())==list(map(int,rota.split())),f'Rota peruana perdida: {rota}')
    check(len(parse(mod,'\n'.join(prefixo+r for r in rotas))['swiss'])==len(rotas),
          'Carregar as rotas peruanas juntas perdeu uma inscrição')
    try:
        parse(mod,prefixo+'2026 3 3 63014 64040 1 6 65475 48 0')
    except Exception as exc:
        check('rota local da Copa Peru invalida' in str(exc),'Falha inesperada na rota peruana truncada')
    else:
        raise ValueError('O leitor aceitou uma rota peruana truncada')
    try:
        parse(mod,'xline fl26_swiss_fora_da_lista 2027 79840')
    except Exception as exc:
        check('chamada Brasil inválida' in str(exc),'Falha inesperada no leitor Lua')
    else:
        raise ValueError('O leitor aceitou um símbolo fora da lista')
    return len(entradas)


def preservar_grade_nativa(fonte):
    for nome,a,b in (
        ('brasil_grid.h','  if (!plan) return custom ? 0 : -1;',
         '  if (!plan) return reg==335 && n==22 ? -1 : (custom ? 0 : -1);'),
        ('fl26swiss.c','      unsigned clubs = rec_count(record);\n      for (int j = 0; j < brgrid_count; j++) {',
         '      unsigned clubs = rec_count(record);\n'
         '      if (reg==335 && clubs==22) return 0;\n'
         '      for (int j = 0; j < brgrid_count; j++) {'),
    ):
        p=fonte/nome;s=p.read_text('utf8')
        if b in s:
            continue
        check(s.count(a)==1,'Grade nativa da B Metropolitana divergente em '+nome)
        p.write_text(s.replace(a,b),'utf8')


def compor(origem,destino):
    shutil.copytree(origem,destino,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe'))
    for nome,alteracoes in (
        ('brasil_grid.h',[('#define BRGRID_PAIRS 512','#define BRGRID_PAIRS 552')]),
        ('primera_b.h',[
            ('#define METRO_CLUBES 22','#define METRO_CLUBES 22\n#define METRO_MAX 24'),
            ('scores[METRO_CLUBES][METRO_CLUBES]','scores[METRO_MAX][METRO_MAX]'),
            ('const uint32_t* teams, br_row_t* order)\n{',
             'const uint32_t* teams, unsigned n, br_row_t* order)\n{\n  if (n<20 || n>METRO_MAX) return 0;'),
            ('rows[METRO_CLUBES]','rows[METRO_MAX]'),
            ('i<METRO_CLUBES','i<n'),('x<METRO_CLUBES','x<n'),('y<METRO_CLUBES','y<n'),
            ('x==METRO_CLUBES || y==METRO_CLUBES','x==n || y==n'),('metro_group(rows,METRO_CLUBES','metro_group(rows,n'),
        ]),
        ('brasil_regional.h',[
            ('    if (!rec || rec_count(rec)!=METRO_CLUBES || !metro_order(matches,cap,year,rec_clubs(rec),overall)) return 0;\n'
             '    memcpy(groups[0],overall,METRO_CLUBES*sizeof(*overall));\n    return 1;',
             '    unsigned n=rec?rec_count(rec):0;\n'
             '    if (!n || !metro_order(matches,cap,year,rec_clubs(rec),n,overall)) return 0;\n'
             '    memcpy(groups[0],overall,n*sizeof(*overall));\n    return (int)n;'),
        ]),
        ('primera_c_native.h',[
            ('  br_row_t tabela[METRO_CLUBES];\n  if (!rec || rec_count(rec)!=METRO_CLUBES || !metro_order(matches,count,year,rec_clubs(rec),tabela)) return 0;',
             '  br_row_t tabela[METRO_MAX];unsigned n=rec?rec_count(rec):0;\n'
             '  if (!n || !metro_order(matches,count,year,rec_clubs(rec),n,tabela)) return 0;'),
            ('tabela[METRO_CLUBES-','tabela[n-'),
        ]),
        ('copa_argentina_runtime.h',[
            ('    if (c.league==METRO_LIGA && c.cup==METRO_REDUCIDO && brreg_results(&c,2,&segundo,NULL) &&\n'
             '        brreg_tables(&c,ano,gr,geral)==METRO_CLUBES) {',
             '    int n;\n    if (c.league==METRO_LIGA && c.cup==METRO_REDUCIDO && brreg_results(&c,2,&segundo,NULL) &&\n'
             '        (n=brreg_tables(&c,ano,gr,geral))>=20) {'),
            ('for(unsigned j=1,n=2;j<METRO_CLUBES && n<5;j++)\n        if(!same_club(geral[j].club,segundo)) g[n++]',
             'for(int j=1,k=2;j<n && k<5;j++)\n        if(!same_club(geral[j].club,segundo)) g[k++]'),
        ]),
    ):
        p=destino/nome;s=p.read_text('utf8')
        for a,b in alteracoes:
            check(a in s,'Ponto da B Metropolitana divergente em '+nome+': '+a)
            s=s.replace(a,b)
        p.write_text(s,'utf8')
    preservar_grade_nativa(destino)
    subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26brasil.dll',
                    'fl26swiss.c','-lkernel32'],cwd=destino,check=True)


def grades(candidata):
    c=conferir(candidata,PROJECT/'.work/ordem2-raiz/regional/ensaio-02')['cenarios'][0]
    caem=c['movimentos'][2][2]+c['movimentos'][3][2]
    base=sorted(set(c['campos']['primera_b'])-set(caem))
    check(len(caem)==4 and len(base)==20,'Campo de referência divergente na B Metropolitana')
    return [grade_circular(335,base+caem[:n-20]) for n in (20,21,23,24)]


def receita(raw,grades):
    ls=raw.decode('utf8').splitlines()
    i,=[i for i,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_dates ')]
    for n in (38,46):
        ls[i]+=' '+' '.join(map(str,(335,n,*(44+259*j//(n-1) for j in range(n)))))
    for g in grades:
        ls.append('xline fl26_swiss_brgrid '+' '.join(map(str,g)))
    sep='\r\n' if b'\r\n' in raw else '\n'
    return (sep.join(ls)+sep).encode('utf8')


def testar(fonte,grades):
    with TemporaryDirectory(dir=fonte.parent) as t:
        exe=Path(t)/'mandos.exe'
        subprocess.run([ZIG,'cc','-O2','-I',fonte,DIR.parent/'prova_peru.c','-o',exe],check=True)
        return [subprocess.check_output([exe,'335'],input=' '.join(map(str,g)),text=True,encoding='utf8').strip()
                for g in grades]


def publicar(candidata,origem,fonte):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),'Selecione a candidata')
    s=candidata/'SiderAddons';m=s/'livecpk/_FL26Brasil';mods=s/'modules'
    dll='fl26brasil.dll';world='fl26world.txt';lua='brasil_config.lua';editor=candidata/'FL26 Mod Studio/pack/modules'
    p=(mods/dll,editor/dll);r=(m/world,mods/world)
    l=(mods/lua,editor/lua)
    antes={f:f.read_bytes() for f in (*p,*r,*l)}
    check(antes[p[0]]==antes[p[1]]==(origem/dll).read_bytes() and antes[r[0]]==antes[r[1]],'Origem divergente')
    check(antes[l[0]]==antes[l[1]],'Leitores Lua divergentes')
    g=grades(candidata);raw=receita(antes[r[0]],g);lib=(fonte/dll).read_bytes();loader=leitor(antes[l[0]])
    with TemporaryDirectory(dir=fonte.parent) as t:
        b=Path(t);(b/world).write_bytes(raw);validate(m,b)
    rec=candidata/'Conferencia/ordem2/metro-capacidade.json'
    check(not rec.exists(),'Capacidade da B já publicada')
    rel={'fonte':str(fonte.relative_to(PROJECT)),'limite_partidas':552,'mandos':testar(fonte,g),
         'controles':conferir_receita(fonte/dll,raw),'sha256_receita':sha256(raw).hexdigest(),
         'manifestos_lua':testar_leitor(loader),'sha256_leitor':sha256(loader).hexdigest(),
         'sha256_dll':sha256(lib).hexdigest(),
         'projecao':'Grades de 20, 21, 23 e 24 clubes com base nos acessos e descensos de referência. '
                    'O escritor escolhe a grade pela largura real do campo. As listas esportivas da edição ainda definem a inscrição.'}
    novos={**dict.fromkeys(p,lib),**dict.fromkeys(r,raw),**dict.fromkeys(l,loader),
           rec:(json.dumps(rel,ensure_ascii=False,indent=2)+'\n').encode()}
    return gravar(novos,{**antes,rec:None})


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('origem',type=Path);p.add_argument('fonte',type=Path);p.add_argument('--publicar',type=Path)
    a=p.parse_args();origem=a.origem.resolve(strict=True);fonte=a.fonte.resolve()
    if a.publicar:
        print([f.name for f in publicar(a.publicar.resolve(strict=True),origem,fonte)])
    else:
        compor(origem,fonte)
