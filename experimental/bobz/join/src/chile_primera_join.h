static int ch1_movimentos(const uint32_t* ta,const uint8_t* pa,int ra,const uint32_t* ordem,int no,uint32_t liguilla,
                          uint32_t caem[2],uint32_t sobem[2])
{
  if (ra!=16 || no!=16 || !cal_whole(pa,ra) || !liguilla || liguilla==ordem[0]) return 0;
  int k=1;
  while (k<8 && ordem[k]!=liguilla) k++;
  if (k==8) return 0;
  caem[0]=ta[14]>>14;caem[1]=ta[15]>>14;sobem[0]=ordem[0];sobem[1]=liguilla;
  return 2;
}

static int anfa_regra_estavel(uint16_t low,const uint32_t* s,const uint32_t* v,uint32_t cai[2],uint32_t sobe[2])
{
  if (low==325 && s) {cai[0]=s[1];cai[1]=s[2];sobe[0]=v[0];sobe[1]=v[1];}
  else if (low==427) {cai[0]=v[2];cai[1]=v[3];sobe[0]=v[8];sobe[1]=v[9];}
  else return 0;
  return cai[0] && cai[1] && sobe[0] && sobe[1] && cai[0]!=cai[1] && sobe[0]!=sobe[1] ? 2 : 0;
}

#ifndef CH1_JOIN_TEST
static void ch1_exchange(void)
{
  if (ch1_moved) return;
  HMODULE layer=GetModuleHandleA("fl26brasil.dll");
  typedef int (*ordem_fn)(unsigned,uint32_t*,int);
  typedef uint32_t (*liguilla_fn)(unsigned);
  ordem_fn ordem=layer?(ordem_fn)(void*)GetProcAddress(layer,"fl26_swiss_ch_ascenso_order"):NULL;
  liguilla_fn liguilla=layer?(liguilla_fn)(void*)GetProcAddress(layer,"fl26_swiss_ch_liguilla_winner"):NULL;
  int year=calendar_closing_year(game_date())-1;
  uint32_t asc[16],ta[CAL_MAXCLUBS],la[CAL_MAXCLUBS],lb[CAL_MAXCLUBS],caem[2],sobem[2],down[2],up[2];
  uint8_t pa[CAL_MAXCLUBS];
  int no=ordem?ordem((unsigned)year,asc,16):-1;
  if (no<0 || !liguilla) return;
  uint32_t w=liguilla((unsigned)year);
  int ra=cal_table(67,ta,pa),na=cal_list(67,la),nb=cal_list(338,lb);
  void** owner=*(void***)(uintptr_t)(g_base+OWNER_RVA);
  unsigned char* blk=owner?(unsigned char*)owner[0x48/8]:NULL;
  uint32_t mask=fl26_slot_mask((const unsigned char*)(uintptr_t)(g_base+CLUB_SLOT_READER_RVA));
  clubrec_fn club=(clubrec_fn)(uintptr_t)(g_base+CLUBREC_RVA);
  unsigned char* top=blk && na>0?club(blk,la[0]):NULL,*low=blk && nb>0?club(blk,lb[0]):NULL;
  if (na!=16 || nb!=16 || !mask || !top || !low || ch1_movimentos(ta,pa,ra,asc,no,w,caem,sobem)!=2 ||
      cal_swap_ids(la,na,lb,nb,caem,sobem,down,up)!=2) {
    logf("new year: 67<->338 %d -- Primera table %d/16, B order %d/16, Liguilla %u, lists %d/%d: nobody moves",
         year,ra,no,w,na,nb);
    return;
  }
  uint32_t slot_up=fl26_club_slot(top,mask),slot_low=fl26_club_slot(low,mask);
  for (unsigned i=0;i<2;i++) if (!club(blk,down[i]) || !club(blk,up[i])) return;
  for (unsigned i=0;i<2;i++) {
    fl26_assign_slot(club(blk,down[i]),mask,slot_low);
    fl26_assign_slot(club(blk,up[i]),mask,slot_up);
  }
  setclubs_fn gravar=(setclubs_fn)(uintptr_t)(g_base+SETCLUBS_RVA);
  vec32_t va={la,la+16,la+16},vb={lb,lb+16,lb+16};
  gravar(67,&va,1);gravar(338,&vb,1);
  ch1_moved=1;
  logf("new year: 67<->338 %d -- 2 down (%08x %08x) 2 up (%08x %08x): champion and Liguilla 720 winner",
       year,down[0],down[1],up[0],up[1]);
}
#endif
