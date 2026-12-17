#include "fl27icpath.h"

static void ic_labels(const uint32_t* field)
{
  static uint32_t cached[6];
  static char labels[6][72];
  if (memcmp(cached,field,sizeof cached)) {
    memcpy(cached,field,sizeof cached);
    for (int k=0;k<6;k++) snprintf(labels[k],72,"Club %u",field[k]>>14);
    char path[MAX_PATH+32],line[256];
    snprintf(path,sizeof path,"%sfl27icteams.txt",g_dir);
    FILE* f=fopen(path,"rb");
    if (f) {
      while (fgets(line,sizeof line,f)) {
        unsigned id;
        int used=0;
        if (sscanf(line,"%u %n",&id,&used)!=1 || !used || id>=0x3ffff) continue;
        int k=club_at(field,6,id<<14);
        if (k<0) continue;
        line[strcspn(line,"\r\n")]=0;
        snprintf(labels[k],72,"%.71s",line+used);
      }
      fclose(f);
    }
  }
  for (int k=0;k<6;k++) memcpy(ic_records[k]+4,labels[k],72);
}

static int ic_preview(unsigned char* screen)
{
  if (*(int*)(screen+0xc4)!=1 || !cup_mode() || ic_render) return 0;
  int i=0;
  while (i<g_ncups && (g_cups[i].master!=1 || g_cups[i].cid!=1)) i++;
  if (i==g_ncups || g_nnat[i]!=6) return 0;
  uint32_t field[6], user=cup_user();
  memcpy(field,g_nat[i],sizeof field);
  if (ic_place(field,6,user,ic_user_confed(user))<0) return 0;
  uint32_t handles[10];
  for (int k=0;k<10;k++) {
    unsigned char* r=ic_records[k];
    memset(r,0,0x690);
    r[0x41d]=0xff;
    if (k<6) {
      unsigned id=field[k]>>14;
      if (!id || id==0x3ffff || club_at(field,k,field[k])>=0) return 0;
      handles[k]=(id<<14)|k;
      if (id==(user>>14)) r[0x41d]=0;
    } else {
      handles[k]=((0x3ff0u+k-6)<<14)|k;
      snprintf((char*)r+4,72,"Ganador %d",k-5);
    }
    *(uint32_t*)r=handles[k];
  }
  ic_labels(field);
  /* Group-box order: top row p_team_0=Previa (tie 0), p_team_1=Las Americas (tie 2);
     then p_team_2=Africa-Asia-Oceania (tie 1), p_team_3=Challenger (tie 3), p_team_4=Final (tie 4). */
  static const int vis_tie[5]={0,2,1,3,4};
  uint32_t panel[5][2];
  view_t views[5]={0};
  uint16_t ids[5];
  for (int k=0;k<5;k++) {
    int tie=vis_tie[k];
    ids[k]=(uint16_t)(0xff00+k);
    views[k].id=ids[k];
    for (int j=0;j<2;j++) panel[k][j]=handles[ic_path[tie][j]];
    views[k].b=panel[k];
    views[k].cap=views[k].e=panel[k]+2;
  }
  span_t* groups=(span_t*)(screen+0x90);
  span_t* pages=(span_t*)(screen+0xa8);
  unsigned cur=*(uint32_t*)(screen+0xe8);
  page_t page={ids,ids+5,ids+5};
  span_t oldg=*groups,oldp=*pages;
  *groups=(span_t){views,views+5,views+5};
  *pages=(span_t){&page,&page+1,&page+1};
  *(uint32_t*)(screen+0xe8)=0;
  ic_render=1;
  ic_seen=0;
  ((screen_t)(g_base+DRAW_FN))(screen);
  draw_rows(screen,views,5,4);
  title_boxes(screen,5,0);
  ic_render=0;
  *groups=oldg;
  *pages=oldp;
  *(uint32_t*)(screen+0xe8)=cur;
  logf_("IC: bracket rows=%03x user=%u final=%u",ic_seen,user>>14,field[5]>>14);
  return 1;
}

/* A single-match cup (the UEFA Super Cup) opens the group screen with no group, so it showed no
   club: draw its two as one box. The pair is the one ASSIGN registers: the cup's two entries,
   the user's club in the second place when it is neither of them. */
static int pair_render;
static uint32_t pair_handles[2];
static unsigned char pair_records[2][0x690];

static int pair_cup(int cid)
{
  if (cid==1) return -1;
  for (int i=0;i<g_ncups;i++)
    if ((int)g_cups[i].cid==cid && g_cups[i].master==g_cups[i].ko && !g_cups[i].groups) return i;
  return -1;
}

static int pair_field(int i, uint32_t* field)
{
  char path[MAX_PATH+32],line[256];
  snprintf(path,sizeof path,"%sfl27pairs.txt",g_dir);
  FILE* f=fopen(path,"rb");
  int found=0;
  if (f) {
    while (!found && fgets(line,sizeof line,f)) {
      unsigned reg,a,b;
      if (sscanf(line,"%u %u %u",&reg,&a,&b)!=3 || reg!=g_cups[i].master) continue;
      if (!a || !b || a==b || a>=0x3ffff || b>=0x3ffff) break;
      field[0]=a<<14;
      field[1]=b<<14;
      found=1;
    }
    fclose(f);
  }
  if (!found && g_nnat[i]==2) { memcpy(field,g_nat[i],2*sizeof *field); found=1; }
  return found;
}

/* a single-match cup opens the group draw screen: its own knockout screen shows empty crests */
static int pair_screen(unsigned cid)
{
  uint32_t field[2];
  int i=pair_cup((int)cid);
  return i>=0 && pair_field(i,field);
}

static void club_labels(const uint32_t* field, int n, unsigned char (*records)[0x690])
{
  for (int k=0;k<n;k++) snprintf((char*)records[k]+4,72,"Club %u",field[k]>>14);
  char path[MAX_PATH+32],line[256];
  snprintf(path,sizeof path,"%sfl27icteams.txt",g_dir);
  FILE* f=fopen(path,"rb");
  if (!f) return;
  while (fgets(line,sizeof line,f)) {
    unsigned id;
    int used=0;
    if (sscanf(line,"%u %n",&id,&used)!=1 || !used || id>=0x3ffff) continue;
    int k=club_at(field,n,id<<14);
    if (k<0) continue;
    line[strcspn(line,"\r\n")]=0;
    snprintf((char*)records[k]+4,72,"%.71s",line+used);
  }
  fclose(f);
}

static int pair_preview(unsigned char* screen)
{
  if (!cup_mode() || pair_render) return 0;
  int i=pair_cup(*(int*)(screen+0xc4));
  uint32_t field[2];
  if (i<0 || !pair_field(i,field)) return 0;
  uint32_t user=cup_user();
  if (user!=0xffffffffu && (user>>14) && club_at(field,2,user)<0) field[1]=user&0xffffc000u;
  for (int k=0;k<2;k++) {
    unsigned char* r=pair_records[k];
    memset(r,0,0x690);
    pair_handles[k]=(field[k]&0xffffc000u)|k;
    *(uint32_t*)r=pair_handles[k];
    r[0x41d]=(field[k]>>14)==(user>>14)?0:0xff;
  }
  club_labels(field,2,pair_records);
  uint16_t id=0xff00;
  view_t view={0};
  view.id=id;
  view.b=pair_handles;
  view.cap=view.e=pair_handles+2;
  page_t page={&id,&id+1,&id+1};
  span_t* groups=(span_t*)(screen+0x90);
  span_t* pages=(span_t*)(screen+0xa8);
  unsigned cur=*(uint32_t*)(screen+0xe8);
  span_t oldg=*groups,oldp=*pages;
  *groups=(span_t){&view,&view+1,&view+1};
  *pages=(span_t){&page,&page+1,&page+1};
  *(uint32_t*)(screen+0xe8)=0;
  pair_render=title_final=1;
  ((screen_t)(g_base+DRAW_FN))(screen);
  draw_rows(screen,&view,1,4);
  title_boxes(screen,1,2);
  pair_render=title_final=0;
  *groups=oldg;
  *pages=oldp;
  *(uint32_t*)(screen+0xe8)=cur;
  logf_("pair: cup %u draws %u v %u",g_cups[i].master,field[0]>>14,field[1]>>14);
  return 1;
}
