#define ARG_SUPER 92u
#define ARG_TROFEO 64123u
#define ARG_INT 64124u
#define ARG_RECOPA 64125u

static int arg_copas_ativas(void)
{
  const unsigned char* r=get_rec(ARG_RECOPA);
  return r && *(const uint32_t*)(r+0x80)==838;
}

static int arg_jogo(uint16_t rid,uint8_t fase,int ano,int hoje,int data,uint32_t a,uint32_t b,
                    uint32_t* campeao,uint32_t* vice)
{
  if (!a || !b || same_club(a,b)) return 0;
  uint32_t times[]={canon_club(a),canon_club(b)};
  uint16_t dias[][2]={{(uint16_t)data,0}};
  chcup_agendar(rid,fase,ano,hoje,times,1,dias,data,data+7);
  return chcup_edicao(rid,fase,ano,1,0,campeao,vice);
}

static unsigned arg_posicao(const uint32_t* tab,uint32_t t)
{
  unsigned i=0;
  while (i<30 && tab[i]!=t>>14) i++;
  return i;
}

static int arg_trofeo(int ano,int hoje,uint32_t* resultado)
{
  uint32_t a,va,c,vc,w,l,anual[30];
  if (!chcup_edicao(LPF_AP,54,ano,1,0,&a,&va) || !chcup_edicao(LPF_CL,54,ano,1,0,&c,&vc)) return 0;
  const final_t* dados=final_of(30);
  if (dados && dados->n==36 && retained_recent(abs_day(),dados->day,60)) memcpy(anual,dados->club+6,sizeof anual);
  else return 0;
  if (same_club(a,c)) {
    c=va;
    if (!same_club(va,vc)) {
      if (arg_posicao(anual,va)>arg_posicao(anual,vc)) {uint32_t h=va;va=vc;vc=h;}
      if (!arg_jogo(ARG_TROFEO,53,ano,hoje,349,va,vc,&c,NULL)) return 0;
    }
  }
  if (arg_posicao(anual,a)>arg_posicao(anual,c)) {uint32_t h=a;a=c;c=h;}
  if (!arg_jogo(ARG_TROFEO,54,ano,hoje,352,a,c,&w,&l)) return 0;
  resultado[0]=w>>14;resultado[1]=l>>14;
  return 2;
}

static unsigned arg_anual(const uint32_t* tab,uint32_t excluido,const uint32_t* caem)
{
  for (unsigned i=0;i<30;i++) if (tab[i] && tab[i]!=excluido && tab[i]!=caem[0] && tab[i]!=caem[1]) return tab[i];
  return 0;
}

static void arg_supercopas(int ano,int hoje)
{
  uint32_t trofeo[2],copa[2],lpf[36],local[2],inter[2];
  if (ano==2026) {
    local[0]=inter[0]=1238;local[1]=2726;inter[1]=1242;
  } else if (fl26_swiss_kept_table(ARG_TROFEO,385,trofeo,2)==2 &&
             fl26_swiss_kept_table(CA_CUP,385,copa,2)==2 &&
             fl26_swiss_kept_table(30,385,lpf,36)==36) {
    local[0]=copa[0];local[1]=trofeo[0]==copa[0]?trofeo[1]:trofeo[0];
    inter[0]=trofeo[0];
    if (inter[0]==lpf[4] || inter[0]==lpf[5]) inter[0]=arg_anual(lpf+6,0,lpf+4);
    inter[1]=arg_anual(lpf+6,inter[0],lpf+4);
  } else if (ano==2027) {
    local[0]=139;local[1]=2536;inter[0]=2536;inter[1]=139;
  } else return;
  uint32_t w,l,res[2];
  if (arg_jogo(ARG_SUPER,54,ano,hoje,315,local[0]<<14,local[1]<<14,&w,&l)) {
    res[0]=w>>14;res[1]=l>>14;chsc_reter(ARG_SUPER,res,2);
  }
  if (arg_jogo(ARG_INT,54,ano,hoje,268,inter[0]<<14,inter[1]<<14,&w,&l)) {
    res[0]=w>>14;res[1]=l>>14;chsc_reter(ARG_INT,res,2);
  }
}

static int arg_recopa_campo(int ano,uint32_t* campo)
{
  uint32_t orig[3][2];
  unsigned rids[]={CA_CUP,ARG_SUPER,ARG_INT};
  const uint32_t base[3][2]={{139,5454},{1238,2726},{1242,1238}};
  for (unsigned i=0;i<3;i++) if (fl26_swiss_kept_table(rids[i],180,orig[i],2)!=2) {
    if (ano!=2027) return 0;
    memcpy(orig[i],base[i],sizeof orig[i]);
  }
  campo[0]=orig[0][0];
  for (unsigned i=1;i<3;i++) {
    unsigned t=orig[i][0];
    for (unsigned j=0;j<i;j++) if (campo[j]==t) t=orig[i][1];
    for (unsigned j=0;j<i;j++) if (campo[j]==t) t=orig[0][1];
    for (unsigned j=0;j<i;j++) if (campo[j]==t) return 0;
    campo[i]=t;
  }
  return 1;
}

static int arg_recopa_classificar(int ano,const uint32_t* campo,uint32_t* saida)
{
  co_row_t tab[3]={{.club=campo[0]},{.club=campo[1]},{.club=campo[2]}};
  for (unsigned i=0;i<3;i++) {
    const unsigned char* round=ko_round(ARG_RECOPA,52+i);
    if (!orc_fresh(ARG_RECOPA,(unsigned char*)round,ano)) return 0;
    const uint32_t* slot=ko_slot((unsigned char*)round,0);
    const unsigned char* m=ko_match(*(const uint16_t*)(slot+2));
    uint32_t v;
    if (!brreg_score_winner(slot,&v)) return 0;
    unsigned a=0,b=0;
    while (a<3 && campo[a]!=slot[0]>>14) a++;
    while (b<3 && campo[b]!=slot[1]>>14) b++;
    if (a==3 || b==3 || a==b) return 0;
    int g=m[0x1c],h=m[0x1f],derrota_penal=(g==h);
    tab[a].gf+=g;tab[a].ga+=h;tab[b].gf+=h;tab[b].ga+=g;
    int mando=v>>14==campo[a];
    tab[a].points+=mando?3-derrota_penal:derrota_penal;
    tab[b].points+=mando?derrota_penal:3-derrota_penal;
  }
  qsort(tab,3,sizeof *tab,ur1_cmp);
  if (!ur1_cmp(tab,tab+1)) return 0;
  for (unsigned i=0;i<3;i++) saida[i]=tab[i].club;
  return 3;
}

static void arg_recopa_tick(int ano,int hoje)
{
  uint32_t t[3],ganha,perde,outra,nada;
  if (ano<=2026 || hoje>65 || !arg_recopa_campo(ano,t)) return;
  if (!arg_jogo(ARG_RECOPA,52,ano,hoje,16,t[1]<<14,t[2]<<14,&ganha,&perde) ||
      !arg_jogo(ARG_RECOPA,53,ano,hoje,20,t[0]<<14,perde,&outra,&nada) ||
      !arg_jogo(ARG_RECOPA,54,ano,hoje,24,t[0]<<14,ganha,&outra,&nada)) return;
  uint32_t tabela[3];
  if (arg_recopa_classificar(ano,t,tabela)==3) chsc_reter(ARG_RECOPA,tabela,3);
}

static void arg_copas_tick(int ano,int hoje)
{
  if (ano<2026 || !arg_copas_ativas()) return;
  uint32_t trofeu[2];
  if (hoje>=346 && arg_trofeo(ano,hoje,trofeu)==2) chsc_reter(ARG_TROFEO,trofeu,2);
  arg_supercopas(ano,hoje);
  arg_recopa_tick(ano,hoje);
}

static uint32_t arg_copas_campeao(uint16_t rid,int ano)
{
  if (rid==ARG_RECOPA) {
    const final_t* f=final_of(rid);
    return f && f->n==3 && f->day/365==abs_day()/365?canon_club(f->club[0]<<14):0;
  }
  uint32_t w;
  return chcup_edicao(rid,54,ano,1,0,&w,NULL)?w:0;
}
