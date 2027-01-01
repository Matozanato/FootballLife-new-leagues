static int simon_swap(uint32_t campos[4][CAL_MAXCLUBS],const uint32_t* ids,uint32_t* sobem,uint32_t* caem)
{
  unsigned total=ids[2]?2:1;
  int alta[2]={-1,-1},baixa[2]={-1,-1},grupo[2]={-1,-1};
  if (!ids[0] || !ids[1] || (!!ids[2]!=!!ids[3]) || ids[0]==ids[2] || ids[1]==ids[3]) return 0;
  for (unsigned k=0;k<total;k++) {
    uint32_t u=ids[2*k],d=ids[2*k+1];
    for (unsigned i=0;i<16;i++) {
      uint32_t t=campos[0][i]>>14;
      if (t==u) return 0;
      if (t==d) {
        if (alta[k]>=0) return 0;
        alta[k]=i;
      }
    }
    for (unsigned g=1;g<4;g++) for (unsigned i=0;i<23;i++) {
      uint32_t t=campos[g][i]>>14;
      if (t==d) return 0;
      if (t==u) {
        if (grupo[k]>=0) return 0;
        baixa[k]=i;grupo[k]=g;
      }
    }
    if (alta[k]<0 || baixa[k]<0) return 0;
  }
  for (unsigned i=0;i<total;i++) {
    uint32_t* alta_at=campos[0]+alta[i], *baixa_at=campos[grupo[i]]+baixa[i];
    sobem[i]=*baixa_at;caem[i]=*alta_at;
    *alta_at=sobem[i];*baixa_at=caem[i];
  }
  return total;
}

#ifndef FL26_JOIN_TEST
static int simon_apply(const uint16_t* closed,int nclosed,unsigned char* blk,uint32_t mask,clubrec_fn club)
{
  const uint16_t regs[]={223,429,1453,2477};
  for (unsigned i=0;i<4;i++) {
    int tem=0;
    for (int j=0;j<nclosed;j++) tem|=closed[j]==regs[i];
    if (!tem) return 0;
  }
  HMODULE layer=GetModuleHandleA("fl26brasil.dll");
  typedef int (*moves_fn)(int,uint32_t*,int);
  moves_fn movimentos=layer?(moves_fn)(void*)GetProcAddress(layer,"fl26_swiss_simon_virada"):NULL;
  uint32_t ids[4],campos[4][CAL_MAXCLUBS],sobem[2],caem[2];
  if (!movimentos || movimentos(calendar_closing_year(game_date())-1,ids,4)!=4) return 0;
  unsigned char* modelos[2]={NULL,NULL};
  for (unsigned i=0;i<4;i++) {
    if (cal_list(regs[i],campos[i])!=(i?23:16)) return 0;
    if (i<2) modelos[i]=club(blk,campos[i][0]);
  }
  if (!modelos[0] || !modelos[1]) return 0;
  uint32_t slots[]={fl26_club_slot(modelos[0],mask),fl26_club_slot(modelos[1],mask)};
  int n=simon_swap(campos,ids,sobem,caem);
  if (!n) return 0;
  unsigned char* equipes[2][2];
  for (int i=0;i<n;i++) {
    equipes[i][0]=club(blk,sobem[i]);equipes[i][1]=club(blk,caem[i]);
    if (!equipes[i][0] || !equipes[i][1]) return 0;
  }
  for (int i=0;i<n;i++) {
    fl26_assign_slot(equipes[i][0],mask,slots[0]);
    fl26_assign_slot(equipes[i][1],mask,slots[1]);
  }
  for (unsigned i=0;i<4;i++) {
    uint32_t* lista=campos[i];
    vec32_t v={lista,lista+(i?23:16),lista+CAL_MAXCLUBS};
    ((setclubs_fn)(uintptr_t)(g_base+SETCLUBS_RVA))(regs[i],&v,1);
  }
  return n;
}
#endif
