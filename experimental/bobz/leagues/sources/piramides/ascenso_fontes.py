"""Integra a definição do título, da permanência e a Liguilla da Primera B."""
from pathlib import Path
import shutil


def aplicar(fonte):
    fonte = Path(fonte)
    p=fonte/'brasil_regional.h'
    text=p.read_text('utf8')
    def trocar(antes,depois):
        nonlocal text
        if text.count(antes)!=1:
            raise ValueError('Fonte da Liguilla divergente em '+antes[:85])
        text=text.replace(antes,depois)
    a='#include "copa_chile_liga.h"'
    trocar(a,a+'\n#include "ascenso_chile.h"')
    a='!((v[0]==CH_COPA_GRUPO'
    trocar(a,'!((v[0]==CH_B && (v[1]==CH_TITULO || v[1]==CH_PERMANENCIA) && v[3]==BRREG_STATE && v[5]==240 && v[6]==1 && v[7]==1) || (v[0]==CH_COPA_GRUPO')
    a='  if(ch_config(config)){\n    uint32_t best[4];'
    trocar(a,'''  if(ch_ascenso_config(config)){
    if(!ch_ascenso_table(config,year,overall))return 0;
    memcpy(groups[0],overall,16*sizeof *overall);
    return 1;
  }
'''+a)
    a='    if ((fl27_new_cup(config->cup) || config->cup == METRO_REDUCIDO'
    trocar(a,'    if ((ch_ascenso_config(config) || fl27_new_cup(config->cup) || config->cup == METRO_REDUCIDO')
    a=') && reg != brreg_registering && year >= 2026'
    trocar(a,' || reg==CH_TITULO || reg==CH_PERMANENCIA'+a)
    a='      if (r && config->cup == METRO_REDUCIDO && config->league == METRO_LIGA) {'
    trocar(a,'''      if(r && config->cup==CH_LIGUILLA && config->league==CH_B){
        if(!ch_ascenso_bye(overall,year) || !metro_reseed(overall,previous,config->phases[r-1].count))break;
      } else '''+a.lstrip())
    a='static uint16_t brreg_registering;'
    trocar(a,'''__declspec(dllexport) uint32_t fl26_swiss_ch_liguilla_winner(unsigned year)
{
    int played=0;
    if(year<2026 || year>2999 || br_reg_matches(CH_LIGUILLA,year,&played)!=12 || played!=12)return 0;
    for(int i=0;i<brreg_count;i++){
        brreg_t c=brreg[i];
        if(c.league!=CH_B || c.cup!=CH_LIGUILLA || c.nphases!=3 || !brreg_in_year(&c,(int)year))continue;
        c.year=(uint16_t)year;
        uint32_t winner=0;
        for(int r=0;r<3;r++)if(!brreg_results(&c,r,r==2?&winner:NULL,NULL))return 0;
        return winner>>14;
    }
    return 0;
}
'''+a)
    p.write_text(text,'utf8')
    p=fonte/'copa_chile_liga.h'
    text=p.read_text('utf8')
    a='static int ch_field(brreg_t* cfg,int year,int games)'
    trocar(a,'static int ch_set_decision(ch_row*,unsigned,int);\n'+a)
    a='        int pts[2];for(unsigned k=0;k<16;k++){'
    trocar(a,'''        if(!ch_set_decision(second,1362u,year-1) || !brcup_has(current,16,second[0].club))return 0;
        for(unsigned k=0;k<16;k++){''')
    trocar('pts[keep-14]=second[k].pts;seed[keep++]=second[k].club;', 'seed[keep++]=second[k].club;')
    trocar('if(keep!=16 || pts[0]!=second[0].pts || pts[0]==pts[1])','if(keep!=16 || seed[14]!=second[0].club)')
    p.write_text(text,'utf8')
    shutil.copyfile(Path(__file__).with_name('ascenso_chile.h'),fonte/'ascenso_chile.h')
    p=fonte/'brasil_resultados.h'
    text=p.read_text('utf8')
    trocar('if (reg == METRO_REDUCIDO) return brreg_owns_bracket(reg, season);',
           'if (reg == METRO_REDUCIDO || reg==CH_TITULO || reg==CH_PERMANENCIA) return brreg_owns_bracket(reg, season);')
    p.write_text(text,'utf8')
