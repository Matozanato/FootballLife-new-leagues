/* One page of a big cup's bracket: up to four ties, then two, then one and the winner's box. */
static unsigned char tree_records[16][0x690];
static int tree_used;

static unsigned char* tree_record(uint32_t handle)
{
  unsigned k=handle&0x3fff;
  if ((handle>>14)<0x3fe0 || (handle>>14)>0x3fef || (int)k>=tree_used) return NULL;
  return *(uint32_t*)tree_records[k]==handle ? tree_records[k] : NULL;
}

static uint32_t tree_later(const char* what, int number)
{
  int k=tree_used++;
  uint32_t handle=((0x3fe0u+k)<<14)|k;
  memset(tree_records[k],0,0x690);
  *(uint32_t*)tree_records[k]=handle;
  tree_records[k][0x41d]=0xff;
  if (number) snprintf((char*)tree_records[k]+4,72,"%s %d",what,number);
  else snprintf((char*)tree_records[k]+4,72,"%s",what);
  return handle;
}

static const char* tree_round(int clubs)
{
  return clubs==256?"1/128":clubs==128?"1/64":clubs==64?"1/32":clubs==32?"1/16":clubs==16?"Octavos":
         clubs==8?"Cuartos":clubs==4?"Semifinal":"Final";
}

static int tree_preview(unsigned char* screen)
{
  static uint32_t rows[8][2];
  int count[8]={0};
  int n=domestic.n, previa=tree_previa(n), page=domestic.page;
  tree_used=0;
  memset(domestic.title,0,sizeof domestic.title);
  if (page<previa) {
    for (int k=0;k<4;k++) {
      int tie=page*4+k;
      rows[k][0]=domestic.clubs[2*tie];
      rows[k][1]=domestic.clubs[2*tie+1];
      count[k]=2;
      snprintf(domestic.title[k],16,"Previa %d",tie+1);
    }
  } else {
    int p=page-previa, m=n==92?64:n, level=0;
    while (p>=(m+7)/8) { p-=(m+7)/8; m/=8; level++; }
    int start=p*8, size=m-start<8?m-start:8;
    int first=size==8?0:size==4?4:6;   /* a short last page starts further right */
    int columns=size==8?3:size==4?2:1;
    uint32_t leaves[8];
    for (int i=0;i<size;i++) {
      int at=start+i;
      if (level) leaves[i]=tree_later("Ganador B",at+1);
      else if (n!=92) leaves[i]=domestic.clubs[at];
      else leaves[i]=at<28 ? tree_later("Ganador P",at+1) : domestic.clubs[56+at-28];
    }
    int box=first, ties=size/2, clubs=(n==92?64:n)>>(3*level);
    for (int column=0;column<columns;column++, ties/=2, clubs/=2)
      for (int t=0;t<ties;t++, box++) {
        for (int j=0;j<2;j++) rows[box][j]=column ? tree_later("Ganador",0) : leaves[2*t+j];
        count[box]=2;
        snprintf(domestic.title[box],16,"%s",tree_round(clubs));
      }
    rows[7][0]=tree_later("Ganador",0);
    count[7]=1;
    snprintf(domestic.title[7],16,"%s",m<=8?"Campeon":"Clasificado");
  }
  view_t views[8]={0};
  uint16_t ids[8];
  span_t* groups=(span_t*)(screen+0x90);
  span_t* pages=(span_t*)(screen+0xa8);
  unsigned cur=*(uint32_t*)(screen+0xe8);
  page_t* original=(page_t*)pages->b+cur;
  for (int k=0;k<8;k++) {
    ids[k]=k?(uint16_t)(0xff00+k):original->b[0];
    views[k].id=ids[k];
    views[k].b=rows[k];
    views[k].cap=views[k].e=rows[k]+count[k];
  }
  page_t current={ids,ids+8,ids+8};
  span_t oldg=*groups,oldp=*pages;
  *groups=(span_t){views,views+8,views+8};
  *pages=(span_t){&current,&current+1,&current+1};
  *(uint32_t*)(screen+0xe8)=0;
  domestic.render=1;
  ((screen_t)(g_base+DRAW_FN))(screen);
  draw_rows(screen,views,8,4);
  title_boxes(screen,8,n);
  domestic.render=0;
  *groups=oldg; *pages=oldp;
  *(uint32_t*)(screen+0xe8)=cur;
  logf_("tree: reg %d page %d/%d",domestic.reg,page+1,domestic.pages);
  return 1;
}
