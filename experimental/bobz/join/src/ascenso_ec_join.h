static int asc_ec_trocar(uint32_t b[12],uint32_t asc[2][24],const uint32_t ids[4],uint32_t mov[4])
{
  for (unsigned i=0;i<4;i++) {
    if (!ids[i] || ids[i]>=0x3ffffu) return 0;
    for (unsigned j=0;j<i;j++) if (ids[i]==ids[j]) return 0;
  }
  int altos[2],baixos[2],grupo[2];
  for (unsigned i=0;i<2;i++) {
    uint32_t sobe=ids[i]<<14,cai=ids[i+2]<<14;
    if (club_find(b,12,sobe)>=0 || club_find(asc[0],24,cai)>=0 || club_find(asc[1],24,cai)>=0) return 0;
    altos[i]=club_find(b,12,cai);
    int a=club_find(asc[0],24,sobe),z=club_find(asc[1],24,sobe);
    if (altos[i]<0 || (a<0)==(z<0)) return 0;
    grupo[i]=a<0;baixos[i]=a<0?z:a;
  }
  for (unsigned i=0;i<2;i++) {
    uint32_t* a=asc[grupo[i]]+baixos[i];
    mov[i]=*a;mov[i+2]=b[altos[i]];
    *a=mov[i+2];b[altos[i]]=mov[i];
  }
  return 2;
}

#ifndef ASC_EC_JOIN_TEST
static void asc_ec_exchange(void)
{
  if (asc_ec_moved) return;
  HMODULE layer=GetModuleHandleA("fl26brasil.dll");
  typedef int (*ler_fn)(int,uint32_t*,int);
  ler_fn ler=layer?(ler_fn)(void*)GetProcAddress(layer,"fl26_swiss_ascenso_ec_fechamento"):NULL;
  int ano=calendar_closing_year(game_date())-1;
  uint32_t ids[4],ang[2][24],campo[3][CAL_MAXCLUBS],moves[4];
  const uint16_t regs[]={341,62991,62992};
  if (!ler || ler(ano,ids,4)!=4) return;
  for (unsigned i=0;i<3;i++) if (cal_list(regs[i],campo[i])!=(i?24:12)) return;
  memcpy(ang[0],campo[1],sizeof ang[0]);memcpy(ang[1],campo[2],sizeof ang[1]);
  if (asc_ec_trocar(campo[0],ang,ids,moves)!=2) return;
  void** owner=*(void***)(uintptr_t)(g_base+OWNER_RVA);
  unsigned char* blk=owner?(unsigned char*)owner[0x48/8]:NULL;
  uint32_t mask=fl26_slot_mask((const unsigned char*)(uintptr_t)(g_base+CLUB_SLOT_READER_RVA));
  if (!blk || !mask) return;
  clubrec_fn club=(clubrec_fn)(uintptr_t)(g_base+CLUBREC_RVA);
  unsigned char* times[4];
  for (unsigned i=0;i<4;i++) {
    times[i]=club(blk,moves[i]);
    if (!times[i] || *(const uint32_t*)times[i]!=moves[i]) return;
  }
  for (unsigned i=0;i<2;i++) {
    uint32_t p=fl26_club_slot(times[i],mask),q=fl26_club_slot(times[i+2],mask);
    fl26_assign_slot(times[i],mask,q);fl26_assign_slot(times[i+2],mask,p);
  }
  memcpy(campo[1],ang[0],sizeof ang[0]);memcpy(campo[2],ang[1],sizeof ang[1]);
  setclubs_fn set=(setclubs_fn)(uintptr_t)(g_base+SETCLUBS_RVA);
  for (unsigned i=0;i<3;i++) {
    vec32_t v={campo[i],campo[i]+(i?24:12),campo[i]+CAL_MAXCLUBS};
    set(regs[i],&v,1);
  }
  asc_ec_moved=1;
  logf("new year: Ecuador Serie B <-> Ascenso -- %u/%u up, %u/%u down",ids[0],ids[1],ids[2],ids[3]);
}
#endif
