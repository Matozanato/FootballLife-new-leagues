static const uint16_t col_amador_regs[9]={428,63089,63090,63091,63092,63093,63094,58368,60416};
static const unsigned col_amador_larguras[9]={30,20,23,23,20,20,23,19,19};

static int col_amador_grupo(uint16_t reg)
{
  for (unsigned i=1;i<9;i++) if (col_amador_regs[i]==reg) return 1;
  return 0;
}

static int col_amador_porta(uint16_t reg)
{
  int data=game_date();
  if (data<0) return col_amador_grupo(reg);
  int ano=data/365;
  if (col_amador_grupo(reg)) return ano<2027;
  if (reg!=960) return 0;
  if (ano>=2027) return 1;
  if (ano!=2026 || league_matches(reg)) return 0;
  uint32_t atual[CAL_MAXCLUBS],anterior[CAL_MAXCLUBS];
  int n=cal_list(reg,atual);
  if (n!=0 && n!=19) return 0;
  for (int i=0;i<n;i++) if (atual[i]>>14!=col_amador_abertura_projetada[i]) return 0;
  for (unsigned i=0;i<19;i++) {
    uint32_t id=col_amador_abertura_anterior[i];
    anterior[i]=club_handle(id<<14,1);
    if (!anterior[i] || anterior[i]>>14!=id) return 1;
  }
  field_store(reg,19,anterior);
  return 0;
}

static int col_amador_trocar(const uint32_t movimentos[30],unsigned char* blk,uint32_t mask,clubrec_fn club)
{
  uint32_t antes[9][CAL_MAXCLUBS],topo[CAL_MAXCLUBS],base[255],cairam[15],subiram[15];
  uint32_t check[CAL_MAXCLUBS];
  unsigned total=0;
  for (unsigned i=0;i<9;i++) {
    if (cal_list(col_amador_regs[i],antes[i])!=(int)col_amador_larguras[i]) return 0;
    if (!i) memcpy(topo,antes[i],30*sizeof(uint32_t));
    else {
      memcpy(base+total,antes[i],col_amador_larguras[i]*sizeof(uint32_t));
      total+=col_amador_larguras[i];
    }
  }
  for (unsigned i=0;i<30+total;i++) {
    uint32_t id=(i<30?topo[i]:base[i-30])>>14;
    if (!id || id==0x3ffffu) return 0;
    for (unsigned j=0;j<i;j++) if (id==((j<30?topo[j]:base[j-30])>>14)) return 0;
  }
  if (cal_swap_selected(topo,30,base,total,movimentos,movimentos+15,cairam,subiram,15)!=15) return 0;

  unsigned char* cd[15],*cs[15];
  uint32_t de=0,para=0;
  for (unsigned i=0;i<15;i++) {
    cd[i]=club(blk,cairam[i]);cs[i]=club(blk,subiram[i]);
    if (!cd[i] || !cs[i]) return 0;
    uint32_t a=fl26_club_slot(cd[i],mask),b=fl26_club_slot(cs[i],mask);
    if (!i) {de=a;para=b;}
    if (a!=de || b!=para || a==b) return 0;
  }
  unsigned pos=0;
  for (unsigned i=0;i<9;i++) {
    unsigned n=col_amador_larguras[i];
    uint16_t reg=col_amador_regs[i];
    uint32_t* lista=i?base+pos:topo;
    field_store(reg,n,lista);
    if (cal_list(reg,check)!=(int)n || memcmp(lista,check,n*sizeof(uint32_t))) {
      for (unsigned j=0;j<=i;j++) field_store(col_amador_regs[j],col_amador_larguras[j],antes[j]);
      return 0;
    }
    if (i) pos+=n;
  }
  for (unsigned i=0;i<15;i++) {
    fl26_assign_slot(cd[i],mask,para);
    fl26_assign_slot(cs[i],mask,de);
  }
  return 15;
}

#ifndef FL26_COL_JOIN_TEST
static void col_amador_exchange(void)
{
  int alvo=calendar_closing_year(game_date());
  if (alvo<2028 || col_amador_moved) return;
  HMODULE layer=GetModuleHandleA("fl26brasil.dll");
  typedef int (*ler_fn)(int,uint32_t*,int);
  ler_fn ler=layer?(ler_fn)(void*)GetProcAddress(layer,"fl26_swiss_col_amador_fechamento"):NULL;
  uint32_t movimentos[30];
  if (!ler || ler(alvo-1,movimentos,30)!=30) return;
  void** owner=*(void***)(uintptr_t)(g_base+OWNER_RVA);
  unsigned char* blk=owner?(unsigned char*)owner[0x48/8]:NULL;
  uint32_t mask=fl26_slot_mask((const unsigned char*)(uintptr_t)(g_base+CLUB_SLOT_READER_RVA));
  if (!blk || !mask) return;
  clubrec_fn club=(clubrec_fn)(uintptr_t)(g_base+CLUBREC_RVA);
  if (col_amador_trocar(movimentos,blk,mask,club) && (col_amador_moved=1))
    logf("Primera C: %u -- 15 clubes trocados com os oito blocos",alvo);
}
#endif
