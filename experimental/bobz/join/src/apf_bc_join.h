static int apf_bc_trocar(uint32_t* b,unsigned nb,uint32_t* c,unsigned nc,const uint32_t ids[4],uint32_t mov[4])
{
  if (nb<16 || nb>21 || nc<8 || nc>12) return 0;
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

static uint32_t apf_c_admitidos[74];

__declspec(dllexport) int fl26_join_apf_c_readmissao(const uint32_t* ato,int n)
{
  if (!ato || n!=2 || ato[0]<2027 || ato[0]>2100 || !ato[1] || ato[1]>=0x40000u ||
      (ato[1]>=190200u && ato[1]<190267u)) return 0;
  uint32_t* entrada=&apf_c_admitidos[ato[0]-2027];
  if (*entrada && *entrada!=ato[1]) return 0;
  *entrada=ato[1];
  return n;
}

static uint32_t apf_c_retorno(int ano)
{
  return ano>=2027 && ano<=2100?apf_c_admitidos[ano-2027]:0;
}

static int apf_bc_planejar(uint32_t* b,unsigned nb,uint32_t* c,unsigned nc,const uint32_t ids[6],
                           uint32_t admissao,uint32_t moves[4],int poupa)
{
  if (nb<16 || nb>21 || nc<8 || nc>12 || (nc==8 && !admissao && !poupa) || (poupa && admissao && nc==12) ||
      !ids[5] || ids[5]>=0x40000u || ids[5]==ids[0] || ids[5]==ids[1]) return 0;
  int suspenso=club_find(c,nc,ids[5]<<14);
  if (suspenso<0 || club_find(b,nb,ids[5]<<14)>=0 ||
      (admissao && (club_find(c,nc,admissao)>=0 || club_find(b,nb,admissao)>=0))) return 0;
  if (apf_bc_trocar(b,nb,c,nc,ids,moves)!=2) return 0;
  if (poupa) {if (admissao) c[nc++]=admissao;}
  else if (admissao) c[suspenso]=admissao;
  else {
    memmove(c+suspenso,c+suspenso+1,(nc-(unsigned)suspenso-1)*sizeof *c);
    c[--nc]=0;
  }
  return nc;
}

#ifndef APF_BC_JOIN_TEST
static void field_store(unsigned reg,unsigned n,uint32_t* handles);

static uint32_t apf_c_automatica(int ano,const uint32_t* b,int nb,const uint32_t* c,int nc,uint32_t suspenso_novo)
{
  HMODULE layer=GetModuleHandleA("fl26brasil.dll");
  typedef int (*susp_fn)(int,uint32_t*,int);
  susp_fn ler=layer?(susp_fn)(void*)GetProcAddress(layer,"fl26_swiss_apf_c_suspenso_de"):NULL;
  uint32_t id=0;
  if (!ler || ler(ano-1,&id,1)!=1 || !id || id>=0x3ffffu || id==suspenso_novo ||
      club_find(b,nb,id<<14)>=0 || club_find(c,nc,id<<14)>=0) return 0;
  uint32_t h=club_handle(id<<14,1);
  void** owner=*(void***)(uintptr_t)(g_base+OWNER_RVA);
  unsigned char* blk=owner?(unsigned char*)owner[0x48/8]:NULL;
  uint32_t mask=fl26_slot_mask((const unsigned char*)(uintptr_t)(g_base+CLUB_SLOT_READER_RVA));
  unsigned char* t=blk && mask && h>>14==id?((clubrec_fn)(uintptr_t)(g_base+CLUBREC_RVA))(blk,h):NULL;
  return t && *(const uint32_t*)t==h && fl26_club_slot(t,mask)==0x7b?id:0;
}
static void apf_bc_exchange(void)
{
  if (apf_bc_moved) return;
  HMODULE layer=GetModuleHandleA("fl26brasil.dll");
  typedef int (*ler_fn)(int,uint32_t*,int);
  ler_fn ler=layer?(ler_fn)(void*)GetProcAddress(layer,"fl26_swiss_apf_bc_fechamento"):NULL;
  int ano=calendar_closing_year(game_date())-1;
  uint32_t ids[6]={0},b[CAL_MAXCLUBS],c[CAL_MAXCLUBS],moves[4];
  int fechamento=ler?ler(ano,ids,6):0;
  int legado=fechamento==4;
  if (!legado && (fechamento!=6 || ids[4]!=(uint32_t)ano || !ids[5])) return;
  unsigned char* b_reg=(unsigned char*)find_record(343);
  unsigned char* c_reg=(unsigned char*)find_record(62464);
  if (!b_reg || !c_reg) return;
  uint32_t b0[CAL_MAXCLUBS],c0[CAL_MAXCLUBS],check[CAL_MAXCLUBS];
  int nb=cal_list(343,b0),nc=cal_list(62464,c0);
  if (nb<16 || nb>21 || nc<8 || nc>12) return;
  memcpy(b,b0,(unsigned)nb*sizeof *b);
  memcpy(c,c0,(unsigned)nc*sizeof *c);
  uint32_t id=legado?0:apf_c_retorno(ano+1);
  int automatica=!legado && !id && (id=apf_c_automatica(ano,b0,nb,c0,nc,ids[5]))!=0;
  uint32_t retorno=id?club_handle(id<<14,1):0;
  if (retorno>>14!=id) return;
  int ks=legado?-1:club_find(c0,nc,ids[5]<<14),poupa=ks>=0 && usuario_e(c0[ks]);
  int n=legado?(apf_bc_trocar(b,nb,c,nc,ids,moves)==2?nc:0):apf_bc_planejar(b,nb,c,nc,ids,retorno,moves,poupa);
  if (!n) return;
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
  uint32_t suspenso=legado?0:club_handle(ids[5]<<14,1);
  unsigned char* sai=suspenso && suspenso>>14==ids[5]?club(blk,suspenso):NULL;
  unsigned char* entra=retorno?club(blk,retorno):NULL;
  if ((!legado && (!sai || *(const uint32_t*)sai!=suspenso)) ||
      (retorno && (!entra || *(const uint32_t*)entra!=retorno || fl26_club_slot(entra,mask)!=0x7b))) return;
  const uint32_t c_slot=sai?fl26_club_slot(sai,mask):0,b_meta=*(uint32_t*)(b_reg+0x30c),c_meta=*(uint32_t*)(c_reg+0x30c);
  field_store(343,nb,b);
  field_store(62464,n,c);
  if (cal_list(343,check)!=nb || memcmp(check,b,(unsigned)nb*sizeof *b) ||
      cal_list(62464,check)!=n || memcmp(check,c,(unsigned)n*sizeof *c)) {
    field_store(343,nb,b0);field_store(62464,nc,c0);
    *(uint32_t*)(b_reg+0x30c)=b_meta;*(uint32_t*)(c_reg+0x30c)=c_meta;
    return;
  }
  for(unsigned i=0;i<2;i++) {
    uint32_t p=fl26_club_slot(times[i],mask),q=fl26_club_slot(times[i+2],mask);
    fl26_assign_slot(times[i],mask,q);fl26_assign_slot(times[i+2],mask,p);
  }
  if (sai && !poupa) fl26_assign_slot(sai,mask,0x7b);
  if (entra) fl26_assign_slot(entra,mask,c_slot);
  apf_bc_moved=1;
  logf("new year: Paraguay B <-> C -- %u/%u up, %u/%u down",ids[0],ids[1],ids[2],ids[3]);
  if (poupa) logf("USUARIO-SEM-LIGA: %u fica em 62464 (suspensao da Primera C PAR: nao suspenso; Primera C %d)",ids[5],n);
  if (automatica) logf("new year: Paraguay C -- readmissao automatica (adaptacao ML): %u volta apos uma temporada de suspensao; %u suspenso",
                       id,ids[5]);
}
#endif
