#define PC_LIGA 56320u
#define PC_CHAVE 57344u

static int pc_config(const brreg_t* config)
{
  return config->league==PC_LIGA && config->cup==PC_CHAVE;
}

static int pc_compara(const br_row_t* a,const br_row_t* b)
{
  if (a->pts!=b->pts) return a->pts-b->pts;
  if (a->gd!=b->gd) return a->gd-b->gd;
  return a->gf-b->gf;
}

static void pc_ordena_grupo(br_row_t* g,unsigned n)
{
  for (unsigned i=1;i<n;i++) for (unsigned j=i;j>0 && pc_compara(&g[j],&g[j-1])>0;j--) {
    br_row_t a=g[j];g[j]=g[j-1];g[j-1]=a;
  }
}

static unsigned pc_pos(const br_row_t g[BRREG_GROUPS][BRREG_GROUP_SIZE],uint32_t clube,unsigned* zona)
{
  for (unsigned z=0;z<2;z++) for (unsigned p=0;p<14;p++)
    if (same_club(g[z][p].club,clube)) {*zona=z;return p;}
  return 14;
}

static int pc_melhor(const br_row_t g[BRREG_GROUPS][BRREG_GROUP_SIZE],uint32_t alto,uint32_t a,uint32_t b)
{
  if (alto && (same_club(a,alto) || same_club(b,alto))) return same_club(a,alto)?1:-1;
  unsigned za=0,zb=0,pa=pc_pos(g,a,&za),pb=pc_pos(g,b,&zb);
  if (pa>=14 || pb>=14) return 0;
  if (pa!=pb) return (int)pb-(int)pa;
  return pc_compara(&g[za][pa],&g[zb][pb]);
}

static int pc_mando(const br_row_t g[BRREG_GROUPS][BRREG_GROUP_SIZE],uint32_t melhor,
                    uint32_t a,uint32_t b,uint32_t* out)
{
  int cmp=pc_melhor(g,melhor,a,b);
  if (!cmp) return 0;
  out[0]=cmp>0?b:a;
  out[1]=cmp>0?a:b;
  return 1;
}

static int pc_series(const brreg_t* config,unsigned fase,
                     const br_row_t g[BRREG_GROUPS][BRREG_GROUP_SIZE],
                     const uint32_t* previous,uint32_t* jogos)
{
  if (!fase) {
    for (unsigned z=0;z<2;z++) for (unsigned i=0;i<=7;i++)
      if (g[z][i].played!=32 || (i<7 && !pc_compara(&g[z][i],&g[z][i+1]))) return 0;
    unsigned n=0;
    for (unsigned p=1;p<=3;p++) for (unsigned z=0;z<2;z++) {
      jogos[n++]=g[1-z][7-p].club;
      jogos[n++]=g[z][p].club;
    }
    return pc_mando(g,0,g[0][0].club,g[1][0].club,jogos+12);
  }
  if (fase==1) {
    for (unsigned i=0;i<3;i++)
      if (!pc_mando(g,0,previous[i],previous[5-i],jogos+2*i)) return 0;
    return 1;
  }
  uint32_t perdedores[7];
  if (!brreg_results(config,0,NULL,perdedores)) return 0;
  uint32_t vice=perdedores[6];
  if (fase==2) {
    uint32_t fila[3]={previous[0],previous[1],previous[2]};
    for (unsigned i=1;i<3;i++) for (unsigned j=i;j>0;j--) {
      int cmp=pc_melhor(g,0,fila[j],fila[j-1]);
      if (!cmp) return 0;
      if (cmp<0) break;
      uint32_t t=fila[j];fila[j]=fila[j-1];fila[j-1]=t;
    }
    jogos[0]=fila[2];jogos[1]=vice;jogos[2]=fila[1];jogos[3]=fila[0];
    return 1;
  }
  return pc_mando(g,vice,previous[0],previous[1],jogos);
}

__declspec(dllexport) int fl26_swiss_pc_promovidos(int year,uint32_t* ids,int cap)
{
  if (!ids || cap<2) return 0;
  for (int i=0;i<brreg_count;i++) {
    const brreg_t* c=brreg+i;
    if (!pc_config(c) || !brreg_in_year(c,year)) continue;
    brreg_t edicao=*c;
    edicao.year=(uint16_t)year;
    uint32_t w[7],reduzido;
    if (!brreg_results(&edicao,0,w,NULL) || !brreg_results(&edicao,3,&reduzido,NULL) ||
        same_club(w[6],reduzido)) return 0;
    ids[0]=w[6]>>14;
    ids[1]=reduzido>>14;
    return 2;
  }
  return 0;
}

__declspec(dllexport) int fl26_swiss_pb_descensos(int year,uint32_t* ids,int cap)
{
  if (!ids || cap<2 || year<2026) return 0;
  unsigned char* rec=get_rec(METRO_LIGA);
  uint32_t count=0;
  const unsigned char* matches=br_matches(&count);
  br_row_t tabela[METRO_CLUBES];
  if (!rec || rec_count(rec)!=METRO_CLUBES || !metro_order(matches,count,year,rec_clubs(rec),tabela)) return 0;
  if (tabela[METRO_CLUBES-3].pts==tabela[METRO_CLUBES-2].pts) return 0;
  ids[0]=tabela[METRO_CLUBES-2].club>>14;
  ids[1]=tabela[METRO_CLUBES-1].club>>14;
  return 2;
}
