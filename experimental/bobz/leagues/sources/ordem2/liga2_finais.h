#define PE2_LIGA 344u
#define PE2_CHAVE 6488u
static const uint16_t pe2_fases[]={1368,2392,3416,4440,5464};

static int pe2_pool(uint16_t reg)
{
  for (unsigned i=0;i<5;i++) if (pe2_fases[i]==reg) return i+1;
  return 0;
}

static int pe2_ordem(br_row_t* r,int n,const uint16_t* regs,int nr,int ano)
{
  pc_ordena_grupo(r,n);
  for (int i=0;i<n;) {
    int j=i+1;
    while (j<n && !pc_compara(r+i,r+j)) j++;
    if (j>i+1) {
      br_row_t direto[BRREG_GROUP_SIZE]={0};
      for (int k=0;k<j-i;k++) direto[k]=(br_row_t){.club=r[i+k].club,.pos=k};
      uint32_t cap=0;
      const unsigned char* mt=br_matches(&cap);
      for (uint32_t m=0;mt && m<cap;m++) {
        const unsigned char* jogo=mt+(size_t)m*MATCH_STRIDE;
        if (*(const uint16_t*)jogo==UINT16_MAX || !(jogo[7]&0x40) || *(const uint16_t*)(jogo+8)!=ano) continue;
        uint16_t reg=*(const uint16_t*)(jogo+4);
        int valido=0;
        for (int k=0;k<nr;k++) valido|=reg==regs[k];
        if (!valido) continue;
        int a=-1,b=-1;
        for (int k=0;k<j-i;k++) {
          if (same_club(direto[k].club,*(const uint32_t*)(jogo+0x14))) a=k;
          if (same_club(direto[k].club,*(const uint32_t*)(jogo+0x18))) b=k;
        }
        if (a<0 || b<0) continue;
        int x=jogo[0x1c], y=jogo[0x1f];
        direto[a].pts+=x>y?3:x==y;
        direto[b].pts+=y>x?3:y==x;
        direto[a].gd+=x-y;direto[b].gd+=y-x;
        direto[a].gf+=x;direto[b].gf+=y;
      }
      pc_ordena_grupo(direto,j-i);
      /* shortcut: a igualdade após o confronto direto aguarda fair play ou sorteio. */
      for (int k=1;k<j-i;k++) if (!pc_compara(direto+k-1,direto+k)) return 0;
      br_row_t bloco[BRREG_GROUP_SIZE];
      for (int k=0;k<j-i;k++) bloco[k]=r[i+direto[k].pos];
      memcpy(r+i,bloco,(j-i)*sizeof(*r));
    }
    i=j;
  }
  return 1;
}

static int pe2_extra(const br_row_t regionais[BRREG_GROUPS][BRREG_GROUP_SIZE],uint32_t clube)
{
  for (unsigned g=0;g<2;g++) {
    if (same_club(clube,regionais[g][0].club)) return 2;
    if (same_club(clube,regionais[g][1].club)) {
      int ordem=pc_compara(&regionais[g][1],&regionais[1-g][1]);
      return ordem ? (ordem>0?2:1) : -99;
    }
    if (same_club(clube,regionais[g][2].club)) return 1;
    if (same_club(clube,regionais[g][8].club)) return -1;
  }
  return 0;
}

static int pe2_le_pool(uint16_t reg,int ano,const br_row_t regionais[BRREG_GROUPS][BRREG_GROUP_SIZE],br_row_t* tabela,int n)
{
  unsigned char* rec=get_rec(reg);
  int played=0;
  if (!rec || rec_count(rec)!=n || br_reg_matches(reg,ano,&played)!=n*(n-1) || played!=n*(n-1)) return 0;
  for (int k=0;k<n;k++) tabela[k]=(br_row_t){.club=rec_clubs(rec)[k],.pos=k};
  br_count(tabela,n,&reg,1,ano,0,NULL,0,1);
  for (int k=0;k<n;k++) {
    int bonus=pe2_extra(regionais,tabela[k].club);
    if (tabela[k].played!=2*(n-1) || bonus==-99) return 0;
    tabela[k].pts+=bonus;
  }
  return pe2_ordem(tabela,n,&reg,1,ano);
}

static int pe2_semi(int ano,const br_row_t regionais[BRREG_GROUPS][BRREG_GROUP_SIZE],br_row_t* fila)
{
  br_row_t vices[3];
  for (int i=0;i<3;i++) {
    br_row_t pool[4];
    if (!pe2_le_pool(pe2_fases[i],ano,regionais,pool,4)) return 0;
    fila[i]=(br_row_t){.club=pool[0].club};
    vices[i]=pool[1];
  }
  pc_ordena_grupo(vices,3);
  if (!pc_compara(vices,vices+1)) return 0; /* art. 14.3 depende de fair play */
  fila[3]=(br_row_t){.club=vices[0].club};
  const uint16_t regs[]={PE2_LIGA,1368,2392,3416};
  br_count(fila,4,regs,4,ano,0,NULL,0,1);
  for (int i=0;i<4;i++) if (fila[i].played!=22) return 0;
  return pe2_ordem(fila,4,regs,4,ano);
}

static int pe2_chaves(const brreg_t* c,int etapa,const br_row_t g[BRREG_GROUPS][BRREG_GROUP_SIZE],
                      const uint32_t* w,const uint32_t* l,uint32_t* jogos)
{
  if (etapa==2) {
    jogos[0]=l[0];jogos[1]=w[1];
    return 1;
  }
  br_row_t fila[4];
  if (!pe2_semi(c->year,g,fila)) return 0;
  if (!etapa) {
    jogos[0]=fila[3].club;jogos[1]=fila[0].club;
    jogos[2]=fila[2].club;jogos[3]=fila[1].club;
    return 1;
  }
  jogos[1]=jogos[3]=0;
  for (int i=0;i<4;i++) {
    uint32_t t=fila[i].club;
    for (int k=0;k<2;k++) {
      const uint32_t* times=k?l:w;
      if (!jogos[2*k+1] && (same_club(times[0],t) || same_club(times[1],t))) {
        jogos[2*k+1]=t;
        jogos[2*k]=same_club(times[0],t)?times[1]:times[0];
        break;
      }
    }
    if (jogos[1] && jogos[3]) return 1;
  }
  return 0;
}

__declspec(dllexport) int fl26_swiss_pe2_fechamento(int ano,uint32_t* ids,int cap)
{
  if (!ids || cap<4) return 0;
  for (int i=0;i<brreg_count;i++) {
    brreg_t c=brreg[i];
    if (c.cup!=PE2_CHAVE || !brreg_in_year(&c,ano)) continue;
    c.year=(uint16_t)ano;
    uint32_t final[2],vice;
    br_row_t grupos[BRREG_GROUPS][BRREG_GROUP_SIZE], acumulada[BRREG_GROUP_SIZE], queda[2][3];
    if (!brreg_results(&c,1,final,NULL) || !brreg_results(&c,2,&vice,NULL) ||
        brreg_tables(&c,ano,grupos,acumulada)!=18 ||
        !pe2_le_pool(pe2_fases[3],ano,grupos,queda[0],3) ||
        !pe2_le_pool(pe2_fases[4],ano,grupos,queda[1],3)) return 0;
    unsigned char* elite=get_rec(226);
    if (!elite || rec_count(elite)!=18) return 0;
    int huancayo=0;
    for (int t=0;t<18;t++) huancayo|=(rec_clubs(elite)[t]>>14)==73550;
    uint32_t sobe[2]={final[0]>>14,vice>>14};
    if (huancayo && (sobe[0]==78702 || sobe[1]==78702)) {
      const uint16_t regs[]={PE2_LIGA,1368,2392,3416,4440,5464};
      br_count(acumulada,18,regs,6,ano,0,NULL,0,1);
      if (!pe2_ordem(acumulada,18,regs,6,ano)) return 0;
      uint32_t terceiro=acumulada[2].club>>14;
      if (terceiro==78702 || terceiro==sobe[0] || terceiro==sobe[1]) return 0;
      sobe[sobe[1]==78702]=terceiro;
    }
    ids[0]=sobe[0];ids[1]=sobe[1];
    ids[2]=queda[0][2].club>>14;ids[3]=queda[1][2].club>>14;
    return 4;
  }
  return 0;
}

__declspec(dllexport) int fl26_swiss_pe1_descensos(int ano,uint32_t* ids,int cap)
{
  if (!ids || cap<2) return 0;
  const uint16_t reg=226;
  unsigned char* elite=get_rec(reg);
  int played=0;
  if (!elite || rec_count(elite)!=18 || br_reg_matches(reg,ano,&played)!=306 || played!=306) return 0;
  br_row_t tabela[18];
  for (unsigned i=0;i<18;i++) tabela[i]=(br_row_t){.club=rec_clubs(elite)[i],.pos=(int)i};
  br_count(tabela,18,&reg,1,ano,0,NULL,0,1);
  for (unsigned i=0;i<18;i++) if (tabela[i].played!=34) return 0;
  if (!pe2_ordem(tabela,18,&reg,1,ano)) return 0;
  ids[0]=tabela[16].club>>14;ids[1]=tabela[17].club>>14;
  return 2;
}
