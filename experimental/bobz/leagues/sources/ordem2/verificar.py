"""Reúne as verificações repetíveis da composição física da Ordem 2."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from inventario import inventario
from expandir import PROJECT, check


def executar(candidata,fonte):
    sider=candidata/'SiderAddons'
    mundo=sider/'livecpk/_FL26Brasil'
    dll=sider/'modules/fl26brasil.dll'
    check(dll.read_bytes()==(candidata/'FL26 Mod Studio/pack/modules/fl26brasil.dll').read_bytes()==(fonte/dll.name).read_bytes(),
          'A cópia compilada e as duas DLLs precisam ser idênticas')
    with dll.open('rb') as f:
        dll_hash=file_digest(f,'sha256').hexdigest()
    invent=inventario(candidata)
    check(len(invent['paises'])==10,'País ausente')
    rel={'sha256_receita':invent['sha256_receita'],'sha256_dll':dll_hash,'conferencias':{}}
    def ensaio(nome,cmd,entrada=None):
        resultado=subprocess.run(list(map(str,cmd)),cwd=PROJECT,input=entrada,capture_output=True,
                                 text=True,encoding='utf8',errors='replace')
        log=(resultado.stdout+'\n'+resultado.stderr).strip()
        if resultado.returncode:
            raise ValueError(f'{nome} falhou com {resultado.returncode}\n{log}')
        rel['conferencias'][nome]=log
    python=[sys.executable,'-X','utf8','-B']
    for script,args in [
            ('expansao/expandir.py',['--base',mundo]),('expansao/capacidade/test_capacidade.py',[]),
            ('expansao/ordem2/test_ordem2.py',[]),('expansao/piramides/test_grades.py',[]),
            ('expansao/piramides/test_piramides.py',[]),('expansao/brasil/test_regras.py',[]),
            ('expansao/piramides/test_pacena.py',[fonte]),('expansao/conmebol/test_reducido.py',[candidata,fonte]),
            ('expansao/conmebol/test_integracao_piramides.py',[candidata]),
            ('framework/verificar_candidata.py',[candidata])]:
        ensaio(script,[*python,script,*args])
    conf=candidata/'Conferencia/ordem2'
    selecoes=conf/'selecoes-regionais.json'
    if selecoes.is_file():
        from selecoes_regionais_integrar import conferir_series_ofi, testar_nativo
        sys.path.insert(0,str(PROJECT/'expansao/piramides'))
        from test_campos_seriados import testar_carga
        reg=json.loads(selecoes.read_bytes())
        chave=conf/'ofi-eliminatorias-2026.json'
        eliminatorias=json.loads(chave.read_bytes()) if chave.is_file() else None
        testar_nativo(reg,fonte,eliminatorias)
        blocos=testar_carga(sider/'modules',mundo,sider/'modules/brasil_config.lua',dll)
        contagem=(mundo/'fl26world.txt').read_text('utf8').splitlines()
        check(blocos==sum(l.startswith('fieldblock ') for l in contagem) and blocos>=98,
              'Carga composta das seleções regionais divergente')
        rel['conferencias']['Calendário e convocações OFI/UFI']='34 mandos, transferências, recarga e filtro de slot em bancada'
        script='expansao/ordem2/test_selecoes_regionais_banco.py'
        ensaio(script,[*python,script,'--candidata',candidata])
        if (conf/'vinculos-copia-integrada.json').is_file():
            prova=PROJECT/'.work/ordem2-raiz/selecoes-equivalentes/recarga-vinculos-nativa-01/provar.py'
            ensaio('OFI/UFI · transferências e lista recarregada no processo novo',
                   [*python,prova,'--fonte',fonte])
        if (conf/'v3-copia-integrada.json').is_file():
            prova=PROJECT/'.work/ordem2-raiz/selecoes-equivalentes/recarga-vinculos-v3/provar.py'
            ensaio('OFI/UFI · doador indisponível e validação integral da lista retida',
                   [*python,prova,'--fonte',fonte])
        if (conf/'copa-pais-copia-integrada.json').is_file():
            prova=PROJECT/'.work/ordem2-raiz/matriz-edicoes-2027/provar_copa_pais_composta.py'
            ensaio('Copa País · duas edições com calendário, elencos e campeões',
                   [*python,prova,candidata,fonte])
        calendario=conf/'ofi-fase-series-2026.json'
        if calendario.is_file():
            series=json.loads(calendario.read_bytes())
            rel['conferencias']['Séries da OFI']=conferir_series_ofi(series,reg,fonte)
            if eliminatorias is not None:
                from ofi_selecoes_2026 import conferir
                rel['conferencias']['Eliminatórias da OFI']=conferir(series,eliminatorias)
        projecao=conf/'referencia-selecoes-2026.json'
        if projecao.is_file():
            from selecoes_regionais_referencia import conferir_filiacoes
            rel['conferencias']['Filiações e elencos regionais']=conferir_filiacoes(
                candidata,reg,json.loads(projecao.read_bytes()),fonte)
        if any(l.startswith('xline fl26_swiss_sr_ofi 2026') for l in contagem):
            script='expansao/ordem2/test_ofi_selecoes_carreira.py'
            ensaio('Carreira regional da OFI',[*python,script,conf,fonte])
        if (conf/'ufi-encadeamento-projetado.json').is_file():
            script='expansao/ordem2/test_interligas_encadeamento.py'
            ensaio('Encadeamento projetado da UFI',[*python,script])
    if (conf/'pisco-copia-integrada.json').is_file():
        prova=PROJECT/'.work/ordem2-raiz/matriz-edicoes-2027/pisco_composta.py'
        ensaio('Pisco · final, duas vagas de Ica e recarga',[*python,prova,candidata,fonte.parent])
    if (conf/'pisco-grupos-copia-integrada.json').is_file():
        prova=PROJECT/'.work/ordem2-raiz/peru-departamentos/pendencias-rotas-188/provar_pisco_grupos_nativo.py'
        ensaio('Pisco · grupos, semifinais, final e duas vagas em recarga nova',
               [*python,prova,fonte,'--aplicada'])
    camada_tarija=conf/'tarija-apf-copia-integrada.json'
    if camada_tarija.is_file():
        pasta=PROJECT/'.work/ordem2-raiz/matriz-edicoes-2027'
        recuperacao=['--recuperacao','--reinicio'] if 'recuperacao_tarija' in json.loads(camada_tarija.read_bytes()) else []
        ensaio('Tarija · campos, atos de cenário, recarga e vagas da Simón',
               [*python,pasta/'tarija-2026/provar_virada.py',fonte,'--carreira',*recuperacao])
        ensaio('Copa Paraguay · atos nos triangulares sem mutação da partida',
               [*python,pasta/'copa-paraguay-atos-194/provar.py',fonte,'--aplicada'])
    if (conf/'simon-acf-copia-integrada.json').is_file():
        prova=PROJECT/'.work/ordem2-raiz/matriz-edicoes-2027/santa-cruz-acf-2026/provar_abertura_acf.py'
        ensaio('Simón Bolívar · vagas da ACF com e sem fecho de Tarija',
               [*python,prova,fonte,mundo])
    if (conf/'brasil-abertura-copia-integrada.json').is_file():
        prova=PROJECT/'.work/ordem2-raiz/matriz-edicoes-2027/brasil-acessos-195/provar_copia.py'
        ensaio('Brasil · Séries A/B, fase 5 e dois campos históricos',
               [*python,prova,candidata,fonte])
    if (conf/'final-copa-brasil-copia-integrada.json').is_file():
        prova=PROJECT/'.work/ordem2-raiz/matriz-edicoes-2027/provar_final_copa_brasil.py'
        ensaio('Copa do Brasil · finalistas do RID 31 conforme o calendário', [*python,prova,candidata,fonte])
    if (conf/'finalistas-copa-brasil-copia-integrada.json').is_file():
        prova=PROJECT/'.work/ordem2-raiz/matriz-edicoes-2027/copa-brasil-vice-193/provar.py'
        ensaio('Copa do Brasil · finalistas do RID 31 após recarga', [*python,prova,fonte])
    pacasmayo=conf/'pacasmayo-provincial-integracao.json'
    if pacasmayo.is_file():
        from test_pacasmayo import testar
        prova=json.loads(pacasmayo.read_bytes())
        check(prova['sha256_dll']==dll_hash and prova['sha256_receita']==rel['sha256_receita'],
              'O recibo de Pacasmayo diverge da composição')
        rel['conferencias']['Encadeamento da provincial de Pacasmayo']=testar(fonte,mundo/'fl26world.txt')
    supercopa_futve=conf/'supercopa-futve-integracao.json'
    if supercopa_futve.is_file():
        prova=json.loads(supercopa_futve.read_bytes())
        check(prova['sha256_dll']==dll_hash and prova['sha256_receita']==rel['sha256_receita'],
              'O recibo da Supercopa venezuelana diverge da composição')
        script='expansao/ordem2/provar_supercopa_futve.py'
        ensaio('Supercopa da Venezuela',[*python,script,fonte,'--original'])
    departamentos=conf/'copa-peru-departamentos.json'
    if departamentos.is_file():
        r=json.loads(departamentos.read_bytes())
        check(r['sha256_dll']==dll_hash and r['sha256_receita']==rel['sha256_receita'],
              'A prova departamental precisa corresponder aos módulos e à receita instalados')
        from copa_peru_carreira import testar_leitor
        leitor=sider/'modules/brasil_config.lua'
        raw=leitor.read_bytes()
        check(raw==(candidata/'FL26 Mod Studio/pack/modules/brasil_config.lua').read_bytes(),
              'Leitores Lua da Copa Perú divergem')
        testar_leitor(raw)
        rel['conferencias']['Leitor das etapas locais da Copa Perú']='Tacna e Ayacucho carregadas separadamente'
    if (conf/'interior-argentina.json').is_file():
        script='expansao/ordem2/regional/interior_runtime.py'
        ensaio(script,[*python,script,'.',fonte,'--teste',candidata])
        script='expansao/ordem2/regional/abertura_argentina.py'
        ensaio(script,[*python,script,candidata,'--prova-nativa'])
    if (conf/'interior-abertura-integracao.json').is_file():
        script='expansao/ordem2/regional/provar_interior_abertura.py'
        ensaio('Interior em carreira nova',[*python,script,candidata,fonte])
    if (conf/'regional-abertura-projetada-2027.json').is_file():
        sys.path.insert(0,str(PROJECT/'expansao/ordem2/regional'))
        from regional_2027 import testar_carreira
        dados=json.loads((conf/'regional-abertura-projetada-2027.json').read_bytes())
        testar_carreira(fonte,dados)
        rel['conferencias']['Regional Amateur 2027']='181 clubes, 340 jogos, 96 eliminatórias e 16 vagas ao Interior'
        sys.path.remove(str(PROJECT/'expansao/ordem2/regional'))
    for nome,etapa in (('arequipa-cercado-integracao','cercado'),
                       ('pichincha-integracao','pichincha')):
        if (conf/(nome+'.json')).is_file():
            recibo=json.loads((conf/(nome+'.json')).read_bytes())
            check(recibo['sha256_dll']==dll_hash and recibo['sha256_receita']==rel['sha256_receita'],
                  f'A prova {etapa} precisa corresponder à composição instalada')
            ensaio(nome,[*python,'expansao/ordem2/provar_locais_andinos.py',etapa,fonte,candidata])
    if (conf/'pichincha-abertura-copia-integrada.json').is_file():
        prova=PROJECT/'.work/ordem2-raiz/matriz-edicoes-2027/pichincha-abertura-192/provar_composta.py'
        ensaio('Pichincha 2027 · provincial, Ascenso e recarga', [*python,prova,candidata,fonte.parent])
    if (conf/'ufi-nativo-2026-27.json').is_file():
        script='expansao/ordem2/provar_ufi_nativo.py'
        meta=conf/'selecoes-regionais.json'
        with TemporaryDirectory(dir=fonte.parent) as tmp:
            for i in range(2):
                ensaio(f'UFI nativa 2026/27 · cenário {i+1}',[*python,script,fonte,fonte,meta,
                       '--candidata',candidata,'--palco',Path(tmp)/str(i),'--cenario',i])
        if (conf/'ufi-abertura-referencia.json').is_file():
            ensaio('UFI · 16 séries da referência sem vagas complementares',
                   [*python,script,fonte,fonte,meta,'--abertura'])
    if (conf/'regional-integracao.json').is_file():
        script='expansao/brasil/test_joinville_rest.py'
        ensaio(script,[*python,script,fonte,mundo/'fl26world.txt'])
        script='expansao/brasil/test_desempate.py'
        ensaio(script,[*python,script,sider/'modules/brasil_config.lua','--instalado',
                       '--bibliotecas',PROJECT/'.work/ordem2-brasil/lua_vm'])
    if (conf/'capacidade-inscricoes-compostas.json').is_file():
        from contextlib import redirect_stdout
        from io import StringIO
        from expandir import index, table_dir
        sys.path[:0]=[str(PROJECT/'.work/exp-capacidade-rid/python'),str(PROJECT/'expansao/capacidade')]
        from test_busca_regulamentos import ensaiar
        rids=sorted(index(table_dir(mundo)/'CompetitionRegulation.bin','CompetitionRegulation'))
        referencia=PROJECT/'.work/ordem2-raiz/peru-departamentos/FL_2027-referencia.exe'
        with redirect_stdout(StringIO()) as out:
            ensaiar(referencia,candidata,rids)
        rel['conferencias']['Leitor FL27 dos regulamentos compostos']=out.getvalue().strip()
    if (conf/'regional-fechamento.json').is_file():
        regional=json.loads((conf/'regional-fechamento.json').read_bytes())
        script='expansao/ordem2/regional/test_capacidade.py'
        ensaio(script,[*python,script,PROJECT/regional['banco'],fonte,'--ja-aplicado'])
        check('16 vagas permanecem legíveis' in rel['conferencias'][script],'Retenção do Regional ausente')
    paulista=conf/'paulista-a1-2027.json'
    if paulista.is_file():
        prova=json.loads(paulista.read_bytes())
        check(prova['sha256_dll']==dll_hash and prova['sha256_receita']==rel['sha256_receita'],
              'O recibo da tabela paulista diverge da composição')
        script='expansao/brasil/paulista_a1_2027.py'
        ensaio('Tabela oficial do Paulistão A1 2027',[*python,script,candidata,fonte])
    pre_lib=conf/'copa-brasil-pre-lib-2027.json'
    if pre_lib.is_file():
        prova=json.loads(pre_lib.read_bytes())
        check(prova['sha256_dll']==dll_hash and prova['sha256_receita']==rel['sha256_receita'],
              'O recibo da quinta fase da Copa do Brasil diverge da composição')
        script='expansao/brasil/copa_brasil_pre_lib_2027.py'
        ensaio('Copa do Brasil 2027 · janelas e abertura',[*python,script,fonte,'--receita',mundo/'fl26world.txt'])
    if 'xline fl26_swiss_sp_adesoes ' in (mundo/'fl26world.txt').read_text('utf8'):
        script='expansao/brasil/test_adesoes.py'
        ensaio(script,[*python,script,fonte,mundo/'fl26world.txt'])
    if (conf/'primera-c-argentina.json').is_file():
        script='expansao/ordem2/test_primera_c.py'
        ensaio(script,[*python,script,fonte])
    if (conf/'promocional-argentina.json').is_file():
        script='expansao/ordem2/test_promocional.py'
        ensaio(script,[*python,script,fonte])
    if (conf/'supercopa-ofi.json').is_file():
        script='expansao/ordem2/uruguai/test_supercopa_ofi.py'
        ensaio(script,[*python,script,fonte])
    if (conf/'ofi-virada.json').is_file():
        script='expansao/ordem2/uruguai/test_ofi_virada.py'
        ensaio(script,[*python,script,fonte])
    if (conf/'tradicion-copera.json').is_file():
        script='expansao/ordem2/test_tradicion_estado.py'
        ensaio(script,[*python,script,fonte])
    if (conf/'peru-direitos-inferiores.json').is_file():
        script='expansao/ordem2/test_peru_inferiores.py'
        ensaio(script,[*python,script,fonte])
    if (conf/'liga2-fases-finais.json').is_file():
        script='expansao/ordem2/test_liga2_fases.py'
        ensaio(script,[*python,script,fonte])
    if (conf/'liga1-playoffs.json').is_file():
        script='expansao/ordem2/test_liga1.py'
        ensaio(script,[*python,script,fonte])
    if (conf/'copa-paraguai.json').is_file():
        script='expansao/ordem2/test_apf_copa.py'
        ensaio(script,[*python,script,fonte])
    if (conf/'honor-supercopa-paraguai.json').is_file():
        script='expansao/ordem2/test_apf_honor.py'
        ensaio(script,[*python,script,fonte])
    if (conf/'nacional-b-paraguai.json').is_file():
        script='expansao/ordem2/test_apf_nacional_b.py'
        ensaio(script,[*python,script,fonte])
    if (conf/'copa-caliente.json').is_file():
        script='expansao/ordem2/test_caliente.py'
        ensaio(script,[*python,script,fonte])
    if (conf/'liga3-peru.json').is_file():
        script='expansao/ordem2/test_liga3.py'
        ensaio(script,[*python,script,fonte])
    if (conf/'copa-peru.json').is_file():
        script='expansao/ordem2/test_copa_peru.py'
        ensaio(script,[*python,script,fonte])
    if (conf/'copa-peru-tacna.json').is_file():
        script='expansao/ordem2/copa_peru_local.py'
        ensaio(script,[*python,script])
    if (conf/'chile-segunda.json').is_file():
        script='expansao/ordem2/test_chile_segunda.py'
        ensaio(script,[*python,script,fonte])
    if (conf/'copa-chile.json').is_file():
        script='expansao/ordem2/test_copa_chile_nacional.py'
        ensaio(script,[*python,script,fonte])
    if (conf/'supercopa-chile.json').is_file():
        script='expansao/ordem2/test_supercopa_chile.py'
        ensaio(script,[*python,script,fonte])
    if (conf/'chile-anfa.json').is_file():
        script='expansao/ordem2/test_chile_anfa.py'
        ensaio(script,[*python,script,fonte])
    if (conf/'copa-colombia.json').is_file():
        script='expansao/ordem2/test_copa_colombia.py'
        ensaio(script,[*python,script,fonte])
    if (conf/'colombia-ascenso.json').is_file():
        script='expansao/ordem2/test_colombia_ascenso.py'
        ensaio(script,[*python,script,fonte])
    if (conf/'superliga-colombia.json').is_file():
        script='expansao/ordem2/test_superliga_colombia.py'
        ensaio(script,[*python,script,fonte])
    if (conf/'copa-auf.json').is_file():
        script='expansao/ordem2/uruguai/test_copa_auf.py'
        ensaio(script,[*python,script,fonte])
    if (conf/'primera-auf.json').is_file():
        script='expansao/ordem2/uruguai/test_primera_auf.py'
        ensaio(script,[*python,script,fonte])
    if (conf/'segunda-auf.json').is_file():
        script='expansao/ordem2/uruguai/test_segunda_auf.py'
        ensaio(script,[*python,script,fonte])
    if (conf/'copas-janeiro-auf.json').is_file():
        script='expansao/ordem2/uruguai/test_copas_janeiro.py'
        ensaio(script,[*python,script,fonte])
    if (conf/'federal-a-fases.json').is_file():
        script='expansao/ordem2/test_federal_a_fases.py'
        ensaio(script,[*python,script,fonte])
    for recibo,script in [('escobar','escobar'),('complemento-elencos-federal','completar_federal')]:
        if (conf/f'{recibo}.json').is_file():
            caminho=f'expansao/ordem2/{script}.py'
            ensaio(caminho,[*python,caminho,candidata])
    if (conf/'primera-nacional.json').is_file():
        script='expansao/ordem2/test_primera_nacional.py'
        ensaio(script,[*python,script,fonte])
    if (conf/'copa-argentina.json').is_file():
        script='expansao/ordem2/test_copa_argentina.py'
        ensaio(script,[*python,script,fonte])
    if (conf/'liga-profesional.json').is_file():
        script='expansao/ordem2/test_liga_profesional.py'
        ensaio(script,[*python,script,fonte])
    if (conf/'virada-liga-profesional.json').is_file():
        raiz=PROJECT/'.work/ordem2-raiz'
        profissional=conf/'virada-paraguai-honor-intermedia.json'
        join=next((raiz/pasta for recibo,pasta in (
            ('virada-paraguai-b-c','paraguai/bc-join-02'),
            ('virada-ascenso-equador','equador-2027/ascenso-join-01'),
        ) if (conf/f'{recibo}.json').is_file()),raiz/'lpf/join-01')
        if profissional.is_file():
            join=PROJECT/json.loads(profissional.read_bytes()).get('fonte_join','.work/ordem2-raiz/paraguai/prof-join-01')
        virada_promocional=conf/'virada-promocional-argentina.json'
        if virada_promocional.is_file():
            join=PROJECT/json.loads(virada_promocional.read_bytes())['fonte_join']
        virada_intermedia=conf/'virada-paraguai-intermedia-inferiores.json'
        if virada_intermedia.is_file():
            join=PROJECT/json.loads(virada_intermedia.read_bytes())['fonte_join']
        anfa=conf/'chile-inscricoes.json'
        if anfa.is_file():
            join=PROJECT/json.loads(anfa.read_bytes())['fonte_join']
        impar=conf/'virada-paraguai-impar.json'
        if impar.is_file():
            join=PROJECT/json.loads(impar.read_bytes())['fonte_join']
        argentina=conf/'virada-argentina-inscricoes.json'
        if argentina.is_file():
            join=PROJECT/json.loads(argentina.read_bytes())['fonte_join']
        inscricoes=conf/'capacidade-inscricoes-compostas.json'
        if inscricoes.is_file():
            join=PROJECT/json.loads(inscricoes.read_bytes())['fonte_join']
        nome='fl26join.dll'
        check((join/nome).read_bytes()==(sider/'modules'/nome).read_bytes() ==
              (candidata/'FL26 Mod Studio/pack/modules'/nome).read_bytes(),'Join da virada argentina divergente')
        if inscricoes.is_file():
            with (join/nome).open('rb') as f:
                rel['sha256_join']=file_digest(f,'sha256').hexdigest()
            script='expansao/piramides/test_campos_seriados.py'
            ensaio('Carga conjunta dos blocos de inscrição',[*python,script,join,mundo,
                   sider/'modules/brasil_config.lua','--carga','--swiss',dll])
        if (conf/'colombia-c2-copia-integrada.json').is_file():
            matriz=PROJECT/'.work/ordem2-raiz/matriz-edicoes-2027'
            script=matriz/'colombia-primera-c/verificar_c2.py'
            ensaio('Colômbia C.2 · inscrição, temporadas e troca com C.1',
                   [*python,script,candidata,join.parent])
        if (conf/'utcubamba-copia-integrada.json').is_file():
            script=(PROJECT/'.work/ordem2-raiz/peru-departamentos/rota-adicional-2027/provar_utcubamba.py')
            ensaio('Utcubamba · inscrição provincial, resultados e recarga',
                   [*python,script,fonte,candidata])
        if (conf/'metro-ufi-copia-integrada.json').is_file():
            ensaio('B Metropolitana · duelo e descensos na virada após recarga',
                   [*python,matriz/'argentina-desempates/provar_metro_virada.py',candidata,fonte,join])
            ensaio('Interligas · exclusão de seleções da vaga de clube',
                   [*python,matriz/'ufi-vagas-auditoria-02/testar_bloqueio.py',join,candidata])
        if (conf/'dimayor-copia-integrada.json').is_file():
            dimayor=matriz/'dimayor-desempate-bancada'
            ensaio('DIMAYOR · três RIDs e leitura de atos projetados',
                   [*python,dimayor/'provar_carga.py',fonte.parent,mundo])
            ensaio('DIMAYOR · agenda, último classificado e descensos',
                   [*python,dimayor/'provar.py','--fonte',fonte])
            rel_dimayor=json.loads((conf/'dimayor-copia-integrada.json').read_bytes())
            if 'primera_b_sidecar_sha256' in rel_dimayor:
                camada_turno=conf/'bagua-apf-metro-copia-integrada.json'
                rel_sidecar=json.loads(camada_turno.read_bytes()) if camada_turno.is_file() else rel_dimayor
                with (fonte/'primera_c_native.h').open('rb') as f:
                    check(file_digest(f,'sha256').hexdigest()==rel_sidecar['primera_b_sidecar_sha256'],
                          'Fonte do sidecar da Primera B divergente')
                script=matriz/'argentina-desempates/turno-integracao-01/provar_recarga.py'
                ensaio('B Metropolitana · arquivo de estado com virada de ano',
                       [*python,script,'--ja-corrigida','--fonte',fonte,'--candidata',candidata])
        if (conf/'bagua-cumba-copia-integrada.json').is_file():
            distritos=PROJECT/'.work/ordem2-raiz/peru-departamentos/rota-adicional-2027'
            ensaio('Bagua Grande · liguilla, final e duas vagas para Utcubamba',
                   [*python,distritos/'bagua-nativa/provar.py',fonte])
            ensaio('Cumba · semifinal, final e vaga para Utcubamba',
                   [*python,distritos/'cumba-nativa/provar.py','--ja-composta',fonte.parent])
        if (conf/'bagua-apf-metro-copia-integrada.json').is_file():
            ensaio('Bagua cidade · classificados, vizinhos e recarga da provincial',
                   [*python,distritos/'amazonas-rota-extra-01/provar.py','--ja-composta',fonte.parent])
            ensaio('Primera C APF · suspensão, readmissão e fecho legado',
                   [*python,matriz/'apf-c-readmissao-01/testar.py',fonte,join])
            turno=matriz/'argentina-desempates/turno-agenda-01/provar.py'
            ensaio('B Metropolitana · turno de três ou mais após recarga',
                   [*python,turno,'--ja-composta',fonte.parent])
            ensaio('B Metropolitana · compilação normal mantém o turno inativo',
                   [*python,turno,'--ja-composta',fonte.parent,'--sem-ativacao'])
        if (conf/'auf-apf-copia-integrada.json').is_file():
            ensaio('Primera AUF · desempates, título e recarga',
                   [*python,matriz/'auf-empate-01/provar.py','--fonte',fonte])
        if anfa.is_file():
            script='expansao/ordem2/chile_inscricoes.py'
            ensaio(script,[*python,script,fonte,join,fonte,join,'--teste'])
        if (conf/'chile-admissoes-2027.json').is_file():
            script='expansao/ordem2/provar_anfa_admissoes.py'
            ensaio('Virada ANFA · Tercera A com 14, 15 ou 16 clubes',
                   [*python,script,join,candidata,'--swiss',fonte])
        if 'fl26_join_sp_escolha = true' in (sider/'modules/brasil_config.lua').read_text('utf8'):
            script='expansao/brasil/test_escolha.py'
            ensaio(script,[*python,script,join,dll])
        if (conf/'futve2-zamora.json').is_file():
            script='expansao/conmebol/test_ascenso_futve2.py'
            ensaio(script,[*python,script,candidata,fonte,join])
        script='expansao/ordem2/liga_profesional_virada.py'
        ensaio(script,[*python,script,join,join,'--teste'])
        if (conf/'virada-ascenso-equador.json').is_file():
            script='expansao/ordem2/ascenso_ec_virada.py'
            ensaio(script,[*python,script,join,join,'--teste'])
        for recibo,teste in [('virada-paraguai-b-c','test_apf_bc'),
                              ('virada-paraguai-honor-intermedia','test_apf_profissionais')]:
            if (conf/f'{recibo}.json').is_file():
                script=f'expansao/ordem2/{teste}.py'
                ensaio(script,[*python,script,fonte,join])
        if virada_promocional.is_file():
            script='expansao/ordem2/promocional_virada.py'
            ensaio(script,[*python,script,join,join,'--teste',fonte])
        if virada_intermedia.is_file():
            script='expansao/ordem2/test_apf_intermedia.py'
            ensaio(script,[*python,script,fonte,join])
        if argentina.is_file():
            script='expansao/ordem2/regional/virada_integrar.py'
            ensaio(script,[*python,script,fonte,join,fonte,join,'--testar',candidata])
    if (conf/'copa-peru-carreira.json').is_file():
        script='expansao/ordem2/copa_peru_carreira.py'
        lote=conf/'copa-peru-tabelas.json'
        args=['--lote',lote] if lote.is_file() else []
        if args:
            r=json.loads(lote.read_bytes())
            check(r['sha256_dll']==dll_hash and r['sha256_receita']==rel['sha256_receita'],
                  'A prova do lote peruano diverge da candidata')
        ensaio(script,[*python,script,fonte,fonte,'--testar',*args])
        if (conf/'arequipa-provincial-integracao.json').is_file():
            from copa_peru_arequipa_provincial import dadostemporada, testar_cadeia
            edicao=json.loads((conf/'arequipa-provincial-2026.json').read_bytes())
            conciliacao=json.loads((conf/'arequipa-provincial-conciliacao.json').read_bytes())
            anos=(2026,2027) if (conf/'copa-peru-abertura-2027.json').is_file() else (2026,)
            rel['conferencias']['Encadeamento da provincial de Arequipa']=testar_cadeia(
                fonte,edicao,dadostemporada(edicao,conciliacao),anos)
        if (fonte/'copa_peru_lambayeque_motor.h').is_file():
            from copa_peru_carreira import ZIG, potes
            linhas=(mundo/'fl26world.txt').read_text('utf8').splitlines()
            prefixo='xline fl26_swiss_peru_etapa 2026 '
            rotas=[list(map(int,linha.split()[2:])) for linha in linhas if linha.startswith(prefixo)]
            nacional=[r[8] for r in rotas if r[1]==3 and r[7]==65475]
            check(sorted(nacional)==[i for i,vaga in enumerate(potes()) if vaga],
                  'As rotas departamentais precisam cobrir os 25 pares de vagas de 2026')
            rel['conferencias']['Cobertura da Copa Perú em 2026']={
                'distritais':sum(r[1]==1 for r in rotas),'provinciais':sum(r[1]==2 for r in rotas),
                'departamentais':len(nacional)}
            referencia=PROJECT/'.work/ordem2-raiz/peru-departamentos/FL_2027-referencia.exe'
            with TemporaryDirectory(dir=fonte.parent) as tmp:
                exe=Path(tmp)/'gancho.exe'
                teste=PROJECT/'expansao/ordem2/test_copa_peru_motor.c'
                subprocess.run([ZIG,'cc','-O2','-UNDEBUG','-fno-sanitize=undefined','-I',fonte,
                                teste,'-o',exe,'-lkernel32'],check=True)
                ensaio('Instalação offline dos ganchos de Lambayeque',[exe,referencia])
    if (conf/'copas-argentinas.json').is_file():
        script='expansao/ordem2/test_copas_argentinas.py'
        ensaio(script,[*python,script,fonte])
    for comprovante,teste in [('equador-2027','test_equador_2027'),('copa-equador','test_copa_equador'),
                              ('copa-liga-equador','test_copa_liga_ec'),('ascenso-equador','test_ascenso_ec')]:
        if (conf/f'{comprovante}.json').is_file():
            script=f'expansao/ordem2/{teste}.py'
            ensaio(script,[*python,script,fonte])
    if (conf/'primera-c-paraguai.json').is_file():
        script='expansao/ordem2/test_apf_c.py'
        ensaio(script,[*python,script,fonte])
    if (conf/'interligas-2026-27.json').is_file():
        script='expansao/ordem2/interligas.py'
        ensaio(script,[*python,script])
    if (conf/'finais-liga-futve.json').is_file():
        script='expansao/conmebol/test_futve_finais.py'
        ensaio(script,[*python,script,fonte])
    for recibo,teste in [('futve2-zamora','test_futve2'),('copa-venezuela-integracao','test_copa_futve')]:
        if (conf/f'{recibo}.json').is_file():
            script=f'expansao/conmebol/{teste}.py'
            ensaio(script,[*python,script,candidata,fonte])
    for divisao in ('a','b'):
        if (conf/f'ofi-{divisao}.json').is_file():
            script=f'expansao/ordem2/uruguai/test_ofi_{divisao}.py'
            ensaio(script,[*python,script,fonte])
    if (conf/'simon-carreira.json').is_file():
        script='expansao/piramides/test_simon_carreira.py'
        ensaio(script,[*python,script,fonte,candidata])
    if (conf.parent/'cadastros-simon-bolivar.json').is_file():
        script='expansao/ordem2/verificar_elencos_procedurais.py'
        ensaio(script,[*python,script,candidata])
    linhas=(mundo/'fl26world.txt').read_text('utf8').splitlines()
    with TemporaryDirectory(dir=PROJECT/'.work') as pasta:
        exe=Path(pasta)/'peru.exe'
        ensaio('compilar escritor Peru',[PROJECT/'.work/zig-0.15.2/ziglang/zig.exe','cc','-O2',
                                         '-I',fonte,'expansao/ordem2/prova_peru.c','-o',exe])
        rids=[226,25600,27648,29696,31744]
        if (conf/'honor-supercopa-paraguai.json').is_file():
            rids.append(225)
        if (conf/'liga2-peru.json').is_file():
            rids.append(344)
        if (conf/'chile-anfa.json').is_file():
            rids.extend((325,427))
        if (conf/'primera-auf.json').is_file():
            rids.append(227)
        if (conf/'segunda-auf.json').is_file():
            rids.append(345)
        if (conf/'primera-nacional.json').is_file():
            rids.extend((333,334))
        if (conf/'copa-peru-tabelas.json').is_file():
            rids.extend((63017,63019,63020))
        rids.extend(rid for rid in (63021,63022,63023,63026,63028,63030,63032,63034,63036,63037,63038,63040,
                                    63043,63044,63045,63046,63047,63048,63049,63050,63051,63052,63053,63054,63055,
                                    63057,63058,63059,63060,63063,63071,63073,63074,63075,63078,63079,63080,
                                    63081,63082,63083,63085,63095)
                    if any(l.startswith(f'xline fl26_swiss_brgrid {rid} ') for l in linhas))
        for rid in rids:
            grade,=[l.removeprefix('xline fl26_swiss_brgrid ') for l in linhas
                    if l.startswith(f'xline fl26_swiss_brgrid {rid} ')]
            ensaio(f'Mandos do RID {rid} em três campos',[exe,rid],grade+'\n')
        if (conf/'apf-inferiores.json').is_file():
            for l in linhas:
                if l.startswith(('xline fl26_swiss_brgrid 342 ','xline fl26_swiss_brgrid 343 ')):
                    grade=l.removeprefix('xline fl26_swiss_brgrid ')
                    rid,bits,*_=map(int,grade.split())
                    ensaio(f'Mandos do RID {rid} com {bits&255} clubes',[exe,rid],grade+'\n')
        if (conf/'metro-capacidade.json').is_file():
            grades=[l.removeprefix('xline fl26_swiss_brgrid ') for l in linhas
                    if l.startswith('xline fl26_swiss_brgrid 335 ')]
            check({int(g.split()[1])&255 for g in grades}=={20,21,23,24},
                  'Grades de referência da B divergentes, além dos 22 clubes nativos')
            for grade in grades:
                n=int(grade.split()[1])&255
                ensaio(f'Mandos da B Metropolitana com {n} clubes',[exe,335],grade+'\n')
        if (conf/'promocional-argentina.json').is_file():
            for l in linhas:
                if l.startswith(('xline fl26_swiss_brgrid 63000 ','xline fl26_swiss_brgrid 63001 ')):
                    grade=l.removeprefix('xline fl26_swiss_brgrid ')
                    rid,bits,*_=map(int,grade.split())
                    ensaio(f'Mandos do RID {rid} com {bits&255} clubes',[exe,rid],grade+'\n')
    for nome,dados in [('competicoes-por-pais',invent),('testes-integrados',rel)]:
        (conf/(nome+'.json')).write_text(json.dumps(dados,ensure_ascii=False,indent=1)+'\n','utf8')
    return list(rel['conferencias'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('candidata',type=Path)
    p.add_argument('fonte',type=Path)
    args=p.parse_args()
    print(executar(args.candidata.resolve(strict=True),args.fonte.resolve(strict=True)))
