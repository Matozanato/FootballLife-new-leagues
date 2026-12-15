static int colombia_distribuir(uint32_t a[3][20],const int sizes[3],uint32_t b[16],
                             const uint32_t mov[4],uint32_t descem[2],uint32_t sobem[2])
{
  if (sizes[0]!=20) return 0;
  uint32_t reserva[16],ignorar[2],up[2];
  for (unsigned r=1;r<3;r++) {
    if (sizes[r]<=0) continue;
    if (sizes[r]!=20) return 0;
    memcpy(reserva,b,sizeof reserva);
    if (cal_swap_ids(a[r],20,reserva,16,mov,mov+2,ignorar,up)!=2) return 0;
  }
  return cal_swap_ids(a[0],20,b,16,mov,mov+2,descem,sobem);
}

#ifndef COLOMBIA_JOIN_TEST
static void colombia_exchange(void)
{
  if (colombia_moved) return;
  HMODULE layer=GetModuleHandleA("fl26brasil.dll");
  typedef int (*read_col_fn)(int,uint32_t*,int);
  read_col_fn ler=layer?(read_col_fn)(void*)GetProcAddress(layer,"fl26_swiss_col_virada"):NULL;
  uint32_t mov[4];
  if (!ler || ler(calendar_closing_year(game_date())-1,mov,4)!=4) return;
  const uint16_t upper[]={168,169,119};
  uint32_t a[3][20],b[16],scratch[CAL_MAXCLUBS],down[2],up[2];int sizes[3];
  for (unsigned i=0;i<3;i++) {
    sizes[i]=cal_list(upper[i],scratch);
    if (sizes[i]>20) return;
    if (sizes[i]>0) memcpy(a[i],scratch,(size_t)sizes[i]*sizeof *scratch);
  }
  if (cal_list(340,scratch)!=16) return;
  memcpy(b,scratch,sizeof b);
  void** owner=*(void***)(uintptr_t)(g_base+OWNER_RVA);
  unsigned char* blk=owner?(unsigned char*)owner[0x48/8]:NULL;
  uint32_t mask=fl26_slot_mask((const unsigned char*)(uintptr_t)(g_base+CLUB_SLOT_READER_RVA));
  if (!blk || !mask || sizes[0]!=20) return;
  clubrec_fn club=(clubrec_fn)(uintptr_t)(g_base+CLUBREC_RVA);
  unsigned char* top=club(blk,a[0][0]),*low=club(blk,b[0]);
  if (!top || !low || colombia_distribuir(a,sizes,b,mov,down,up)!=2) return;
  uint32_t slot_up=fl26_club_slot(top,mask),slot_low=fl26_club_slot(low,mask);
  for (unsigned i=0;i<2;i++) {
    unsigned char* cq=club(blk,down[i]),*cp=club(blk,up[i]);
    if (!cq || !cp) return;
  }
  for (unsigned i=0;i<2;i++) {
    fl26_assign_slot(club(blk,down[i]),mask,slot_low);
    fl26_assign_slot(club(blk,up[i]),mask,slot_up);
  }
  setclubs_fn gravar=(setclubs_fn)(uintptr_t)(g_base+SETCLUBS_RVA);
  for (unsigned i=0;i<3;i++) if (sizes[i]==20) {
    vec32_t campo={a[i],a[i]+20,a[i]+20};gravar(upper[i],&campo,1);
  }
  vec32_t campo={b,b+16,b+16};gravar(340,&campo,1);
  colombia_moved=1;
  logf("new year: DIMAYOR 168<->340 -- %u/%u down, %u/%u up",mov[0],mov[1],mov[2],mov[3]);
}
#endif
