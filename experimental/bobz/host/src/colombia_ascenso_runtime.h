#include "colombia_ascenso_2026.h"
#ifndef BR_KIND_KO
#define BR_KIND_KO 46u
#endif

#define COTORNEO_I 1364u
#define COTORNEO_II 2388u
#define COTORNEO_KO 3412u
#define COL_PROMEDIO 65530u
static const uint16_t cotorneo_grupos[]={COTORNEO_I,COTORNEO_II};
static uint16_t cotorneo_registrando;

static int cotorneo_ativo(void)
{
  const unsigned char* r=get_rec(COTORNEO_KO);
  return r && *(const uint32_t*)(r+0x80)==226;
}

static int cotorneo_proprio(uint16_t r)
{
  return (r==COTORNEO_I || r==COTORNEO_II || r==COTORNEO_KO) && cotorneo_ativo();
}

static void cotorneo_listar(uint16_t reg,const uint32_t* times)
{
  cotorneo_registrando=reg;orc_list(reg,times,8);
  br_rodadas_nova_edicao(reg,orc_cal_year(),"colombia_ascenso_runtime");
  start_stage(0,reg);
  struct {uint16_t *b,*e,*c;} args={&reg,&reg+1,&reg+1};
  ((regall_fn)(uintptr_t)(g_base+REGALL_RVA))(0,&args);
  run_flush();cotorneo_registrando=0;
}

static unsigned cotorneo_sede(uint32_t handle)
{
  switch (handle>>14) {
    case 141330:case 141043:return 1;
    case 140981:case 140876:return 2;
    default:return 0;
  }
}

static int cotorneo_campos(int ano,unsigned turno,const co_row_t* ranks,uint32_t* campo)
{
  unsigned slots[8];
  for (unsigned i=0;i<8;i++) slots[i]=cotorneo_seeds[turno][i];
  if (ano!=2026) {
    unsigned seed=ano*667u+turno,lugares[6]={2,3,4,5,6,7};
    int pronto=0;
    for (unsigned tentativa=0;tentativa<80 && !pronto;tentativa++) {
      for (unsigned i=5;i>0;i--) {
        unsigned p=br_verde_sorteio(&seed)%(i+1),tmp=lugares[p];lugares[p]=lugares[i];lugares[i]=tmp;
      }
      for (unsigned i=0,k=0;i<8;i++) if (cotorneo_seeds[turno][i]>=2) slots[i]=lugares[k++];
      pronto=1;
      for (unsigned i=0;i<24;i+=2) {
        unsigned a=cotorneo_sede(ranks[slots[cotorneo_grade_base[turno][i][1]]].club);
        unsigned b=cotorneo_sede(ranks[slots[cotorneo_grade_base[turno][i+1][1]]].club);
        if (a && a==b) pronto=0;
      }
    }
    if (!pronto) return 0;
  }
  for (unsigned i=0;i<8;i++) campo[i]=ranks[slots[i]].club;
  return 1;
}

static int cotorneo_grade(unsigned turno,const uint32_t* campo)
{
  uint32_t v[76]={cotorneo_grupos[turno],8|BRGRID_RETURN,6,24};
  for (unsigned i=0;i<24;i++) {
    v[4+3*i]=cotorneo_grade_base[turno][i][0];
    v[5+3*i]=campo[cotorneo_grade_base[turno][i][1]]>>14;
    v[6+3*i]=campo[cotorneo_grade_base[turno][i][2]]>>14;
  }
  return fl26_swiss_brgrid(v,76)==24;
}

static int cotorneo_ler(int ano,unsigned turno,const uint32_t* campo,const co_row_t* ranks,co_row_t* linhas,int completo)
{
  uint32_t n;const unsigned char* ms=br_matches(&n);
  uint8_t pares[8]={0};unsigned jogos=0;
  for (unsigned i=0;i<8;i++) linhas[i]=(co_row_t){.club=campo[i]};
  for (uint32_t i=0;ms && i<n;i++) {
    const unsigned char* m=ms+(size_t)i*MATCH_STRIDE;
    if (*(const uint16_t*)m==0xffff || *(const uint16_t*)(m+4)!=cotorneo_grupos[turno] ||
        *(const uint16_t*)(m+8)!=ano) continue;
    unsigned h=0,v=0;
    while (h<8 && (campo[h]>>14)!=(*(const uint32_t*)(m+0x14)>>14)) h++;
    while (v<8 && (campo[v]>>14)!=(*(const uint32_t*)(m+0x18)>>14)) v++;
    if (h==8 || v==8 || h==v || h/4!=v/4 || pares[h]&(1u<<v)) return 0;
    pares[h]|=1u<<v;
    if (!(m[7]&0x40)) continue;
    co_add(linhas+h,m[0x1c],m[0x1f],0);co_add(linhas+v,m[0x1f],m[0x1c],1);jogos++;
  }
  if (completo && jogos!=24) return 0;
  for (unsigned i=0;i<8;i++) {
    unsigned p=0;while (p<8 && ranks[p].club>>14!=linhas[i].club>>14) p++;
    if (p==8) return 0;
    linhas[i].head=p<2;linhas[i].last=8-p;
  }
  qsort(linhas,4,sizeof *linhas,co_cmp);qsort(linhas+4,4,sizeof *linhas,co_cmp);
  return 1;
}

static int cotorneo_posto(const co_row_t* t,uint32_t club)
{
  int i=0;while (i<16 && (t[i].club>>14)!=(club>>14)) i++;
  return i;
}

static uint32_t cotorneo_fora(const co_row_t* t,uint32_t c1,uint32_t c2)
{
  for (unsigned i=0;i<16;i++)
    if ((t[i].club>>14)!=(c1>>14) && (t[i].club>>14)!=(c2>>14)) return t[i].club;
  return 0;
}

static void cotorneo_mando(const co_row_t* t,uint32_t par[2])
{
  if (cotorneo_posto(t,par[0])<cotorneo_posto(t,par[1])) {
    uint32_t tmp=par[0];par[0]=par[1];par[1]=tmp;
  }
}

static unsigned cotorneo_acumular(co_row_t* t,int ano,uint16_t reg,unsigned kind)
{
  uint32_t n;unsigned jogos=0;
  const unsigned char* ms=br_matches(&n);
  for(uint32_t i=0;ms && i<n;i++) {
    const unsigned char* m=ms+(size_t)i*MATCH_STRIDE;
    if (*(const uint16_t*)m==0xffff || *(const uint16_t*)(m+4)!=reg ||
        *(const uint16_t*)(m+8)!=ano || (kind?m[6]!=kind:m[6]>=BR_KIND_KO) || !(m[7]&0x40)) continue;
    int h=cotorneo_posto(t,*(const uint32_t*)(m+0x14)),v=cotorneo_posto(t,*(const uint32_t*)(m+0x18));
    if (h==16 || v==16 || h==v) continue;
    co_add(t+h,m[0x1c],m[0x1f],0);co_add(t+v,m[0x1f],m[0x1c],1);jogos++;
  }
  return jogos;
}

static int cotorneo_tramos(int ano,int hoje,co_row_t regulares[2][16],uint32_t* campeoes)
{
  int completos=1;
  for (unsigned fase=0;fase<2;fase++) {
    const uint16_t rid=cotorneo_grupos[fase];
    unsigned inicio=cotorneo_janelas[fase][0],fim=cotorneo_janelas[fase][1];
    uint32_t campo[8];co_row_t g[8];
    if (!cotorneo_regular(ano,fase,regulares[fase]) || !cotorneo_campos(ano,fase,regulares[fase],campo)) {
      completos=0;continue;
    }
    if (hoje>=(int)inicio-4 && hoje<=(int)fim-8 && !br_reg_matches(rid,ano,NULL) && cotorneo_grade(fase,campo))
      cotorneo_listar(rid,campo);
    if (!cotorneo_ler(ano,fase,campo,regulares[fase],g,1)) {
      completos=0;continue;
    }
    uint32_t par[]={g[0].club,g[4].club};
    co_row_t a=g[0],b=g[4];a.head=b.head=0;
    a.points+=regulares[fase][cotorneo_posto(regulares[fase],a.club)].points;
    b.points+=regulares[fase][cotorneo_posto(regulares[fase],b.club)].points;
    if (co_cmp(&a,&b)<0) {uint32_t tmp=par[0];par[0]=par[1];par[1]=tmp;}
    chcup_agendar(COTORNEO_KO,50+fase,ano,hoje,par,1,cotorneo_finais+fase,fim,fim+10);
    if (!chcup_edicao(COTORNEO_KO,50+fase,ano,1,1,campeoes+fase,NULL)) completos=0;
  }
  return completos;
}

static int cotorneo_acessos(int ano,int hoje,co_row_t* a,uint32_t c1,uint32_t c2,uint32_t out[2])
{
  int p=cotorneo_posto(a,c1),q=cotorneo_posto(a,c2);
  uint32_t direto=0,desafiante[2];
  if (p==16 || q==16) return 0;
  if (p==q) {
    direto=c1;desafiante[0]=cotorneo_fora(a,direto,0);desafiante[1]=cotorneo_fora(a,direto,desafiante[0]);
  } else if (p<2 && q<2) {
    out[0]=a[0].club>>14;out[1]=a[1].club>>14;return 1;
  } else if (p<2 || q<2) {
    direto=p<2?c1:c2;desafiante[0]=p<2?c2:c1;desafiante[1]=cotorneo_fora(a,c1,c2);
  } else {
    uint32_t par[]={c1,c2};cotorneo_mando(a,par);
    static const uint16_t datas[][2]={{337,342}};
    chcup_agendar(COTORNEO_KO,52,ano,hoje,par,1,datas,337,349);
    if (!chcup_edicao(COTORNEO_KO,52,ano,1,1,&direto,desafiante)) return 0;
    desafiante[1]=a[0].club;
  }
  cotorneo_mando(a,desafiante);
  const uint16_t datas[][2]={{p!=q && p>=2 && q>=2?349:337,p!=q && p>=2 && q>=2?354:342}};
  chcup_agendar(COTORNEO_KO,54,ano,hoje,desafiante,1,datas,datas[0][0],361);
  uint32_t segundo;
  if (!chcup_edicao(COTORNEO_KO,54,ano,1,1,&segundo,NULL)) return 0;
  out[0]=direto>>14;out[1]=segundo>>14;return out[0]!=out[1];
}

typedef struct {co_row_t hoje;unsigned pts,jogos;} co_prom_t;

static int col_prom_cmp(const void* x,const void* y)
{
  const co_prom_t *a=x,*b=y;
  int c=(int)(b->pts*a->jogos)-(int)(a->pts*b->jogos);
  if (c) return c;
  c=co_cmp(&a->hoje,&b->hoje);
  return c?c:b->hoje.wins-a->hoje.wins;
}

static unsigned col_prom_empacotar(unsigned jogos,unsigned pontos){return (jogos<<7)|pontos;}

static int col_descenso_bancada(int ano,co_prom_t* tabela,const co_ato_t* a,
                               const unsigned char* ms,unsigned cap,uint32_t* out,int hoje)
{
  qsort(tabela,20,sizeof *tabela,col_prom_cmp);
  uint32_t baixa=tabela[18].hoje.club>>14;
  if (!col_prom_cmp(tabela+17,tabela+18) &&
      (!col_prom_cmp(tabela+16,tabela+17) || !col_prom_cmp(tabela+18,tabela+19) ||
       !co_ato_cobre(a,tabela[17].hoje.club>>14,baixa))) {

    desempate_sorteio(tabela,20,sizeof *tabela,col_prom_cmp,ano);
    baixa=tabela[18].hoje.club>>14;
  } else if (!col_prom_cmp(tabela+17,tabela+18)) {
    uint32_t salvo=tabela[17].hoje.club>>14;
    unsigned winner=co_jogo_desempate(a,COL_PROMEDIO,ano,salvo,baixa,ms,cap);
    if (!winner) {
      co_agendar_desempate(a,hoje,tabela[17].hoje.club,tabela[18].hoje.club);
      return 0;
    }
    if (winner==baixa) baixa=salvo;
  }
  out[0]=tabela[19].hoje.club>>14;out[1]=baixa;
  return 1;
}

static int col_descensos(int ano,uint32_t* out,int hoje)
{
  co_row_t a[20],b[20];co_prom_t tabela[20];
  uint32_t antes[40],agora[40];
  if (!co_table(COL_I,ano,a) || !co_table(COL_II,ano,b)) return 0;
  final_t* f=final_of(COL_PROMEDIO);
  if (f && retained_recent(abs_day(),f->day,150)) {
    final_t* resultado=final_of(COTORNEO_I);
    if (resultado && resultado->n==2) {memcpy(out,resultado->club,2*sizeof *out);return 1;}
  }
  if (ano>2026 && fl26_swiss_kept_table(COL_PROMEDIO,400,antes,40)!=40) return 0;
  for (unsigned i=0;i<20;i++) {
    unsigned j=0;while (j<20 && (a[i].club>>14)!=(b[j].club>>14)) j++;
    if (j==20 || a[i].games!=19 || b[j].games!=19) return 0;
    co_row_t s=a[i],t=b[j];
    s.points+=t.points;s.gf+=t.gf;s.ga+=t.ga;s.away_gf+=t.away_gf;s.away_ga+=t.away_ga;
    s.games+=t.games;s.wins+=t.wins;s.last=0;
    unsigned y1=0,y2=0;
    if (ano==2026) {
      const uint32_t (*hist)[3]=cotorneo_historico;
      unsigned k=0;while (k<20 && hist[k][0]!=(s.club>>14)) k++;
      if (k<20) {y1=hist[k][1];y2=hist[k][2];}
    } else for (unsigned k=0;k<20;k++) if (antes[k]==s.club>>14) {
      y1=antes[20+k]&8191u;y2=antes[20+k]>>13;
      break;
    }
    tabela[i]=(co_prom_t){s,(unsigned)s.points+(y1&127u)+(y2&127u),(unsigned)s.games+(y1>>7)+(y2>>7)};
    agora[i]=s.club>>14;agora[20+i]=col_prom_empacotar(s.games,s.points)|(y1<<13);
  }
  uint32_t cap=0;
  const co_ato_t* ato=co_ato_para(COL_PROMEDIO,ano);
    const unsigned char* ms=ato?br_matches(&cap):NULL;
  if (!col_descenso_bancada(ano,tabela,ato,ms,cap,out,hoje)) return 0;
  chsc_reter(COTORNEO_I,out,2);
  chsc_reter(COL_PROMEDIO,agora,40);
  return 1;
}

static void cotorneo_tick(int ano,int hoje)
{
  if (ano<2026 || hoje<108 || !cotorneo_ativo()) return;
  uint32_t campeoes[2],acessos[2],baixas[2];
  if (hoje>308) col_descensos(ano,baixas,hoje);
  co_row_t regulares[2][16];
  if (!cotorneo_tramos(ano,hoje,regulares,campeoes)) return;
  co_row_t* tabela=regulares[0];
  for (unsigned i=0;i<16;i++) {
    const co_row_t* b=regulares[1]+cotorneo_posto(regulares[1],tabela[i].club);
    if (b==regulares[1]+16) return;
    tabela[i].points+=b->points;tabela[i].gf+=b->gf;tabela[i].ga+=b->ga;
    tabela[i].away_gf+=b->away_gf;tabela[i].away_ga+=b->away_ga;tabela[i].games+=b->games;
  }
  for (unsigned i=0;i<2;i++)
    if (cotorneo_acumular(tabela,ano,cotorneo_grupos[i],0)!=24 ||
        cotorneo_acumular(tabela,ano,COTORNEO_KO,50+i)!=2) return;
  qsort(tabela,16,sizeof *tabela,co_cmp);
  if (cotorneo_acessos(ano,hoje,tabela,campeoes[0],campeoes[1],acessos)) chsc_reter(COTORNEO_KO,acessos,2);
}

__declspec(dllexport) int fl26_swiss_col_virada(int ano,uint32_t* out,int cap)
{
  if (!cotorneo_ativo()) return -1;
  int atual=orc_cal_year();
  if (!out || cap<4 || (atual!=ano+1 && (atual!=ano || today()<334))) return 0;
  return fl26_swiss_kept_table(COTORNEO_I,120,out,2)==2 &&
         fl26_swiss_kept_table(COTORNEO_KO,120,out+2,2)==2?4:0;
}
