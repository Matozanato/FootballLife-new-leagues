
static int ic_preview(unsigned char* screen)
{
  if (*(int*)(screen+0xc4)!=1 || !cup_mode()) return 0;
  int i=-1;
  for (int k=0;k<g_ncups;k++) if (g_cups[k].master==1) i=k;
  if (i<0 || g_nnat[i]!=6) return 0;
  uint32_t field[6];
  memcpy(field,g_nat[i],sizeof field);
  uint32_t user=cup_user();
  if (user!=0xffffffffu) ic_place(field,6,user,ic_user_confed(user));
  static const int order[6]={2,1,0,3,4,5};
  uint32_t h[10];
  for (int k=0;k<6;k++) {
    uint32_t c=field[order[k]] & 0xffffc000u;
    if (!(c>>14) || (c>>14)==0x3ffff) return 0;
    h[k]=c|(uint32_t)k;
  }
  for (int k=0;k<4;k++) h[6+k]=((uint32_t)(0x3ff0+k)<<14)|(uint32_t)(6+k);
  for (int k=0;k<4;k++) {
    unsigned char* r=ic_records[k];
    memset(r,0,0x690);
    *(uint32_t*)r=h[6+k];
    r[0x41d]=0xff;
    snprintf((char*)r+4,72,"Ganador %d",k+1);
  }
  uint32_t panel[5][2]={
    {h[0],h[1]},
    {h[2],h[6]},
    {h[3],h[4]},
    {h[7],h[8]},
    {h[9],h[5]}
  };
  static const char* names[5]={"1 Previa  AFC-OFC","2 Ronda1 CAF-G1","3 Ronda1 CON-CON","4 Challenger","5 Final G4-UEFA"};
  for (int k=0;k<5;k++) snprintf(ic_title[k],sizeof ic_title[k],"%s",names[k]);
  view_t views[5];
  uint16_t ids[5];
  span_t* groups=(span_t*)(screen+0x90);
  span_t* pages=(span_t*)(screen+0xa8);
  unsigned cur=*(uint32_t*)(screen+0xe8);
  if (!pages->b || cur>=(size_t)((page_t*)pages->e-(page_t*)pages->b)) return 0;
  page_t* p=(page_t*)pages->b+cur;
  if (!p->b || p->e<=p->b) return 0;
  for (int k=0;k<5;k++) {
    ids[k]=k?(uint16_t)(0xff00+k):p->b[0];
    views[k].id=ids[k];
    views[k].b=panel[k];
    views[k].cap=views[k].e=views[k].b+2;
  }
  page_t page={ids,ids+5,ids+5};
  span_t oldg=*groups,oldp=*pages;
  *groups=(span_t){views,views+5,views+5};
  *pages=(span_t){&page,&page+1,&page+1};
  *(uint32_t*)(screen+0xe8)=0;
  ic_render=1;
  ((screen_t)(g_base+DRAW_FN))(screen);
  draw_rows(screen,views,5,4);
  title_boxes(screen,5,0);
  logf_("Intercontinental: five ties drawn, user %u",user>>14);
  ic_render=0;
  *groups=oldg; *pages=oldp;
  *(uint32_t*)(screen+0xe8)=cur;
  return 1;
}
