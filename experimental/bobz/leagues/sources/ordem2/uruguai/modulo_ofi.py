"""Compõe a OFI no módulo Brasil, usando a apuração e as datas do Mod Studio."""
from pathlib import Path
import shutil

DIR=Path(__file__).resolve().parent


def aplicar_fontes(fonte):
    p=fonte/'brasil_regional.h'
    s=p.read_text('utf8')
    def trocar(a,b):
        nonlocal s
        if s.count(a)!=1:raise ValueError('Ponto de composição OFI divergente: '+a[:100])
        s=s.replace(a,b)
    trocar('#define BRREG_GROUPS 4','#define BRREG_GROUPS 8')
    trocar('!v[6] || v[6] > BRREG_GROUPS',"""!v[6] || (v[6]>4 && !(v[0]==50176 && v[1]==51200 && v[3]==BRREG_STATE &&
                                v[5]==96 && v[6]==8 && v[7]==4)) || v[6] > BRREG_GROUPS""")
    trocar('config.group_sizes[g] = (uint8_t)v[p++];','config.group_sizes[g] = (uint8_t)v[p++];\n    if(config.league==50176 && config.group_sizes[g]!=4)return 0;')
    trocar('else if (config->league==AUF_C_INICIAL || config->league==AUF_C_FINAL) auf_c_sort(groups',
           'else if (config->league==50176 || config->league==AUF_C_INICIAL || config->league==AUF_C_FINAL) auf_c_sort(groups')
    trocar('static int br_mg_rank(', '#include "ofi_a.h"\n\nstatic int br_mg_rank(')
    trocar('if (mineiro || br_carioca(config)) br_state_trophies(config,day,!mineiro);',
           'if(config->league==OFI_A)ofi_permanencia(config,day);\n    if (mineiro || br_carioca(config)) br_state_trophies(config,day,!mineiro);')
    trocar('if(r && config->cup==CH_LIGUILLA && config->league==CH_B){',
           'if(r==1 && config->league==OFI_A) {\n        if(!ofi_ordenar_chave(previous,8,config,brreg_phase_kind(config,0)))break;\n      } else if(r && config->cup==CH_LIGUILLA && config->league==CH_B){')
    p.write_text(s,'utf8')
    shutil.copyfile(DIR/'ofi_a.h',fonte/'ofi_a.h')
