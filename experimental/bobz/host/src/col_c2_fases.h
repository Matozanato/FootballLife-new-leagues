#ifndef BR_KIND_KO
#define BR_KIND_KO 46u
#endif

#define COL_C2_PRIMEIRA_DATA 238
static int col_c2_duelos(uint16_t rid,uint8_t fase,int ano,int hoje,int ida,
                         uint32_t* pares,unsigned n,uint32_t* ganham,uint32_t* perdem)
{
  const uint16_t datas[16][2]={{ida,ida+7},{ida,ida+7},{ida,ida+7},{ida,ida+7},
      {ida,ida+7},{ida,ida+7},{ida,ida+7},{ida,ida+7},{ida,ida+7},{ida,ida+7},
      {ida,ida+7},{ida,ida+7},{ida,ida+7},{ida,ida+7},{ida,ida+7},{ida,ida+7}};
  if (n<1 || n>16) return 0;
  chcup_agendar(rid,fase,ano,hoje,pares,n,datas,ida,ida+7);
  const brreg_t cfg={.league=960,.cup=rid,.year=ano};
  const brreg_phase_t etapa={.count=n,.second=ida+7};
  if (!brreg_kind_results(&cfg,fase,&etapa,ganham,perdem)) return 0;
  for (unsigned i=0;i<n;i++) {
    uint32_t a=pares[2*i],b=pares[2*i+1];
    if (!((same_club(ganham[i],a) && same_club(perdem[i],b)) ||
          (same_club(ganham[i],b) && same_club(perdem[i],a)))) return 0;
  }
  return 1;
}

static int col_c2_etapa(uint16_t rid,uint16_t outro,uint8_t fase,int ano,int hoje,int ida,
                        uint32_t* campo,unsigned n,uint32_t* ganhou,uint32_t* perdeu)
{
  if (n<2 || n>40) return 0;
  uint32_t pares[40];
  unsigned disputas=n/2, passagem=n%2;
  if (passagem) ganhou[0]=campo[0];
  for (unsigned i=0;i<disputas;i++) {
    pares[2*i]=campo[n-1-i];
    pares[2*i+1]=campo[i+passagem];
  }
  unsigned p=disputas>16?disputas/2:disputas;
  int ok=col_c2_duelos(rid,fase,ano,hoje,ida,pares,p,ganhou+passagem,perdeu);
  if (disputas>p) {
    if (!outro) return 0;
    int segundo=col_c2_duelos(outro,fase,ano,hoje,ida,pares+2*p,disputas-p,
                               ganhou+passagem+p,perdeu+p);
    ok=ok && segundo;
  }
  return ok;
}

static int col_c2_primeiros(int ano,int hoje,uint32_t classificados[15])
{
  if (hoje<COL_C2_PRIMEIRA_DATA-3) return 0;
  uint32_t zonas[3][40], nacionais[18], seguinte[20], sobras[20];
  unsigned n[3],total=0;
  if (!col_c2_classificados(ano,zonas,n)) return 0;
  const uint16_t rids[]={64113,64115,64116};
  int todos=1;
  for (unsigned i=0;i<3;i++) {
    if (!col_c2_etapa(rids[i],i==0?64114:0,50,ano,hoje,COL_C2_PRIMEIRA_DATA,
                       zonas[i],n[i],seguinte,sobras) ||
        !col_c2_etapa(rids[i],0,51,ano,hoje,COL_C2_PRIMEIRA_DATA+14,
                      seguinte,(n[i]+1)/2,zonas[i],sobras)) {
      todos=0;
      continue;
    }
    unsigned k=(n[i]+3)/4;
    if (total+k>18) return 0;
    memcpy(nacionais+total,zonas[i],k*sizeof(uint32_t));
    total+=k;
  }
  if (!todos || total!=18 ||
      !col_c2_etapa(64117,0,50,ano,hoje,COL_C2_PRIMEIRA_DATA+28,nacionais,total,seguinte,sobras)) return 0;
  uint32_t direitos[9];
  memcpy(direitos,seguinte,sizeof direitos);
  unsigned char* round=ko_round(64117,50);
  br_row_t apos[9]={{0}};
  for (unsigned i=0;i<9;i++) {
    const uint32_t* slot=ko_slot(round,i);
    const uint16_t* ids=(const uint16_t*)(slot+2);
    const unsigned char* ida=ko_slot_match(round,i,0), *volta=ko_slot_match(round,i,1);
    uint32_t vencedor;
    if (!ida || !volta || !brreg_score_winner(slot,&vencedor)) return 0;
    int lado=same_club(vencedor,slot[0])?1:0;
    int a=ko_goals(ida,lado), b=ko_goals(ida,1-lado);
    int c=ko_goals(volta,1-lado),d=ko_goals(volta,lado);
    apos[i].club=slot[lado];
    apos[i].pts=3*((a>b)+(c>d))+(a==b)+(c==d);
    apos[i].w=(a>b)+(c>d);
    apos[i].gf=a+c;
    apos[i].gd=a+c-b-d;
  }
  for (unsigned i=1;i<9;i++) for (unsigned j=i;j && col_c2_ordem(apos+j,apos+j-1)>0;j--) {
    br_row_t t=apos[j];apos[j]=apos[j-1];apos[j-1]=t;
  }
  unsigned tamanho=9;
  for (unsigned i=0;i<4;i++) {
    if (!col_c2_etapa(64118,0,(uint8_t)(50+i),ano,hoje,COL_C2_PRIMEIRA_DATA+42+14*i,
                      seguinte,tamanho,nacionais,sobras))
      return 0;
    tamanho=(tamanho+1)/2;
    memcpy(seguinte,nacionais,tamanho*sizeof *seguinte);
  }
  desempate_sorteio(apos,9,sizeof *apos,col_c2_q,ano);
  for (unsigned i=0;i<9;i++) classificados[i]=direitos[i]>>14;
  for (unsigned i=0;i<6;i++) classificados[9+i]=apos[i].club>>14;
  return 15;
}

static int col_c1_descensos(int ano,uint32_t out[15])
{
  unsigned char* rec=get_rec(428);
  if (!rec || *(const uint32_t*)(rec+0x80)!=543 || rec_count(rec)!=30) return 0;
  uint32_t cap,confrontos[30]={0};
  const unsigned char* jogos=br_matches(&cap);
  const uint32_t* inscritos=rec_clubs(rec);
  br_row_t tabela[30]={{0}};
  for (unsigned i=0;i<30;i++) {
    if (!(inscritos[i]>>14) || has_club(inscritos,i,inscritos[i])) return 0;
    tabela[i].club=inscritos[i];
  }
  for (unsigned i=0;jogos && i<cap;i++) {
    const unsigned char* m=jogos+(size_t)i*MATCH_STRIDE;
    if (*(const uint16_t*)m==0xffff || *(const uint16_t*)(m+4)!=428 ||
        *(const uint16_t*)(m+8)!=ano || m[6]>=BR_KIND_KO) continue;
    if (!(m[7]&0x40)) return 0;
    unsigned a=0,b=0;
    while (a<30 && !same_club(inscritos[a],*(const uint32_t*)(m+0x14))) a++;
    while (b<30 && !same_club(inscritos[b],*(const uint32_t*)(m+0x18))) b++;
    if (a==30 || b==30 || a==b || (confrontos[a]&(1u<<b))) return 0;
    confrontos[a]|=1u<<b;confrontos[b]|=1u<<a;
    int x=m[0x1c],y=m[0x1f];
    tabela[a].played++;tabela[b].played++;
    tabela[a].w+=x>y;tabela[b].w+=y>x;
    tabela[a].pts+=3*(x>y)+(x==y);tabela[b].pts+=3*(y>x)+(x==y);
    tabela[a].gf+=x;tabela[b].gf+=y;
    tabela[a].gd+=x-y;tabela[b].gd+=y-x;
  }
  for (unsigned i=0;i<30;i++) if (tabela[i].played!=29) return 0;
  for (unsigned i=1;i<30;i++) for (unsigned j=i;j && col_c2_ordem(tabela+j,tabela+j-1)>0;j--) {
    br_row_t t=tabela[j];tabela[j]=tabela[j-1];tabela[j-1]=t;
  }
  desempate_sorteio(tabela,30,sizeof *tabela,col_c2_q,ano);
  for (unsigned i=0;i<15;i++) out[i]=tabela[15+i].club>>14;
  return 15;
}

#define COL_AMADOR_FIM 65452u
static void col_c2_tick(int ano,int hoje)
{
  if (ano<2027 || hoje<COL_C2_PRIMEIRA_DATA-3 || !col_c2_ativo(COL_C2_CID)) return;
  final_t* f=final_of(COL_AMADOR_FIM);
  if (f && f->day/365==ano && f->n==30) return;
  uint32_t out[30];
  if (col_c2_primeiros(ano,hoje,out+15)!=15 || col_c1_descensos(ano,out)!=15) return;
  for (unsigned i=0;i<30;i++) {
    if (!out[i]) return;
    for (unsigned j=0;j<i;j++) if (out[i]==out[j]) return;
  }
  if (!f) f=final_new(COL_AMADOR_FIM);
  if (!f) return;
  f->reg=COL_AMADOR_FIM;f->n=30;f->day=ano*365+hoje;
  memcpy(f->club,out,sizeof out);
  state_store();
}

__declspec(dllexport) int fl26_swiss_col_amador_fechamento(int ano,uint32_t* out,int cap)
{
  if (ano<2027 || cap<30 || !out || !g_base) return 0;
  const final_t* f=final_of(COL_AMADOR_FIM);
  if (!f || f->day/365!=ano || f->n!=30) return 0;
  memcpy(out,f->club,30*sizeof *out);
  return 30;
}
