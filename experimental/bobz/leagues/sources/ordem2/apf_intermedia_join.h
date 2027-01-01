static int apf_int_trocar(uint32_t inter[16],uint32_t* metro,int* n,uint32_t ufi[14],
                          const uint32_t ids[6],unsigned fora,uint32_t reserva,uint32_t mov[7])
{
  if (*n<16 || *n>19 || fora>4 || (fora && (fora&(fora-1)))) return 0;
  if (!fora && (*n==19 || !(reserva>>14))) return 0;
  for (unsigned i=0;i<6;i++) {
    if (!ids[i] || ids[i]>=0x3ffffu || (!fora && ids[i]==reserva>>14)) return 0;
    for(unsigned j=0;j<i;j++)if(ids[i]==ids[j])return 0;
  }
  if (!fora && (club_find(inter,16,reserva)>=0 || club_find(metro,*n,reserva)>=0 || club_find(ufi,14,reserva)>=0)) return 0;
  int m[2],p[3],u=club_find(ufi,14,ids[5]<<14);
  if (u<0 || club_find(inter,16,ids[5]<<14)>=0 || club_find(metro,*n,ids[5]<<14)>=0) return 0;
  for (unsigned i=0;i<2;i++) {
    m[i]=club_find(metro,*n,ids[i]<<14);
    if (m[i]<0 || club_find(inter,16,ids[i]<<14)>=0 || club_find(ufi,14,ids[i]<<14)>=0)return 0;
  }
  for (unsigned i=0;i<3;i++) {
    p[i]=club_find(inter,16,ids[i+2]<<14);
    if (p[i]<0 || club_find(metro,*n,ids[i+2]<<14)>=0 || club_find(ufi,14,ids[i+2]<<14)>=0)return 0;
  }
  mov[0]=metro[m[0]];mov[1]=metro[m[1]];mov[5]=ufi[u];
  for(unsigned i=0,k=0;i<3;i++) {
    mov[i+2]=inter[p[i]];
    inter[p[i]]=i<2?mov[i]:mov[5];
    if (fora==(1u<<i)) ufi[u]=mov[i+2];
    else if(k<2)metro[m[k++]]=mov[i+2];
    else metro[(*n)++]=mov[i+2];
  }
  if (!fora) ufi[u]=reserva;
  mov[6]=ufi[u];return 1;
}

#ifndef APF_INT_JOIN_TEST
static int apf_int_destino(uint32_t id)
{
  /* Origem da filiação e zona da sede, antes da habilitação anual da UFI. */
  if ((id>=73527 && id<=73543) || (id>=77725 && id<=77726)) return 1;
  switch (id) {
    case 1260:case 1261:case 2198:case 73502:case 73503:case 73504:case 73505:case 73506:case 73507:
    case 73508:case 73509:case 73510:case 73511:case 73512:case 73513:case 73514:case 73515:case 73517:
    case 73519:case 73523:case 73525:case 73526:return 1;
    case 73516:case 73518:case 73520:case 73521:case 73522:case 73524:case 77724:return 2;
    default:return 0;
  }
}

static void apf_int_exchange(void)
{
  if (apf_int_moved) return;
  HMODULE layer=GetModuleHandleA("fl26brasil.dll");
  typedef int (*ler_fn)(int,uint32_t*,int);
  typedef int (*guardar_fn)(int,const uint32_t*,int);
  ler_fn ler=layer?(ler_fn)(void*)GetProcAddress(layer,"fl26_swiss_apf_intermedia_fechamento"):NULL;
  guardar_fn guardar=layer?(guardar_fn)(void*)GetProcAddress(layer,"fl26_swiss_apf_ufi_inscrever"):NULL;
  int ano=calendar_closing_year(game_date())-1;
  uint32_t ids[6],inter[CAL_MAXCLUBS],metro[CAL_MAXCLUBS],v[CAL_MAXCLUBS],ufi[14],moves[7];
  if (!ler || !guardar || ler(ano,ids,6)!=6 || cal_list(342,inter)!=16) return;
  int n=cal_list(343,metro);
  const int largura[]={4,4,3,3};
  for (unsigned g=0,p=0;g<4;g++) {
    if (cal_list(62995+g,v)!=largura[g]) return;
    memcpy(ufi+p,v,(size_t)largura[g]*sizeof *v);p+=largura[g];
  }
  unsigned fora=0;
  for(unsigned i=0;i<3;i++) {
    int dest=apf_int_destino(ids[i+2]);if (!dest) return;
    if(dest==2)fora|=1u<<i;
  }
  /* shortcut: Naciónes Unidas cobre a vaga de projeção apenas se ainda estiver fora das divisões. */
  uint32_t reserva=fora?0:club_handle(78745u<<14,1);
  if (!apf_int_trocar(inter,metro,&n,ufi,ids,fora,reserva,moves)) return;
  void** owner=*(void***)(uintptr_t)(g_base+OWNER_RVA);
  unsigned char* blk=owner?(unsigned char*)owner[0x48/8]:NULL;
  uint32_t mask=fl26_slot_mask((const unsigned char*)(uintptr_t)(g_base+CLUB_SLOT_READER_RVA));
  if (!blk || !mask || !find_record(342) || !find_record(343)) return;
  clubrec_fn club=(clubrec_fn)(uintptr_t)(g_base+CLUBREC_RVA);
  unsigned char* times[7];
  for(unsigned i=0;i<7;i++) {
    times[i]=club(blk,moves[i]);
    if (!times[i] || *(const uint32_t*)times[i]!=moves[i]) return;
  }
  uint32_t pro=fl26_club_slot(times[2],mask),baixo=fl26_club_slot(times[0],mask),sufi=fl26_club_slot(times[5],mask);
  for (unsigned i=0;i<14;i++) ufi[i]>>=14;
  if (guardar(ano+1,ufi,14)!=14) return;
  for(unsigned i=0;i<2;i++) fl26_assign_slot(times[i],mask,pro);
  for(unsigned i=0;i<3;i++) fl26_assign_slot(times[i+2],mask,fora==(1u<<i)?sufi:baixo);
  fl26_assign_slot(times[5],mask,pro);fl26_assign_slot(times[6],mask,sufi);
  field_store(342,16,inter);field_store(343,n,metro);
  apf_int_moved=1;
  logf("new year: Paraguay Intermedia -- %u/%u/%u promoted, %u/%u/%u relegated, Metro size %d",
       ids[0],ids[1],ids[5],ids[2],ids[3],ids[4],n);
}
#endif
