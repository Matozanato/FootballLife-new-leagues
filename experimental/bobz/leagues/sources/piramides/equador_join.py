"""Compõe o apurador de fim de ano da LigaPro com a DLL de inscrição da Ordem 1."""
from pathlib import Path
import shutil
import subprocess

from pacena import DIR, PROJECT, ZIG, sha

ORIGEM='0b5f0a9c704ccd690e8293add25356da1f2f9950d36c26bd6b3be5b56715b2bb'


def construir(destino,auf_bc=False,auf_dc=False,escolhas=False,futve2=False):
    fonte=destino/'join'
    shutil.copytree(PROJECT/'framework/src/join',fonte)
    cap=DIR.parent/'capacidade'
    shutil.copyfile(cap/'regulamentos.h',fonte/'regulamentos.h')
    subprocess.run(['git','apply','--no-index','--whitespace=error',cap/'bezinha-inscricao.patch'],cwd=fonte,check=True)
    compilar=[ZIG,'cc','-shared','-target','x86_64-windows-gnu','-O2','-s','-o','fl26join.dll','fl26join.c','-lkernel32']
    subprocess.run(compilar,cwd=fonte,check=True)
    dll=fonte/'fl26join.dll'
    if sha(dll.read_bytes())!=ORIGEM:raise ValueError('A compilação de controle do join divergiu da Ordem 1')
    p=fonte/'fl26join.c'
    s=p.read_text('utf8')
    assinatura='/* closed[]: the ids this teardown closes for having no league of the game\'s in their region */'
    trecho='int ra = cal_table(p->up, ta, pa), rb = cal_table(p->low, tb, pb);'
    regras='p->n, cal_eligible, down, up);'
    if any(s.count(x)!=1 for x in (assinatura,trecho,regras)):raise ValueError('Consumidor de inscrição incompatível')
    s=s.replace(assinatura,'''static int calendar_closing_year(int date);
static int ec_filial_eligible(uint32_t handle)
{
    unsigned id=handle>>14;
    return id!=73497 && id!=73499 && cal_eligible(handle);
}
typedef int (*ec_table_fn)(uint16_t,int,uint32_t*,uint8_t*,int);
'''+assinatura)
    s=s.replace(trecho,'''int ra=-1, rb=-1;
    eligible_fn eligible=cal_eligible;
    if (p->up==224 && p->low==341) {
      HMODULE layer=GetModuleHandleA("fl26brasil.dll");
      ec_table_fn final=layer?(ec_table_fn)(void*)GetProcAddress(layer,"fl26_swiss_ec_table"):NULL;
      if(final) {
        int year=calendar_closing_year(game_date())-1;
        ra=final(p->up,year,ta,pa,CAL_MAXCLUBS);
        rb=final(p->low,year,tb,pb,CAL_MAXCLUBS);
        if(rb>0) {
          eligible=ec_filial_eligible;
          unsigned count=0;
          for(int j=0;j<rb && j<6;j++)count+=eligible(tb[j])!=0;
          if(count<p->n)continue;
        }
      }
    }
    if(ra<0)ra=cal_table(p->up,ta,pa);
    if(rb<0)rb=cal_table(p->low,tb,pb);''').replace(regras,'p->n, eligible, down, up);')
    p.write_text(s,'utf8')
    if auf_bc:
        from ligacao_auf import aplicar_join
        aplicar_join(fonte)
    if auf_dc:
        from promocao_d import aplicar_join as acrescer_promocao
        acrescer_promocao(fonte)
    if escolhas:
        from licencas_auf import aplicar_join as licencas
        from escolha import aplicar_join as copa_paulista
        licencas(fonte)
        copa_paulista(fonte)
    if futve2:
        subprocess.run(['git','apply','--no-index','--whitespace=error',DIR.parent/'conmebol/futve2_join.patch'],cwd=fonte,check=True)
    subprocess.run(compilar,cwd=fonte,check=True)
    return {'dll':str(dll),'origem':ORIGEM,'sha256':sha(dll.read_bytes())}
