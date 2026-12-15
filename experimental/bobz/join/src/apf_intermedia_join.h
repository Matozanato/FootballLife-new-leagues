static int apf_int_trocar(uint32_t inter[16],uint32_t* metro,int* n,uint32_t ufi[14],
                          const uint32_t ids[8],unsigned* fora,uint32_t reserva,uint32_t mov[7])
{
  if (*n<16 || *n>21 || *fora>7) return 0;
  unsigned extra=0;
  while (extra<2 && ids[6+extra] && ids[6+extra]<0x3ffffu && club_find(ufi,14,ids[6+extra]<<14)>=0 &&
         club_find(inter,16,ids[6+extra]<<14)<0 && club_find(metro,*n,ids[6+extra]<<14)<0) extra++;
  for (unsigned b=2;(*fora&1)+(*fora>>1&1)+(*fora>>2&1)>1+extra;b--) *fora&=~(1u<<b);
  const unsigned k=(*fora&1)+(*fora>>1&1)+(*fora>>2&1),cm=k<2?2:3-k;
  if (!*fora && (*n==21 || !(reserva>>14))) return 0;
  uint32_t sobe[3];
  for (unsigned i=0;i<3;i++) sobe[i]=i<cm?ids[i]:ids[5+i-cm];
  const uint32_t usados[6]={sobe[0],sobe[1],sobe[2],ids[2],ids[3],ids[4]};
  for (unsigned i=0;i<6;i++) {
    if (!usados[i] || usados[i]>=0x3ffffu || (!*fora && usados[i]==reserva>>14)) return 0;
    for(unsigned j=0;j<i;j++)if(usados[i]==usados[j])return 0;
  }
  if (!*fora && (club_find(inter,16,reserva)>=0 || club_find(metro,*n,reserva)>=0 || club_find(ufi,14,reserva)>=0)) return 0;
  int s[3],p[3];
  for (unsigned i=0;i<3;i++) {
    s[i]=i<cm?club_find(metro,*n,sobe[i]<<14):club_find(ufi,14,sobe[i]<<14);
    if (s[i]<0 || club_find(inter,16,sobe[i]<<14)>=0 || (i<cm?club_find(ufi,14,sobe[i]<<14):club_find(metro,*n,sobe[i]<<14))>=0)
      return 0;
  }
  for (unsigned i=0;i<3;i++) {
    p[i]=club_find(inter,16,ids[i+2]<<14);
    if (p[i]<0 || club_find(metro,*n,ids[i+2]<<14)>=0 || club_find(ufi,14,ids[i+2]<<14)>=0)return 0;
  }
  uint32_t up[3];
  for (unsigned i=0;i<3;i++) up[i]=i<cm?metro[s[i]]:ufi[s[i]];
  mov[0]=up[0];mov[1]=up[1];mov[5]=up[2];
  for(unsigned i=0,km=0,ku=cm;i<3;i++) {
    mov[i+2]=inter[p[i]];
    inter[p[i]]=up[i];
    if (*fora&(1u<<i)) ufi[s[ku++]]=mov[i+2];
    else if(km<cm)metro[s[km++]]=mov[i+2];
    else metro[(*n)++]=mov[i+2];
  }
  if (!*fora) ufi[s[2]]=reserva;
  mov[6]=ufi[s[2]];return 1;
}

#define APF_INT_ONDE 1
static int apf_int_onde(char* s,int cap,const uint32_t* inter,const uint32_t* metro,int n,const uint32_t* ufi,
                        const uint32_t ids[6])
{
  int p=0;s[0]=0;
  for (unsigned i=0;i<6 && p<cap-32;i++)
    p+=snprintf(s+p,(size_t)(cap-p),"%s%u:%s%s%s",i?" ":"",ids[i],club_find(inter,16,ids[i]<<14)>=0?"I":"",
                club_find(metro,n,ids[i]<<14)>=0?"M":"",club_find(ufi,14,ids[i]<<14)>=0?"U":"");
  return p;
}

#ifndef APF_INT_JOIN_TEST
static int apf_int_destino(uint32_t id)
{

  if ((id>=183527 && id<=183543) || (id>=187725 && id<=187726)) return 1;

  if ((id>=189600 && id<=189612) || id==188745 || id==190360) return 2;
  switch (id) {
    case 199000:case 199001:case 199002:case 183502:case 183503:case 183504:case 183505:case 183506:case 183507:
    case 183508:case 183509:case 183510:case 183511:case 183512:case 183513:case 183514:case 183515:case 183517:
    case 183519:case 183523:case 183525:case 183526:return 1;
    case 183516:case 183518:case 183520:case 183521:case 183522:case 183524:case 187724:return 2;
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
  uint32_t ids[8]={0},inter[CAL_MAXCLUBS],metro[CAL_MAXCLUBS],v[CAL_MAXCLUBS],ufi[14],moves[7];
  int lidos=ler&&guardar?ler(ano,ids,8):0;
  if (lidos!=6 && lidos!=8) return;
  if (cal_list(342,inter)!=16) { logf("new year: Paraguay Intermedia %d -- list of 342 is not 16, the APF closing is not applied",ano); return; }
  int n=cal_list(343,metro);
  const int largura[]={4,4,3,3};
  for (unsigned g=0,p=0;g<4;g++) {
    if (cal_list(62995+g,v)!=largura[g]) { logf("new year: Paraguay Intermedia %d -- UFI group %u not of %d, the APF closing is not applied",ano,62995+g,largura[g]); return; }
    memcpy(ufi+p,v,(size_t)largura[g]*sizeof *v);p+=largura[g];
  }
  unsigned fora=0;
  for(unsigned i=0;i<3;i++) {
    int dest=apf_int_destino(ids[i+2]);
    if (!dest) { logf("new year: Paraguay Intermedia %d -- relegated %u has no destination (capital/interior), the APF closing is not applied",ano,ids[i+2]); return; }
    if(dest==2)fora|=1u<<i;
  }

  uint32_t reserva=fora?0:club_handle(190360u<<14,1);
  const unsigned pedido=fora;
  if (!apf_int_trocar(inter,metro,&n,ufi,ids,&fora,reserva,moves)) {
    char onde[240];apf_int_onde(onde,sizeof onde,inter,metro,n,ufi,ids);
    logf("new year: Paraguay Intermedia %d -- the APF closing cannot be applied, nobody moves by it (promoted 1,2,6, relegated 3-5): %s; "
         "Metro %d, outside %u, reserve %s",ano,onde,n,fora,reserva?(club_find(ufi,14,reserva)>=0?"190360 already in UFI":"190360"):"none");
    return;
  }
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
  for(unsigned i=0;i<3;i++) fl26_assign_slot(times[i+2],mask,fora>>i&1?sufi:baixo);
  fl26_assign_slot(times[5],mask,pro);fl26_assign_slot(times[6],mask,sufi);
  field_store(342,16,inter);field_store(343,n,metro);
  apf_int_moved=1;
  logf("new year: Paraguay Intermedia -- %u/%u/%u promoted, %u/%u/%u relegated, Metro size %d",
       moves[0]>>14,moves[1]>>14,moves[5]>>14,ids[2],ids[3],ids[4],n);
  const unsigned k=(fora&1)+(fora>>1&1)+(fora>>2&1);
  if (k>1 || pedido!=fora)
    logf("new year: Paraguay Intermedia %d -- PAR-APF-1112: %u relegated from the interior go to the UFI (mask %u of %u), "
         "Nacional B promotes %u, Metro %u%s",ano,k,fora,pedido,k>1?k:1,k>1?3-k:2,
         pedido!=fora?"; Nacional B vice/3rd not known, the other interior relegated go to the Metro":"");
}
#endif
