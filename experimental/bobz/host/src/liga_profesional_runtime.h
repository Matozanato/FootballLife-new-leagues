#ifndef BR_KIND_KO
#define BR_KIND_KO 46u
#endif
#define LPF_AP 1054u
#define LPF_CL 2078u
#define LPF_TITULO 3102u

#define LPF_FECHO 65456u

static int lpf_campo_ativo(void)
{
  const unsigned char* r=get_rec(LPF_CL);
  return r && *(const uint32_t*)(r+0x80)==22;
}

static int lpf_edicao(void)
{
  const unsigned char* rec=get_rec(30);
  int ano=rec?*(const uint16_t*)(rec+0x2fc):0,cal=orc_cal_year();

  return ano>=2026 && ano<2999?(cal>ano?cal:ano):cal;
}

typedef struct {
  co_row_t tab[2][30];
  uint8_t zonas[30];
} lpf_semestral_t;

static int lpf_tabelas(int ano,lpf_semestral_t* s)
{
  unsigned char* rec=get_rec(30);
  if (!rec || rec_count(rec)!=30 || !lpf_grade(30)) return 0;
  const uint32_t* times=rec_clubs(rec);
  const brgrid_t* grade=NULL;
  for (int i=0;i<brgrid_count;i++) if (brgrid[i].reg==30) {grade=brgrid+i;break;}
  unsigned slots[32];
  if (!grade || !brgrid_slots(grade,times,slots)) return 0;
  int fases[30][30];
  memset(fases,-1,sizeof fases);
  memset(s,0,sizeof *s);
  for (unsigned i=0;i<30;i++) {
    s->tab[0][i].club=s->tab[1][i].club=times[i];
    if (ano==2026) for (unsigned j=0;j<30;j++) if (grade->ids[i]==lpf_zonas[j][0])
      s->zonas[slots[i]]=(uint8_t)lpf_zonas[j][1];
  }
  for (unsigned i=0;i<grade->count;i++) {
    const brgrid_pair_t* p=&grade->pairs[i];
    fases[slots[p->home]][slots[p->away]]=p->md>=grade->rounds/2;
  }
  uint32_t cap, vistos[30]={0};
  const unsigned char* ms=br_matches(&cap);
  for (uint32_t i=0;ms && i<cap;i++) {
    const unsigned char* m=ms+(size_t)i*MATCH_STRIDE;
    if (*(const uint16_t*)m==0xffff || *(const uint16_t*)(m+4)!=30 || m[6]>=BR_KIND_KO ||
        *(const uint16_t*)(m+8)!=ano || !(m[7]&0x40)) continue;
    unsigned a=0,b=0;
    while (a<30 && !same_club(times[a],*(const uint32_t*)(m+0x14))) a++;
    while (b<30 && !same_club(times[b],*(const uint32_t*)(m+0x18))) b++;
    if (a==30 || b==30 || fases[a][b]<0 || (vistos[a]&(1u<<b))) return 0;
    vistos[a]|=1u<<b;
    co_row_t* tab=s->tab[fases[a][b]];
    co_add(tab+a,m[0x1c],m[0x1f],0);co_add(tab+b,m[0x1f],m[0x1c],1);
  }
  return 1;
}

static unsigned lpf_fechou(const co_row_t* tab,int ano)
{
  for (unsigned i=0;i<30;i++) if (tab[i].games!=(ano==2026?16:15)) return 0;
  return 1;
}

static int lpf_ranking(const lpf_semestral_t* s,unsigned fase,int ano,co_row_t* rows)
{
  const co_row_t* tab=s->tab[fase];
  if (!lpf_fechou(tab,ano)) return 0;
  if (ano!=2026) {memcpy(rows,tab,30*sizeof *rows);qsort(rows,30,sizeof *rows,ur1_cmp);return 1;}
  unsigned pos[2]={0,15};
  for (unsigned i=0;i<30;i++) rows[pos[s->zonas[i]]++]=tab[i];
  qsort(rows,15,sizeof *rows,ur1_cmp);qsort(rows+15,15,sizeof *rows,ur1_cmp);
  return 1;
}

static void lpf_memoria(uint16_t rid,const co_row_t* anual,int ano)
{
  uint32_t dados[30];
  for (unsigned i=0;i<30;i++) dados[i]=(anual[i].club>>14)|((uint32_t)anual[i].points<<17);
  chsc_reter(rid+(ano%3),dados,30);
}

static void lpf_anuais(const lpf_semestral_t* s,co_row_t* anual)
{
  for (unsigned i=0;i<30;i++) {
    co_row_t a=s->tab[0][i],b=s->tab[1][i];
    anual[i]=(co_row_t){.club=a.club,.points=a.points+b.points,.games=a.games+b.games,
                       .gf=a.gf+b.gf,.ga=a.ga+b.ga};
  }
}

static unsigned lpf_media_anterior(uint32_t id,int ano,const uint32_t* dados,int n)
{
  if (n==30) {
    for (unsigned i=0;i<30;i++) if ((dados[i]&0x1ffffu)==id) return 1+((dados[i]>>17)<<8);
    return 0;
  }
  if (ano<2024 || ano>2026) return 0;
  for (unsigned i=0;i<30;i++) if (lpf_historico[i][0]==id) {
    unsigned jogos=lpf_historico[i][4];
    unsigned varios=ano==2024?41:32;
    if ((ano==2024 && jogos!=105) || (ano==2025 && jogos<64)) return 0;
    return varios+(lpf_historico[i][ano-2023]<<8);
  }
  return 0;
}

static int lpf_descensos(const co_row_t* anual,int ano,uint32_t* saida)
{
  uint32_t memoria[2][30];
  int n[2];
  for (int j=0;j<2;j++) {
    n[j]=fl26_swiss_kept_table(65520u+((ano-j-1)%3),900,memoria[j],30);
    if (ano-j-1>2026 && n[j]!=30) return 0;
  }
  unsigned p[30],jogos[30],media=0,geral=0;
  int empate_m=0,empate_g=0;
  for (unsigned i=0;i<30;i++) {
    uint32_t id=anual[i].club>>14;
    p[i]=anual[i].points;jogos[i]=anual[i].games;
    for (int j=0;j<2;j++) {
      int y=ano-j-1;
      unsigned x=lpf_media_anterior(id,y,memoria[j],n[j]);
      if (!x) break;
      p[i]+=x>>8;jogos[i]+=(x&255)==1?(y==2026?32:30):(x&255);
    }
    int d=(int)(p[i]*jogos[media])-(int)(p[media]*jogos[i]);
    if (!i || d<0) {media=i;empate_m=0;}
    else if (!d && pe2_sorteio(anual[i].club,ano)<pe2_sorteio(anual[media].club,ano)) media=i;
  }
  if (empate_m) return 0;
  if (media==0) geral=1;
  for (unsigned i=0;i<30;i++) if (i!=media && i!=geral) {
    int d=anual[i].points-anual[geral].points;
    if (d<0) {geral=i;empate_g=0;}
    else if (!d && pe2_sorteio(anual[i].club,ano)<pe2_sorteio(anual[geral].club,ano)) geral=i;
  }
  if (empate_g) return 0;
  saida[0]=anual[media].club>>14;saida[1]=anual[geral].club>>14;
  return 2;
}

static unsigned lpf_posicao(const co_row_t* tab,uint32_t clube)
{
  unsigned i=0;
  while (i<30 && !same_club(tab[i].club,clube)) i++;
  return i;
}

static void lpf_mando(uint32_t* jogo,const co_row_t* tab,int ano)
{
  unsigned a=lpf_posicao(tab,jogo[0]),b=lpf_posicao(tab,jogo[1]);
  if (a==30 || b==30) return;
  unsigned p=ano==2026?a%15:a,q=ano==2026?b%15:b;
  if (p>q || (p==q && ur1_cmp(tab+a,tab+b)>0)) {
    uint32_t x=jogo[0];jogo[0]=jogo[1];jogo[1]=x;
  }
}

static int lpf_disputar(unsigned semestre,int ano,int hoje,unsigned fase,
                        uint32_t* times,uint32_t* vence,uint32_t* perde)
{
  static const uint16_t calendario[2][2][4]={{{128,131,135,143},{323,331,338,345}},
                                             {{122,129,136,143},{317,324,331,338}}};
  unsigned n=8u>>fase,abre=calendario[ano!=2026][semestre][fase],limite=abre+9;
  uint16_t d[8][2]={0};
  for (unsigned i=0;i<n;i++) {
    d[i][0]=abre;
    if (ano==2026) for (unsigned j=0;j<sizeof lpf_matas/sizeof *lpf_matas;j++) {
      const uint32_t* m=lpf_matas[j];
      if (m[0]==semestre && m[1]==fase && m[2]==times[2*i]>>14 && m[3]==times[2*i+1]>>14)
        d[i][0]=m[4];
    }
    if (d[i][0]+5u>limite) limite=d[i][0]+5u;
  }
  uint16_t rid=semestre?LPF_CL:LPF_AP;
  chcup_agendar(rid,51+fase,ano,hoje,times,n,d,abre,limite);
  return chcup_edicao(rid,51+fase,ano,n,0,vence,perde);
}

static int lpf_playoff(const lpf_semestral_t* s,unsigned semestre,int ano,int hoje,
                       const uint32_t* quedas,uint32_t* campeao,uint32_t* vice)
{
  co_row_t tab[30];
  if (!lpf_ranking(s,semestre,ano,tab)) return 0;
  static const uint8_t oitavas[]={0,15,7,8,3,12,4,11,1,14,6,9,2,13,5,10};
  uint32_t campo[16],v[8];
  if (ano==2026) {
    uint32_t g[2][8];
    for (unsigned z=0;z<2;z++) for(unsigned i=0,j=0;i<15 && j<8;i++) {
      uint32_t t=tab[15*z+i].club;
      if (!quedas || (t>>14!=quedas[0] && t>>14!=quedas[1])) g[z][j++]=t;
    }
    for (unsigned i=0;i<8;i++) {campo[2*i]=g[i%2][i/2];campo[2*i+1]=g[1-i%2][7-i/2];}
  } else {
    uint32_t g[16];
    for (unsigned i=0,j=0;i<30 && j<16;i++) {
      uint32_t t=tab[i].club;
      if (!quedas || (t>>14!=quedas[0] && t>>14!=quedas[1])) g[j++]=t;
    }
    for (unsigned i=0;i<16;i++) campo[i]=g[oitavas[i]];
  }
  for (unsigned f=0;f<4;f++) {
    if (!lpf_disputar(semestre,ano,hoje,f,campo,v,f==3?vice:NULL)) return 0;
    unsigned n=8u>>f;
    if (ano==2026 && f<=1) {
      for (unsigned i=0;i<n/2;i++) {campo[2*i]=v[i];campo[2*i+1]=v[n-1-i];}
    } else memcpy(campo,v,n*sizeof *campo);
    if (f<3) for (unsigned i=0;i<n;i+=2) lpf_mando(campo+i,tab,ano);
  }
  *campeao=v[0];return 1;
}

static void lpf_tick(int ano,int hoje)
{
  if (ano<2026 || hoje<119 || !lpf_campo_ativo()) return;
  lpf_semestral_t s;
  if (!lpf_tabelas(ano,&s)) return;
  uint32_t a,va,c,vc;
  int ap=lpf_playoff(&s,0,ano,hoje,NULL,&a,&va);
  if (!lpf_fechou(s.tab[0],ano) || !lpf_fechou(s.tab[1],ano)) return;
  uint32_t quedas[2],fecho[36]={0};
  co_row_t anual[30];
  lpf_anuais(&s,anual);
  lpf_memoria(65520u,anual,ano);
  int n=lpf_descensos(anual,ano,quedas);
  if (n==2) chsc_reter(LPF_TITULO,quedas,2);
  int cl=lpf_playoff(&s,1,ano,hoje,n==2?quedas:NULL,&c,&vc);
  qsort(anual,30,sizeof *anual,ur1_cmp);
  for (unsigned i=0;i<30;i++) fecho[6+i]=anual[i].club>>14;
  if (!ap || !cl) return;
  fecho[0]=a>>14;fecho[1]=c>>14;fecho[2]=va>>14;fecho[3]=vc>>14;
  if (n==2) {fecho[4]=quedas[0];fecho[5]=quedas[1];}
  chsc_reter(LPF_FECHO,fecho,36);
}

static int lpf_fecho_ler(int max_age,uint32_t* out)
{
  const final_t* f=final_of(LPF_FECHO);
  if (!f || f->n!=36 || !retained_recent(abs_day(),f->day,max_age)) f=final_of(30);
  if (!f || f->n!=36 || !retained_recent(abs_day(),f->day,max_age)) return 0;
  memcpy(out,f->club,36*sizeof *out);
  return 36;
}

__declspec(dllexport) int fl26_swiss_lpf_fechamento(int ano,uint32_t* saida,int cap)
{
  if (!lpf_campo_ativo() || !saida || cap<36 || orc_cal_year()!=ano+1) return 0;
  return lpf_fecho_ler(120,saida);
}

__declspec(dllexport) int fl26_swiss_lpf_descensos(int ano,uint32_t* saida,int cap)
{
  if (!lpf_campo_ativo() || !saida || cap<2 || orc_cal_year()!=ano+1) return 0;
  return fl26_swiss_kept_table(LPF_TITULO,120,saida,2)==2?2:0;
}
