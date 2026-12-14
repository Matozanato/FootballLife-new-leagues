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
  uint32_t panel[5][2];
  view_t views[5]={0};
  uint16_t ids[5];
  for (int k=0;k<5;k++) {
    ids[k]=(uint16_t)(0xff00+k);
    views[k].id=ids[k];
    for (int j=0;j<2;j++) panel[k][j]=handles[ic_path[k][j]];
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
