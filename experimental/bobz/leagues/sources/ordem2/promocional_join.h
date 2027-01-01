/* Fecha a C e o Promocional juntos quando os cinco direitos estão disponíveis. */
static int pa_trocar(uint32_t* c,uint32_t baixo[2][CAL_MAXCLUBS],int n[2],
                     const uint32_t ids[5],uint32_t mov[4])
{
  for (unsigned k=0;k<4;k++) {
    if (!ids[k] || ids[k]>=0x3ffffu) return 0;
    for(unsigned j=0;j<k;j++) if(ids[j]==ids[k]) return 0;
  }
  if (ids[4]!=ids[2] && ids[4]!=ids[3]) return 0;
  int ac=club_find(c,28,ids[1]<<14),pc=club_find(c,28,ids[2]<<14);
  if (ac<0 || pc<0 || club_find(c,28,ids[0]<<14)>=0 || club_find(c,28,ids[3]<<14)>=0) return 0;
  int a[2],b[2];
  for (unsigned z=0;z<2;z++) {
    if (n[z]<7 || n[z]>9 || club_find(baixo[z],n[z],ids[1]<<14)>=0 || club_find(baixo[z],n[z],ids[2]<<14)>=0) return 0;
    a[z]=club_find(baixo[z],n[z],ids[0]<<14);b[z]=club_find(baixo[z],n[z],ids[3]<<14);
  }
  if ((a[0]<0)==(a[1]<0) || (b[0]<0)==(b[1]<0)) return 0;
  unsigned z=a[0]<0,w=b[0]<0;
  if (n[z]<=7) return 0;
  mov[0]=baixo[z][a[z]];mov[1]=c[ac];c[ac]=mov[0];
  int troca=ids[4]==ids[3];
  if (troca) {
    mov[2]=baixo[w][b[w]];mov[3]=c[pc];
    c[pc]=mov[2];baixo[w][b[w]]=mov[3];
  }
  n[z]--;
  memmove(&baixo[z][a[z]],&baixo[z][a[z]+1],(size_t)(n[z]-a[z])*sizeof *baixo[z]);
  return troca?4:2;
}

#ifndef PA_JOIN_TEST
static void pa_exchange(void)
{
  if (pa_moved || !cal_exchanged(56320)) return;
  HMODULE layer=GetModuleHandleA("fl26brasil.dll");
  typedef int (*ler_fn)(int,uint32_t*,int);
  ler_fn ler=layer?(ler_fn)(void*)GetProcAddress(layer,"fl26_swiss_promocional_fechamento"):NULL;
  uint32_t ids[5],c[CAL_MAXCLUBS],baixo[2][CAL_MAXCLUBS],moves[4];
  const uint16_t r[]={56320,63000,63001};
  int ano=calendar_closing_year(game_date())-1;
  if (!ler || ler(ano,ids,5)!=5 || cal_list(r[0],c)!=28) return;
  int n[2]={cal_list(r[1],baixo[0]),cal_list(r[2],baixo[1])};
  int troca=pa_trocar(c,baixo,n,ids,moves);
  if (!troca) return;
  void** owner=*(void***)(uintptr_t)(g_base+OWNER_RVA);
  unsigned char* blk=owner?(unsigned char*)owner[0x48/8]:NULL;
  uint32_t mask=fl26_slot_mask((const unsigned char*)(uintptr_t)(g_base+CLUB_SLOT_READER_RVA));
  if (!blk || !mask || !find_record(r[0]) || !find_record(r[1]) || !find_record(r[2])) return;
  clubrec_fn club=(clubrec_fn)(uintptr_t)(g_base+CLUBREC_RVA);
  unsigned char* times[4];
  for(int i=0;i<troca;i++) {
    times[i]=club(blk,moves[i]);
    if (!times[i] || *(const uint32_t*)times[i]!=moves[i]) return;
  }
  uint32_t slot=fl26_club_slot(times[1],mask);
  if (troca==4) {
    fl26_assign_slot(times[3],mask,fl26_club_slot(times[2],mask));
    fl26_assign_slot(times[2],mask,slot);
  }
  fl26_assign_slot(times[0],mask,slot);
  fl26_assign_slot(times[1],mask,0x7b);
  field_store(r[0],28,c);field_store(r[1],n[0],baixo[0]);field_store(r[2],n[1],baixo[1]);
  pa_moved=1;
  logf("new year: Primera C and Promocional -- up %u, suspended %u, playoff winner %u, lower lists %d/%d",
       ids[0],ids[1],ids[4],n[0],n[1]);
}
#endif
