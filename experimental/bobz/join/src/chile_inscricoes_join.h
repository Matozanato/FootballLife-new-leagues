static uint32_t n_anfa[33];

__declspec(dllexport) int fl26_join_anfa_admissoes(const uint32_t* v,int n)
{
  if (!v || n!=33 || v[0]!=2027) return 0;
  for (unsigned i=1;i<33;i++) {
    if (!v[i] && (i==3 || i==4)) continue;
    if (!v[i] || v[i]>262143) return 0;
    for (unsigned j=1;j<i;j++) if (v[j]==v[i]) return 0;
  }
  memcpy(n_anfa,v,sizeof n_anfa);
  return 1;
}

static unsigned anfa_inscrever(const uint32_t* ato0,const uint32_t* seg,const uint32_t* r,
                               uint32_t clubes[3][CAL_MAXCLUBS],uint32_t usuario)
{
  uint32_t ato[33];
  memcpy(ato,ato0,sizeof ato);
  for (unsigned i=0;usuario && i<2;i++) if (!ato[3+i] && seg[1+i]==usuario) ato[3+i]=usuario;
  for (unsigned j=12;usuario && j<16;j++) if (r[j]==usuario) {
    int k=27;
    while (k>=0 && (club_find(clubes[0],14,ato[5+k]<<14)>=0 || club_find(clubes[1],14,ato[5+k]<<14)>=0 ||
                    club_find(clubes[2],28,ato[5+k]<<14)>=0)) k--;
    if (k<0) return 0;
    ato[5+k]=usuario;
  }
  if (ato[0]!=2027) return 0;
  const unsigned antes[]={14,14,28};
  uint32_t campo[3][CAL_MAXCLUBS]={{0}},sai_a[6]={r[0],r[1],r[2],r[3]},
           vem_a[8]={r[8],r[9],r[10],r[11]};
  unsigned sai=4,vem=4;
  const unsigned tamanhos[]={14,14u+!!ato[3]+!!ato[4],28};
  memcpy(campo[0],clubes[0],14*sizeof(uint32_t));
  for (unsigned i=0;i<2;i++) {
    if (ato[1+i]!=r[i] || (ato[3+i] && ato[3+i]!=seg[1+i]) || club_find(clubes[1],14,r[i]<<14)<0) return 0;
    int slot=club_find(clubes[0],14,seg[1+i]<<14);
    if (slot<0 || club_find(clubes[0],14,r[i]<<14)>=0 || club_find(clubes[1],14,r[2+i]<<14)<0) return 0;
    campo[0][slot]=r[i]<<14;
    if (ato[3+i]) vem_a[vem++]=seg[1+i];
  }
  for (unsigned i=0;i<2;i++) {
    uint32_t v=r[4+i],p=r[6+i];
    int sobe=club_find(clubes[2],28,v<<14)>=0 && club_find(clubes[1],14,p<<14)>=0;
    int fica=club_find(clubes[1],14,v<<14)>=0 && club_find(clubes[2],28,p<<14)>=0;
    if (sobe==fica) return 0;
    if (sobe) {vem_a[vem++]=v;sai_a[sai++]=p;}
  }
  for (unsigned i=8;i<16;i++) if (club_find(clubes[2],28,r[i]<<14)<0) return 0;
  unsigned n=0;
  for (unsigned i=0;i<14;i++) {
    uint32_t t=clubes[1][i];unsigned j=0;
    while (j<sai && sai_a[j]!=t>>14) j++;
    if (j==sai) campo[1][n++]=t;
  }
  if (n+vem!=tamanhos[1]) return 0;
  for (unsigned i=0;i<vem;i++) campo[1][n++]=vem_a[i]<<14;
  for (unsigned i=0;i<28;i++) campo[2][i]=ato[5+i]<<14;
  for (unsigned i=0;i<28;i++) {
    uint32_t t=clubes[2][i];unsigned j=12;
    while (j<16 && (r[j]!=t>>14 || r[j]==usuario)) j++;
    int permanece=j==16 && club_find(campo[1],tamanhos[1],t)<0;
    if ((club_find(campo[2],28,t)>=0)!=permanece) return 0;
  }
  for (unsigned i=2;i<sai;i++) if (club_find(campo[2],28,sai_a[i]<<14)<0) return 0;
  for (unsigned i=0;i<3;i++) for (unsigned j=0;j<tamanhos[i];j++) {
    uint32_t t=campo[i][j];
    if (!(t>>14) || club_find(campo[i],(int)j,t)>=0) return 0;
    for (unsigned k=0;k<i;k++) if (club_find(campo[k],tamanhos[k],t)>=0) return 0;
    if (i==2 && club_find(clubes[0],antes[0],t)>=0) return 0;
  }
  memcpy(clubes,campo,sizeof campo);
  return tamanhos[1];
}

#ifndef ANFA_INSCR_TEST
static void anfa_exchange(void)
{
  const unsigned rids[]={339,325,427};
  int ano=calendar_closing_year(game_date());
  if (anfa_moved) return;
  HMODULE layer=GetModuleHandleA("fl26brasil.dll");
  typedef int (*ler_fn)(int,uint32_t*,int);
  typedef int (*guardar_fn)(int,const uint32_t*,int);
  ler_fn anfa=layer?(ler_fn)(void*)GetProcAddress(layer,"fl26_swiss_anfa_movimentos"):NULL;

  if (n_anfa[0]!=(uint32_t)ano || !cal_exchanged(339)) {
    if (anfa && anfa(ano-1,NULL,0)>=0)
      logf("new year: ANFA %d -- %s: 339<->325 and 325<->427 %s", ano,
           n_anfa[0]!=(uint32_t)ano ? "no admission act for the year (jline fl26_join_anfa_admissoes)" : "338<->339 did not move",
           n_anfa[0]!=(uint32_t)ano ? "by the stable rule (HOM-02-38b, option A)" : "move nobody");
    return;
  }
  ler_fn seg=layer?(ler_fn)(void*)GetProcAddress(layer,"fl26_swiss_ch3_fechamento"):NULL;
  guardar_fn guardar=layer?(guardar_fn)(void*)GetProcAddress(layer,"fl26_swiss_anfa_inscritos"):NULL;
  uint32_t v[17],s[3],listas[3][CAL_MAXCLUBS]={{0}},pr[CAL_MAXCLUBS],asc[CAL_MAXCLUBS];
  if (!anfa || !seg || !guardar || anfa(ano-1,v,17)!=17 || seg(ano-1,s,3)!=3) return;
  if (cal_list(67,pr)!=16 || cal_list(338,asc)!=16 || club_find(asc,16,s[0]<<14)<0) return;
  const int antes[]={14,14,28};
  uint32_t anterior[3][CAL_MAXCLUBS],metas[3];
  unsigned char* regs[3];
  for (unsigned i=0;i<3;i++) {
    if (cal_list(rids[i],listas[i])!=antes[i] || !(regs[i]=(unsigned char*)find_record(rids[i]))) return;
    metas[i]=*(uint32_t*)(regs[i]+0x30c);
    memcpy(anterior[i],listas[i],antes[i]*sizeof(uint32_t));
  }
  uint32_t usuario=0;
  for (unsigned i=0;i<6 && !usuario;i++) {
    uint32_t id=i<4?v[12+i]:n_anfa[3+i-4]?0:s[1+i-4];
    if (id && id<0x3ffffu && usuario_e(club_handle(id<<14,1))) usuario=id;
  }
  const unsigned tamanhos[]={14,anfa_inscrever(n_anfa,s,v,listas,usuario),28};
  if (!tamanhos[1]) {logf("new year: ANFA %d -- the admission act does not fit the season's movements: nobody moves",ano);return;}
  void** owner=*(void***)(uintptr_t)(g_base+OWNER_RVA);
  unsigned char* blk=owner?(unsigned char*)owner[0x48/8]:NULL;
  uint32_t mask=fl26_slot_mask((const unsigned char*)(uintptr_t)(g_base+CLUB_SLOT_READER_RVA));
  if (!blk || !mask) return;
  clubrec_fn club=(clubrec_fn)(uintptr_t)(g_base+CLUBREC_RVA);
  unsigned char* membros[3][28];uint32_t titulares[3];
  unsigned char* descidos[4];
  unsigned char* recusados[2]={NULL,NULL};
  for (unsigned i=0;i<2;i++) if (!n_anfa[3+i] && s[1+i]!=usuario) {
    int p=club_find(anterior[0],14,s[1+i]<<14);
    if (p<0 || club_find(pr,16,anterior[0][p])>=0 || club_find(asc,16,anterior[0][p])>=0 ||
        !(recusados[i]=club(blk,anterior[0][p])) || *(uint32_t*)recusados[i]!=anterior[0][p]) return;
  }
  for (unsigned i=0;i<4;i++) {
    int p=club_find(anterior[2],28,v[12+i]<<14);
    if (p<0 || !(descidos[i]=club(blk,anterior[2][p])) || *(uint32_t*)descidos[i]!=anterior[2][p]) return;
  }
  for (unsigned i=0;i<3;i++) {
    unsigned char* model=club(blk,anterior[i][0]);
    if (!model || *(uint32_t*)model!=anterior[i][0]) return;
    titulares[i]=fl26_club_slot(model,mask);
    for (unsigned j=0;j<tamanhos[i];j++) {
      uint32_t id=listas[i][j]>>14,h=club_handle(id<<14,1);
      if (h>>14!=id || club_find(pr,16,h)>=0 || club_find(asc,16,h)>=0 || !(membros[i][j]=club(blk,h)) ||
          *(const uint32_t*)membros[i][j]!=h) return;
      listas[i][j]=h;
    }
  }
  uint32_t t3b[28];
  for (unsigned j=0;j<28;j++) t3b[j]=listas[2][j]>>14;
  for (unsigned i=0;i<3;i++) {
    field_store(rids[i],tamanhos[i],listas[i]);
    uint32_t ver[CAL_MAXCLUBS];
    unsigned j=0,n=tamanhos[i];
    if (cal_list(rids[i],ver)==(int)n) while(j<n && club_find(ver,n,listas[i][j])>=0) j++;
    if (j==n && (i<2 || guardar(ano,t3b,28)==28)) continue;
    for (unsigned k=0;k<=i;k++) {
      field_store(rids[k],antes[k],anterior[k]);
      *(uint32_t*)(regs[k]+0x30c)=metas[k];
    }
    return;
  }
  for (unsigned i=0;i<3;i++) for (unsigned j=0;j<tamanhos[i];j++)
    fl26_assign_slot(membros[i][j],mask,titulares[i]);
  for (unsigned i=0;i<4;i++) if (v[12+i]!=usuario) fl26_assign_slot(descidos[i],mask,0x7b);
  for (unsigned i=0;i<2;i++) if (recusados[i]) fl26_assign_slot(recusados[i],mask,0x7b);
  anfa_moved=1;
  logf("new year: ANFA %d -- Segunda 14, Tercera A %u, Tercera B 28",ano,tamanhos[1]);
  if (usuario) logf("USUARIO-SEM-LIGA: %u fica em %u (saida da ANFA no ato de %d)",usuario,club_find(listas[2],28,usuario<<14)>=0?427u:325u,ano);
}
#endif
