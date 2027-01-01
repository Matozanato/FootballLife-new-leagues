static int lpf_trocar(uint32_t elite[30],uint32_t nacional[2][18],
                      const uint32_t cai[2],const uint32_t sobe[2],uint32_t saida[4],unsigned zona[2])
{
  if (cai[0]==cai[1] || sobe[0]==sobe[1]) return 0;
  int e[2],b[2];
  for (unsigned i=0;i<2;i++) {
    if (!cai[i] || !sobe[i] || cai[i]==sobe[1-i]) return 0;
    e[i]=club_find(elite,30,cai[i]<<14);
    if (e[i]<0 || club_find(elite,30,sobe[i]<<14)>=0) return 0;
    int a=club_find(nacional[0],18,sobe[i]<<14),z=club_find(nacional[1],18,sobe[i]<<14);
    if ((a<0)==(z<0) || club_find(nacional[0],18,cai[i]<<14)>=0 ||
        club_find(nacional[1],18,cai[i]<<14)>=0) return 0;
    zona[i]=a<0;b[i]=a<0?z:a;
  }
  for (unsigned i=0;i<2;i++) {
    saida[i]=elite[e[i]];saida[2+i]=nacional[zona[i]][b[i]];
    elite[e[i]]=saida[2+i];nacional[zona[i]][b[i]]=saida[i];
  }
  return 2;
}

#ifndef LPF_JOIN_TEST
static void lpf_exchange(void)
{
  if (lpf_moved) return;
  HMODULE layer=GetModuleHandleA("fl26brasil.dll");
  typedef int (*leitor)(int,uint32_t*,int);
  leitor sobe=layer?(leitor)(void*)GetProcAddress(layer,"fl26_swiss_nacional_fechamento"):NULL;
  leitor desce=layer?(leitor)(void*)GetProcAddress(layer,"fl26_swiss_lpf_descensos"):NULL;
  int ano=calendar_closing_year(game_date())-1;
  uint32_t na[21],quedas[2];
  if (!sobe || !desce || sobe(ano,na,21)!=21 || desce(ano,quedas,2)!=2) return;
  uint32_t campos[3][CAL_MAXCLUBS];
  if (cal_list(30,campos[0])!=30 || cal_list(333,campos[1])!=18 || cal_list(334,campos[2])!=18) return;
  uint32_t nacional[2][18],move[4];unsigned zona[2];
  memcpy(nacional[0],campos[1],sizeof nacional[0]);memcpy(nacional[1],campos[2],sizeof nacional[1]);
  if (lpf_trocar(campos[0],nacional,quedas,na,move,zona)!=2) return;
  void** owner=*(void***)(uintptr_t)(g_base+OWNER_RVA);
  unsigned char* blk=owner?(unsigned char*)owner[0x48/8]:NULL;
  uint32_t mask=fl26_slot_mask((const unsigned char*)(uintptr_t)(g_base+CLUB_SLOT_READER_RVA));
  if (!blk || !mask) return;
  clubrec_fn club=(clubrec_fn)(uintptr_t)(g_base+CLUBREC_RVA);
  unsigned char* membros[4];
  for (unsigned i=0;i<4;i++) {
    membros[i]=club(blk,move[i]);
    if (!membros[i] || *(const uint32_t*)membros[i]!=move[i]) return;
  }
  uint32_t slot=fl26_club_slot(membros[0],mask);
  for (unsigned i=0;i<2;i++) {
    fl26_assign_slot(membros[i],mask,fl26_club_slot(membros[2+i],mask));
    fl26_assign_slot(membros[2+i],mask,slot);
  }
  setclubs_fn registro=(setclubs_fn)(uintptr_t)(g_base+SETCLUBS_RVA);
  vec32_t topo={campos[0],campos[0]+30,campos[0]+30};
  registro(30,&topo,1);
  for (unsigned i=0;i<2;i++) {
    vec32_t campo={nacional[i],nacional[i]+18,nacional[i]+18};
    registro(333+i,&campo,1);
  }
  lpf_moved=1;
  logf("new year: LPF <-> Primera Nacional -- %u/%u down, %u/%u up, lower zones %u/%u",
       quedas[0],quedas[1],na[0],na[1],333+zona[0],333+zona[1]);
}
#endif
