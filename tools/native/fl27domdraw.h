static struct {
  int reg, n, page, pages, render, tree;
  uint32_t user, clubs[128];
  unsigned char records[128][0x690];
  char title[8][16];
} domestic;

static int domestic_reg(int cid)
{
  return cid==4074?272:cid==24?31:cid==123?126:cid==1967?539:0;
}

/* A cup named in fl27tree.txt draws its bracket as a tree (fl27tree.bin), and fl26swiss then keeps
   the winners in bracket order instead of drawing each round again. */
static int tree_cup(int reg)
{
  if (reg!=272 && reg!=31) return 0;
  char path[MAX_PATH+32],line[64];
  snprintf(path,sizeof path,"%sfl27tree.txt",g_dir);
  FILE* f=fopen(path,"rb");
  if (!f) return 0;
  int found=0;
  unsigned r;
  while (!found && fgets(line,sizeof line,f)) found=sscanf(line,"%u",&r)==1 && (int)r==reg;
  fclose(f);
  return found;
}

__declspec(dllexport) int fl26_cupmode_tree(int reg) { return tree_cup(reg); }

/* 92 clubs: 28 preliminary ties, four a page, then the tree of 64 */
static int tree_previa(int n) { return n==92 ? 7 : 0; }

static int tree_pages(int n)
{
  int pages=tree_previa(n);
  for (int m=n==92?64:n; m>1; m/=8) pages+=(m+7)/8;
  return pages;
}

static void domestic_mix(uint32_t* clubs,int n,uint32_t* seed)
{
  while (n>1) {
    *seed=*seed*1664525u+1013904223u;
    unsigned i=(unsigned)(((uint64_t)*seed*n)>>32);
    uint32_t tmp=clubs[--n]; clubs[n]=clubs[i]; clubs[i]=tmp;
  }
}

static int domestic_plan(int reg,uint32_t user)
{
  int n=reg==31?128:reg==272?92:co_count(reg);
  if (reg==272 && tree_cup(reg) && big_of(reg) && big_of(reg)->capacity==64) n=64;
  if (!reg || !n || !(user>>14) || (user>>14)==0x3ffff) return 0;
  if (domestic.reg==reg && domestic.user==user && domestic.n==n && domestic.tree==tree_cup(reg)) return 1;
  memset(&domestic,0,sizeof domestic);
  uint32_t* field=domestic.clubs;
  uint32_t seed=GetTickCount()^user;
  if (reg==272 || reg==31) {
    big_t* b=big_of(reg);
    uint16_t leagues[128];
    if (!b || !kcup_takes(reg) || (b->capacity && b->capacity!=n) ||
        big_list(field,leagues,n,b,NULL,0,0xffffffffu,user)!=n) return 0;
    domestic_mix(field,n,&seed);
    int at=club_at(field,n,user);
    if (at<0) return 0;
    if (reg==272 && at>=56) {
      uint32_t temp=field[55]; field[55]=field[at]; field[at]=temp;
    }
    domestic.pages=(n+31)/32;
    domestic.page=club_at(field,n,user)/32;
    domestic.tree=tree_cup(reg);
    if (domestic.tree) {
      int at_user=club_at(field,n,user);
      domestic.pages=tree_pages(n);
      domestic.page=n!=92 ? at_user/8 : at_user<56 ? at_user/8 : tree_previa(n)+(28+at_user-56)/8;
    }
  } else {
    int i=0;
    while (i<g_ncups && g_cups[i].master!=reg) i++;
    if (i==g_ncups || g_nnat[i]!=n) return 0;
    uint32_t pool[36];
    memcpy(pool,g_nat[i],n*sizeof *pool);
    if (club_at(pool,n,user)<0) pool[0]=user;
    for (int pot=0;pot<5;pot++) {
      int offset=reg==539?0:pot<3?8:16;
      domestic_mix(pool+offset+4*pot,4,&seed);
      for (int group=0;group<4;group++) field[5*group+pot]=pool[offset+4*pot+group];
    }
    if (reg==126) for (int j=0;j<8;j++) {
      field[20+2*j]=pool[27-j];
      field[21+2*j]=pool[j];
    }
    domestic.pages=reg==126?3:2;
    int spot=club_at(field,n,user);
    domestic.page=reg==126 && spot>=20 ? 2 : spot/10;
  }
  for (int i=0;i<n;i++) {
    if (!(field[i]>>14) || club_at(field,i,field[i])>=0) return 0;
    field[i]=(field[i]&0xffffc000u)|i;
    unsigned char* r=domestic.records[i];
    *(uint32_t*)r=field[i];
    r[0x41d]=(user>>14)==(field[i]>>14)?0:0xff;
    snprintf((char*)r+4,72,"Club %u",field[i]>>14);
  }
  char path[MAX_PATH+32],line[256];
  snprintf(path,sizeof path,"%sfl27drawteams.txt",g_dir);
  FILE* f=fopen(path,"rb");
  if (f) {
    while (fgets(line,sizeof line,f)) {
      unsigned id;
      int used=0;
      if (sscanf(line,"%u %n",&id,&used)!=1 || !used || id>=0x3ffff) continue;
      int i=club_at(field,n,id<<14);
      if (i<0) continue;
      line[strcspn(line,"\r\n")]=0;
      snprintf((char*)domestic.records[i]+4,72,"%.71s",line+used);
    }
    fclose(f);
  }
  domestic.n=n;
  domestic.user=user;
  domestic.reg=reg;
  logf_("draw plan: reg %d clubs=%d pages=%d user=%u",reg,n,domestic.pages,user>>14);
  return 1;
}

__declspec(dllexport) int fl26_cupmode_draw_order(int reg,uint32_t* clubs,int n)
{
  if (!clubs || !reg || reg!=domestic.reg || n!=domestic.n || n<1 || n>128) return 0;
  uint32_t sorted[128];
  for (int j=0;j<n;j++) {
    int k=club_at(clubs,n,domestic.clubs[j]);
    if (k<0) return 0;
    sorted[j]=clubs[k];
  }
  memcpy(clubs,sorted,n*sizeof *clubs);
  logf_("draw plan: reg %d matched %d season handles",reg,n);
  return 1;
}
