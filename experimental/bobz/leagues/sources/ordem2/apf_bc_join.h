static int apf_bc_trocar(uint32_t* b,unsigned nb,uint32_t* c,unsigned nc,const uint32_t ids[4],uint32_t mov[4])
{
  if (nb<17 || nb>18 || nc<11 || nc>12) return 0;
  for(unsigned i=0;i<4;i++) {
    if (!ids[i] || ids[i]>=0x3ffffu) return 0;
    for(unsigned j=0;j<i;j++) if(ids[i]==ids[j])return 0;
  }
  int bi[2],ci[2];
  for(unsigned i=0;i<2;i++) {
    uint32_t sobe=ids[i]<<14,cai=ids[i+2]<<14;
    if ((bi[i]=club_find(b,nb,cai))<0 || (ci[i]=club_find(c,nc,sobe))<0 ||
        club_find(b,nb,sobe)>=0 || club_find(c,nc,cai)>=0) return 0;
  }
  for(unsigned i=0;i<2;i++) {
    mov[i]=c[ci[i]];mov[i+2]=b[bi[i]];
    c[ci[i]]=mov[i+2];b[bi[i]]=mov[i];
  }
  return 2;
}

#ifndef APF_BC_JOIN_TEST
static void apf_bc_exchange(void)
{
  if (apf_bc_moved) return;
  HMODULE layer=GetModuleHandleA("fl26brasil.dll");
  typedef int (*ler_fn)(int,uint32_t*,int);
  ler_fn ler=layer?(ler_fn)(void*)GetProcAddress(layer,"fl26_swiss_apf_bc_fechamento"):NULL;
  int ano=calendar_closing_year(game_date())-1;
  uint32_t ids[4],b[CAL_MAXCLUBS],c[CAL_MAXCLUBS],moves[4];
  if (!ler || ler(ano,ids,4)!=4) return;
  int nb=cal_list(343,b),nc=cal_list(62464,c);
  if (apf_bc_trocar(b,nb,c,nc,ids,moves)!=2) return;
  void** owner=*(void***)(uintptr_t)(g_base+OWNER_RVA);
  unsigned char* blk=owner?(unsigned char*)owner[0x48/8]:NULL;
  uint32_t mask=fl26_slot_mask((const unsigned char*)(uintptr_t)(g_base+CLUB_SLOT_READER_RVA));
  if (!blk || !mask) return;
  clubrec_fn club=(clubrec_fn)(uintptr_t)(g_base+CLUBREC_RVA);
  unsigned char* times[4];
  for(unsigned i=0;i<4;i++) {
    times[i]=club(blk,moves[i]);
    if (!times[i] || *(const uint32_t*)times[i]!=moves[i]) return;
  }
  for(unsigned i=0;i<2;i++) {
    uint32_t p=fl26_club_slot(times[i],mask),q=fl26_club_slot(times[i+2],mask);
    fl26_assign_slot(times[i],mask,q);fl26_assign_slot(times[i+2],mask,p);
  }
  setclubs_fn set=(setclubs_fn)(uintptr_t)(g_base+SETCLUBS_RVA);
  vec32_t sul={b,b+nb,b+CAL_MAXCLUBS},baixo={c,c+nc,c+CAL_MAXCLUBS};
  set(343,&sul,1);set(62464,&baixo,1);
  apf_bc_moved=1;
  logf("new year: Paraguay B <-> C -- %u/%u up, %u/%u down",ids[0],ids[1],ids[2],ids[3]);
}
#endif
