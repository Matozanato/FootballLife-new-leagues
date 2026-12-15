#define AUF_CAMPOS_VARIAVEIS 1
static int auf_dc_config(brreg_t* cfg)
{
  unsigned char* rec=get_rec(cfg->league);
  if(!rec)return 0;
  unsigned clubs=rec_count(rec);
  if(cfg->league==5120 && clubs==12) {
    cfg->ngroups=1;cfg->games=66;
    static const uint32_t g0[]={141128,140920,140415,140029,140015,140863,140133,141031,140946,141087,140580,140350};
    cfg->group_sizes[0]=12;memcpy(cfg->ids[0],g0,sizeof g0);
    return 1;
  }
  if(cfg->league==17408 && clubs==28) {
    cfg->ngroups=3;cfg->games=117;
    static const uint32_t g0[]={141334,140591,140201,140979,140560,141319,140877,140084,140628};
    cfg->group_sizes[0]=9;memcpy(cfg->ids[0],g0,sizeof g0);
    static const uint32_t g1[]={140958,140096,140712,141287,141373,141132,140997,140502,140358,140478};
    cfg->group_sizes[1]=10;memcpy(cfg->ids[1],g1,sizeof g1);
    static const uint32_t g2[]={140418,140601,141215,140304,140376,140969,140272,141239,140985};
    cfg->group_sizes[2]=9;memcpy(cfg->ids[2],g2,sizeof g2);
    return 1;
  }
  if(cfg->league==5120 && clubs==11) {
    cfg->ngroups=1;cfg->games=55;
    static const uint32_t g0[]={141128,140920,140415,140029,140015,140863,140133,141031,140946,141087,140580};
    cfg->group_sizes[0]=11;memcpy(cfg->ids[0],g0,sizeof g0);
    return 1;
  }
  if(cfg->league==17408 && clubs==29) {
    cfg->ngroups=3;cfg->games=126;
    static const uint32_t g0[]={141334,140591,140201,140979,140560,141319,140877,140084,140628,262142};
    cfg->group_sizes[0]=10;memcpy(cfg->ids[0],g0,sizeof g0);
    static const uint32_t g1[]={140958,140096,140712,141287,141373,141132,140997,140502,140358,140478};
    cfg->group_sizes[1]=10;memcpy(cfg->ids[1],g1,sizeof g1);
    static const uint32_t g2[]={140418,140601,141215,140304,140376,140969,140272,141239,140985};
    cfg->group_sizes[2]=9;memcpy(cfg->ids[2],g2,sizeof g2);
    return 1;
  }
  if(cfg->league==5120 && clubs==10) {
    cfg->ngroups=1;cfg->games=45;
    static const uint32_t g0[]={141128,140920,140415,140029,140015,140863,140133,141031,140946,141087};
    cfg->group_sizes[0]=10;memcpy(cfg->ids[0],g0,sizeof g0);
    return 1;
  }
  if(cfg->league==17408 && clubs==30) {
    cfg->ngroups=3;cfg->games=135;
    static const uint32_t g0[]={141334,140591,140201,140979,140560,141319,140877,140084,140628,262142};
    cfg->group_sizes[0]=10;memcpy(cfg->ids[0],g0,sizeof g0);
    static const uint32_t g1[]={140958,140096,140712,141287,141373,141132,140997,140502,140358,140478};
    cfg->group_sizes[1]=10;memcpy(cfg->ids[1],g1,sizeof g1);
    static const uint32_t g2[]={140418,140601,141215,140304,140376,140969,140272,141239,140985,262141};
    cfg->group_sizes[2]=10;memcpy(cfg->ids[2],g2,sizeof g2);
    return 1;
  }
  if(cfg->league==5120 && clubs==9) {
    cfg->ngroups=1;cfg->games=36;
    static const uint32_t g0[]={141128,140920,140415,140029,140015,140863,140133,141031,140946};
    cfg->group_sizes[0]=9;memcpy(cfg->ids[0],g0,sizeof g0);
    return 1;
  }
  if(cfg->league==17408 && clubs==31) {
    cfg->ngroups=3;cfg->games=145;
    static const uint32_t g0[]={141334,140591,140201,140979,140560,141319,140877,140084,140628,262142,262140};
    cfg->group_sizes[0]=11;memcpy(cfg->ids[0],g0,sizeof g0);
    static const uint32_t g1[]={140958,140096,140712,141287,141373,141132,140997,140502,140358,140478};
    cfg->group_sizes[1]=10;memcpy(cfg->ids[1],g1,sizeof g1);
    static const uint32_t g2[]={140418,140601,141215,140304,140376,140969,140272,141239,140985,262141};
    cfg->group_sizes[2]=10;memcpy(cfg->ids[2],g2,sizeof g2);
    return 1;
  }
  if(cfg->league==5120 && clubs==8) {
    cfg->ngroups=1;cfg->games=28;
    static const uint32_t g0[]={141128,140920,140415,140029,140015,140863,140133,141031};
    cfg->group_sizes[0]=8;memcpy(cfg->ids[0],g0,sizeof g0);
    return 1;
  }
  if(cfg->league==17408 && clubs==32) {
    cfg->ngroups=3;cfg->games=155;
    static const uint32_t g0[]={141334,140591,140201,140979,140560,141319,140877,140084,140628,262142,262140};
    cfg->group_sizes[0]=11;memcpy(cfg->ids[0],g0,sizeof g0);
    static const uint32_t g1[]={140958,140096,140712,141287,141373,141132,140997,140502,140358,140478,262139};
    cfg->group_sizes[1]=11;memcpy(cfg->ids[1],g1,sizeof g1);
    static const uint32_t g2[]={140418,140601,141215,140304,140376,140969,140272,141239,140985,262141};
    cfg->group_sizes[2]=10;memcpy(cfg->ids[2],g2,sizeof g2);
    return 1;
  }
  return 0;
}
