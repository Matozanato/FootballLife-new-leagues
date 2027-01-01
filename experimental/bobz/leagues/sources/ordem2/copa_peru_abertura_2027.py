"""Projeta as etapas configuradas da Copa Perú para a abertura de 2027."""
import shutil
import subprocess

from abertura import check
from caliente_integrar import DIR, ZIG
from selecoes_regionais_integrar import trocar


FPF_2026='https://fpf.org.pe/wp-content/uploads/2026/06/REGLAMENTO-COPA-PERU-2026.pdf'


def receita(raw):
    linhas=raw.decode('utf8').splitlines()
    separador='\r\n' if b'\r\n' in raw else '\n'
    prefixo='xline fl26_swiss_peru_etapa '
    rotas=[l.split()[2:] for l in linhas if l.startswith(prefixo+'2026 ')]
    origens={int(v[3]) for v in rotas}
    check(len(origens)==len(rotas)>=43 and not any(l.startswith(prefixo+'2027 ') for l in linhas),
          'Selecione a receita peruana completa da edição de referência')
    regulamentos=set(origens)
    sequencias=[]
    for l in linhas:
        if l.startswith('xline fl26_swiss_peru_grupos 2026 '):
            v=l.split()[2:]
            regulamentos.update(map(int,v[1:3]))
            sequencias.append('xline fl26_swiss_peru_grupos 2027 '+' '.join(v[1:]))
    if 63080 in regulamentos: regulamentos.update((63078,63079))
    blocos=[]
    regras=[]
    for l in linhas:
        if l.startswith('fieldblock '):
            _,c,y,r,*pos=l.split()
            if y=='2026' and int(r) in regulamentos:
                blocos.append(' '.join(('fieldblock',c,'2027',r,*pos)))
        elif l.startswith('xline fl26_swiss_brregional '):
            a,b,r,k,y,*dados=l.split()
            if y=='2026' and int(r) in regulamentos:
                regras.append(' '.join((a,b,r,k,'2027',*dados)))
    check(len(blocos)>=42 and len(regras)>=30 and len(sequencias)==4,
          'Campos ou fases peruanas ausentes na receita')
    deslocadas=[prefixo+'2027 '+' '.join(v[1:]) for v in rotas]
    linhas.extend((*blocos,*regras,*sequencias,*deslocadas))
    rel={'edicao':2027,'regulamento_usado':2026,'fonte':FPF_2026,'rotas':len(rotas),
         'blocos':len(blocos),'regras_nativas':len(regras),'passagens_de_grupos':len(sequencias),
         'participantes_e_datas':'Os campos de 2026 registram a abertura projetada. Cada vaga alimentada '
         'pelos resultados muda com a carreira. Mandos e dias-base repetem as janelas da referência.',
         'atos':'As decisões disciplinares de 2026 servem ao replay. Os três acessos de Huánuco à departamental '
         'refletem o ato de 2026 e são uma referência até a definição das vagas de 2027.'}
    return (separador.join(linhas)+separador).encode(),rel


def compor(origem_swiss,swiss,origem_join,join):
    for antes,depois in ((origem_swiss,swiss),(origem_join,join)):
        shutil.copytree(antes,depois,ignore=shutil.ignore_patterns('*.dll','*.lib','*.o','*.exe','*.pdb'))
    for nome in ('copa_peru_arequipa_runtime.h','copa_peru_tacna_runtime.h'):
        shutil.copy2(DIR/nome,swiss/nome)
    pontos=(
        (swiss/'brasil_regional.h','#define BRREG_MAX 144','#define BRREG_MAX 192'),
        (swiss/'brasil_regional.h','config->year==2026 && stage->second','(config->year==2026 || config->year==2027) && stage->second'),
        (swiss/'copa_peru_lambayeque_motor.h','if (!volta || ano!=2026 || *(const uint16_t*)(volta+8)!=ano)',
         'if (!volta || *(const uint16_t*)(volta+8)!=ano || (ano!=2026 && !pe_local_regulamento(ano,PE_LAMB_LIGA)))'),
        (swiss/'copa_peru_lambayeque_motor.h','if (!m || *(const uint16_t*)(m+8)!=2026)',
         'if (!m || !pe_areq_rid(PE_AREQ_HEX,*(const uint16_t*)(m+8)))'),
        (join/'campos_seriados.h','FIELD_BLOCKS_MAX=128','FIELD_BLOCKS_MAX=192'),
    )
    for p,a,b in pontos:
        p.write_text(trocar(p.read_text('utf8'),a,b),'utf8')
    for dir_,c,dll in ((swiss,'fl26swiss.c','fl26brasil.dll'),(join,'fl26join.c','fl26join.dll')):
        subprocess.run([ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o',dll,c,'-lkernel32'],
                       cwd=dir_,check=True)
