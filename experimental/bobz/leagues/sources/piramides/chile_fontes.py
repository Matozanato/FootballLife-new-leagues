"""Abre o campo da Copa de la Liga a partir da elite e apura as semifinais da ANFP."""
from pathlib import Path
import shutil


def aplicar(fonte):
    p=fonte/'brasil_regional.h'
    t=p.read_text('utf8')
    def trocar(antes,depois):
        nonlocal t
        if t.count(antes)!=1:raise ValueError('Fonte da Copa de la Liga incompatível: '+antes[:90])
        t=t.replace(antes,depois)
    ch='#include "copa_venezuela.h"'
    trocar(ch,ch+'\n#include "copa_chile_liga.h"\nstatic int ch_registering,ch_year,ch_day=-1,ch_timeline;')
    a='  if (reg == VEN_GROUP) {'
    trocar(a,'''  if (reg==CH_COPA_GRUPO) {
    for(int i=0;i<brreg_count;i++)if(ch_config(brreg+i))return !ch_registering && !br_reg_matches(reg,orc_cal_year(),NULL);
    return 0;
  }
'''+a)
    a='  if (ven_config(cfg)) return ven_field(cfg,year,games);'
    trocar(a,'  if (ch_config(cfg)) return ch_field(cfg,year,games);\n'+a)
    a='!(ven || metro ||'
    trocar(a,'!((v[0]==CH_COPA_GRUPO && v[1]==CH_COPA_FINAL && v[3]==1 && v[5]==48 && v[6]==4 && v[7]==2) || ven || metro ||')
    a='  if (ven_config(config)) return ven_seeds(config,year,groups[0]);'
    trocar(a,'''  if(ch_config(config)){
    uint32_t best[4];if(!ch_semis(config,year,best))return 0;
    for(unsigned i=0;i<4;i++)groups[0][i]=(br_row_t){.club=best[i]};
    return 1;
  }
'''+a)
    a='  if (reg==VEN_GROUP) for'
    trocar(a,'  if(reg==CH_COPA_GRUPO)for(int i=0;i<brreg_count;i++)if(ch_config(brreg+i))return CH_COPA_FINAL;\n'+a)
    a='    if (ven_config(config)) {\n      if (games) {'
    trocar(a,'''    if(ch_config(config)){
      if(games){ch_day=-1;if(games!=config->games || played!=games)continue;}
      else {
        if(day>config->first)continue;
        if(year!=ch_year || day!=ch_day || g_timeline!=ch_timeline)config->opening=0;
      }
    }
'''+a)
    a='      config->opening = 1;\n      if (ven_config(config)) {'
    trocar(a,'      config->opening = 1;\n      if(ch_config(config)){ch_registering=1;ch_year=year;ch_day=day;ch_timeline=g_timeline;}\n      if (ven_config(config)) {')
    a='      if (ven_config(config)) ven_registering=0;'
    trocar(a,'      if(ch_config(config))ch_registering=0;\n'+a)
    p.write_text(t,'utf8')
    shutil.copyfile(Path(__file__).with_name('copa_chile_liga.h'),fonte/'copa_chile_liga.h')
