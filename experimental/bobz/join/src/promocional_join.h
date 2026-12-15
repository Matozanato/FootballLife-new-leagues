#define pa_trocar(c,baixo,n,ids,mov,volta) pa_trocar_d(c,baixo,n,ids,mov,volta,0)
static int pa_trocar_d(uint32_t* c,uint32_t baixo[2][CAL_MAXCLUBS],int n[2],
                       const uint32_t ids[5],uint32_t mov[4],uint32_t volta,int direto)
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
  if (n[z]<=7 && !volta && !direto) return 0;
  mov[0]=baixo[z][a[z]];mov[1]=c[ac];c[ac]=mov[0];
  int troca=ids[4]==ids[3];
  if (troca) {
    mov[2]=baixo[w][b[w]];mov[3]=c[pc];
    c[pc]=mov[2];baixo[w][b[w]]=mov[3];
  }
  n[z]--;
  memmove(&baixo[z][a[z]],&baixo[z][a[z]+1],(size_t)(n[z]-a[z])*sizeof *baixo[z]);
  if (direto) baixo[z][n[z]++]=mov[1];
  if (volta) {
    unsigned v=n[0]<n[1]?0:n[1]<n[0]?1:z;
    baixo[v][n[v]++]=volta;
  }
  return troca?4:2;
}

static int pa_volta_livre(uint32_t volta,const uint32_t* c,uint32_t baixo[2][CAL_MAXCLUBS],const int n[2],
                          const uint32_t* bm,int nbm)
{
  return volta && club_find(c,28,volta)<0 && club_find(baixo[0],n[0],volta)<0 && club_find(baixo[1],n[1],volta)<0 &&
         club_find(bm,nbm,volta)<0;
}

static uint32_t pa_inativo(const uint32_t* v,int lidos,int corrente,const uint32_t* c,uint32_t baixo[2][CAL_MAXCLUBS],
                           const int n[2],const uint32_t* bm,int nbm,int* antigo)
{
  uint32_t id=lidos<5?0:corrente?(lidos>=6?v[5]:0):v[1];
  *antigo=0;
  if (id && id<0x3ffffu && pa_volta_livre(id<<14,c,baixo,n,bm,nbm)) return id;
  id=!corrente && lidos>=6?v[5]:0;
  return (*antigo=id && id<0x3ffffu && pa_volta_livre(id<<14,c,baixo,n,bm,nbm))?id:0;
}

#ifndef PA_JOIN_TEST
static void pa_exchange(void)
{
  if (pa_moved || !cal_exchanged(56320)) return;
  HMODULE layer=GetModuleHandleA("fl26brasil.dll");
  typedef int (*ler_fn)(int,uint32_t*,int);
  ler_fn ler=layer?(ler_fn)(void*)GetProcAddress(layer,"fl26_swiss_promocional_fechamento"):NULL;
  uint32_t ids[6]={0},c[CAL_MAXCLUBS],baixo[2][CAL_MAXCLUBS],moves[4];
  const uint16_t r[]={56320,63000,63001};
  int ano=calendar_closing_year(game_date())-1;
  int lidos=ler?ler(ano,ids,6):0;
  if ((lidos!=5 && lidos!=6) || cal_list(r[0],c)!=28) return;
  int n[2]={cal_list(r[1],baixo[0]),cal_list(r[2],baixo[1])};
  void** owner=*(void***)(uintptr_t)(g_base+OWNER_RVA);
  unsigned char* blk=owner?(unsigned char*)owner[0x48/8]:NULL;
  uint32_t mask=fl26_slot_mask((const unsigned char*)(uintptr_t)(g_base+CLUB_SLOT_READER_RVA));
  if (!blk || !mask || !find_record(r[0]) || !find_record(r[1]) || !find_record(r[2])) return;
  clubrec_fn club=(clubrec_fn)(uintptr_t)(g_base+CLUBREC_RVA);

  uint32_t bm[CAL_MAXCLUBS];int nbm=cal_list(335,bm);
  uint32_t volta=lidos==6 && ids[5] && ids[5]<0x3ffffu && ids[5]!=ids[1]?club_handle(ids[5]<<14,1):0;
  unsigned char* tv=volta && volta>>14==ids[5]?club(blk,volta):NULL;
  if (!tv || *(const uint32_t*)tv!=volta || !pa_volta_livre(volta,c,baixo,n,bm,nbm>0?nbm:0)) {
    if (lidos==6 && ids[5]) logf("new year: Promocional -- %u (suspended a season ago) not readmitted: already listed in the C, the Promocional or the B Metropolitana",ids[5]);
    volta=0;tv=NULL;
  }
  int kq=club_find(c,28,ids[1]<<14),direto=kq>=0 && usuario_e(c[kq]);
  int troca=pa_trocar_d(c,baixo,n,ids,moves,volta,direto);
  if (!troca) return;
  unsigned char* times[4];
  for(int i=0;i<troca;i++) {
    times[i]=club(blk,moves[i]);
    if (!times[i] || *(const uint32_t*)times[i]!=moves[i]) return;
  }
  uint32_t slot=fl26_club_slot(times[1],mask),slot_pa=fl26_club_slot(times[0],mask);
  unsigned slot_volta=tv?fl26_club_slot(tv,mask):0;
  if (troca==4) {
    fl26_assign_slot(times[3],mask,fl26_club_slot(times[2],mask));
    fl26_assign_slot(times[2],mask,slot);
  }
  fl26_assign_slot(times[0],mask,slot);
  fl26_assign_slot(times[1],mask,direto?slot_pa:0x7b);
  if (tv) fl26_assign_slot(tv,mask,slot_pa);
  field_store(r[0],28,c);field_store(r[1],n[0],baixo[0]);field_store(r[2],n[1],baixo[1]);
  pa_moved=1;
  logf("new year: Primera C and Promocional -- up %u, suspended %u, playoff winner %u, lower lists %d/%d",
       ids[0],direto?0:ids[1],ids[4],n[0],n[1]);
  if (direto) logf("USUARIO-SEM-LIGA: %u fica em %u (desfiliacao do Promocional ARG: desce direto, opcao A; Promocional %d)",
                   ids[1],club_find(baixo[0],n[0],moves[1])>=0?r[1]:r[2],n[0]+n[1]);
  if (tv) logf("new year: Promocional -- %u readmitted after a season suspended (CAMP-REG-06), from slot %u",ids[5],slot_volta);
}

__declspec(dllexport) int fl26_join_inativos(uint32_t* out,int cap)
{
  int date=game_date(),s=calendar_closing_year(date),k=0;
  HMODULE layer=GetModuleHandleA("fl26brasil.dll");
  if (!out || cap<1 || date<0 || !layer) return 0;
  int desde=date-((s-1)*365+334);
  typedef int (*kept_fn)(uint32_t,int,uint32_t*,int);
  kept_fn kept=(kept_fn)(void*)GetProcAddress(layer,"fl26_swiss_kept_table");
  uint32_t v[6]={0},c[CAL_MAXCLUBS],baixo[2][CAL_MAXCLUBS],bm[CAL_MAXCLUBS];
  if (kept && desde>=0 && cal_list(56320,c)==28) {
    int n[2]={cal_list(63000,baixo[0]),cal_list(63001,baixo[1])},nbm=cal_list(335,bm);
    int corrente=1,lidos=kept(64024,desde,v,6);
    if (lidos<5) {corrente=0;lidos=kept(64024,desde+115,v,6);}
    int antigo=0;
    uint32_t id=n[0]>0 && n[1]>0 && nbm>0?pa_inativo(v,lidos,corrente,c,baixo,n,bm,nbm,&antigo):0;
    if (id && k<cap) {out[3*k]=id;out[3*k+1]=(uint32_t)(s-antigo);out[3*k+2]=(uint32_t)(s+1-antigo);k++;}
  }
  typedef int (*susp_fn)(int,uint32_t*,int);
  susp_fn susp=(susp_fn)(void*)GetProcAddress(layer,"fl26_swiss_apf_c_suspenso_de");
  uint32_t id=0;
  int nb=cal_list(343,bm),nc=cal_list(62464,c);
  for (int antigo=0;susp && k<cap && nb>0 && nc>0 && antigo<2;antigo++) {
    if (susp(s-1-antigo,&id,1)!=1 || !id || id>=0x3ffffu || club_find(bm,nb,id<<14)>=0 || club_find(c,nc,id<<14)>=0) continue;
    out[3*k]=id;out[3*k+1]=(uint32_t)(s-antigo);out[3*k+2]=(uint32_t)(s+1-antigo);k++;
    break;
  }
  static uint32_t dito[2];
  if (k && (dito[0]!=out[0] || dito[1]!=(k>1?out[3]:0))) {
    dito[0]=out[0];dito[1]=k>1?out[3]:0;
    for (int i=0;i<k;i++) logf("inactive clubs: %u sits season %u out, back in %u (ARG-INATIVO)",out[3*i],out[3*i+1],out[3*i+2]);
  }
  return k;
}
#endif
