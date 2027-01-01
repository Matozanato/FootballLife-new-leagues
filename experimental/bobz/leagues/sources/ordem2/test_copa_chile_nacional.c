#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned char* reg_test(uint16_t);
static unsigned char* round_test(uint16_t,uint32_t);
static unsigned char* match_test(uint16_t);
static unsigned char* matches_test(uint32_t*);
static int schedule_test(uint16_t,uint8_t,uint32_t*,unsigned,int,int);
static int cadastrar(uint16_t,uint8_t,uint32_t*,unsigned,const uint16_t[][2]);
static void lista(uint16_t,const uint32_t*,unsigned);
static void grupo(uint16_t,const uint32_t*);
static int year_test=2026,day_test;
static unsigned char* block_test;
static unsigned qtd,dates[127];
#include "fl26swiss.c"

typedef struct {unsigned rid,kind,rodada,d,a,b,x,y,p1,p2,usado;} partida;
static partida jogos[125];
static const uint16_t RIDS[]={67,338,68,1092,2116,3140,4164,5188};
static const uint16_t KO[]={68,3140,4164,5188,68,68};
static const uint8_t KINDS[]={50,51,51,51,52,54};
static unsigned char regs[8][0x314],rondas[6][0x210],pool[127][MATCH_STRIDE];

static unsigned ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static unsigned char* reg_test(uint16_t r)
{
  for (unsigned i=0;i<8;i++) if (RIDS[i]==r) return regs[i];
  return NULL;
}
static unsigned char* round_test(uint16_t r,uint32_t k)
{
  for (unsigned i=0;i<6;i++) if (KO[i]==r && KINDS[i]==k) return rondas[i];
  return NULL;
}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?pool[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return pool[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* f,unsigned n,int a,int b)
{
  (void)r;(void)k;(void)f;(void)n;(void)a;(void)b;abort();
}
static void lista(uint16_t rid,const uint32_t* times,unsigned n)
{
  unsigned char* r=reg_test(rid);assert(r && n<=16);
  *(uint32_t*)(r+0x308)=n<<16;
  memcpy(rec_clubs(r),times,n*sizeof *times);
}
static unsigned jogar(unsigned rid,unsigned k,unsigned d,uint32_t a,uint32_t b,unsigned r)
{
  unsigned j=0;
  while (j<125 && (jogos[j].rid!=rid || jogos[j].kind!=k || jogos[j].a!=a>>14 || jogos[j].b!=b>>14)) j++;
  if (j==125) fprintf(stderr,"RID %u, fase %u, confronto %u-%u ausente\n",rid,k,a>>14,b>>14);
  assert(j<125);
  partida* m=jogos+j;
  if (d!=m->d && k) fprintf(stderr,"RID %u, fase %u, %u-%u: dia %u em vez de %u\n",rid,k,m->a,m->b,d,m->d);
  assert(!m->usado++ && (k?d==m->d:r==m->rodada));
  unsigned id=++qtd;
  assert(id<127);
  unsigned char* row=pool[id];
  *(uint16_t*)row=id;*(uint16_t*)(row+4)=rid;row[6]=k;*(uint16_t*)(row+8)=year_test;
  unsigned mes=11;while(m->d<MONTH0[mes])--mes;
  row[10]=mes+1;row[11]=m->d-MONTH0[mes]+1;
  *(uint32_t*)(row+0x14)=a;*(uint32_t*)(row+0x18)=b;dates[id]=m->d;
  row[0x1c]=m->x;row[0x1f]=m->y;row[0x1e]=m->p1;row[0x21]=m->p2;
  return id;
}
static int cadastrar(uint16_t rid,uint8_t kind,uint32_t* times,unsigned n,const uint16_t d[][2])
{
  unsigned char* r=round_test(rid,kind);assert(r && !ko_slots(r) && n && !(n%2) && d);
  *(uint16_t*)r=rid;r[0x204]=n/2;
  if (rid==5188) {
    uint32_t w;
    assert(day_test<279 && !chcup_vaga(0,year_test,&w));
  }
  for (unsigned i=0;i<n/2;i++) {
    uint32_t* s=ko_slot(r,i);s[0]=times[2*i];s[1]=times[2*i+1];s[3]=i<<22;
    uint16_t* ids=(uint16_t*)(s+2);
    ids[0]=jogar(rid,kind,d[i][0],s[0],s[1],0);
    ids[1]=d[i][1]?jogar(rid,kind,d[i][1],s[1],s[0],0):0xffff;
  }
  return 1;
}
static void grupo(uint16_t rid,const uint32_t* times)
{
  uint32_t reordenados[16];memcpy(reordenados,times,sizeof reordenados);
  reordenados[0]=times[4];reordenados[4]=times[0];
  lista(rid,reordenados,16);
  const brgrid_t* grade=NULL;
  for (int i=0;i<brgrid_count;i++) if (brgrid[i].reg==rid) grade=brgrid+i;
  assert(grade && grade->count==48);
  for (unsigned i=0;i<48;i++) {
    const brgrid_pair_t* p=grade->pairs+i;
    jogar(rid,0,0,grade->ids[p->home]<<14,grade->ids[p->away]<<14,1+p->md);
  }
}
int main(void)
{
  year_test=ler();unsigned esperado=ler(),vice=ler();
  uint32_t a[16],b[16],cabecas[16];
  for (unsigned i=0;i<16;i++) {a[i]=ler()<<14;b[i]=ler()<<14;cabecas[i]=ler();}
  for (unsigned i=0;i<125;i++) {
    partida* j=jogos+i;
    j->rid=ler();j->kind=ler();j->rodada=ler();j->d=ler();j->a=ler();j->b=ler();
    j->x=ler();j->y=ler();j->p1=ler();j->p2=ler();
  }
  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);g_base=1;g_tramp_setcl=(unsigned char*)1;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  *(uint32_t*)(regs[4]+0x80)=56;
  lista(67,a,16);lista(338,b,16);
  unsigned verificou=0;
  for (day_test=26;day_test<365;day_test++) {
    for (unsigned i=1;i<=qtd;i++) if (dates[i]<=(unsigned)day_test) pool[i][7]|=0x40;
    chcup_tick(year_test,day_test);
    unsigned n=qtd;
    chcup_tick(year_test,day_test);
    assert(qtd==n);
    if (day_test==90) {
      int n1=br_reg_matches(1092,year_test,NULL),n2=br_reg_matches(2116,year_test,NULL);
      if (n1!=48 || n2!=48 || !chcup_ve_tabelas())
        fprintf(stderr,"%d: zonas %d/%d, registros %u/%u, grades %d\n",year_test,n1,n2,
                rec_count(reg_test(1092)),rec_count(reg_test(2116)),brgrid_count);
      assert(br_comp_groups(56)==&chcup_menu && br_make_group_view(&chcup_menu));
      for (unsigned g=0;g<8;g++) assert(br_group_rows[g][0].played==2);
    }
    if (day_test==242) {
      uint32_t vagas[16];assert(chcup_tabelas(year_test,vagas));
      for (unsigned k=0;k<16;k++) assert(vagas[k]>>14==cabecas[k]);
      assert(br_comp_groups(56)==&chcup_menu && br_make_group_view(&chcup_menu));
      for (unsigned g=0;g<8;g++) assert(br_group_rows[g][0].club>>14==cabecas[2*g]);
      verificou++;
    }
  }
  if (qtd!=125) fprintf(stderr,"%d: %u jogos\n",year_test,qtd);
  assert(qtd==125 && verificou==1);
  for (unsigned i=0;i<125;i++) assert(jogos[i].usado==1);
  uint16_t regs_menu[6];uint8_t kinds[6],rodadas[6];
  int cp=br_cp_of(68);
  assert(br_cp_reg(cp)==68 && br_cp_entries(cp,regs_menu,kinds,rodadas,6)==6);
  for (unsigned i=0;i<6;i++) assert(regs_menu[i]==KO[i] && kinds[i]==KINDS[i] && rodadas[i]==i);
  uint32_t fim[2];assert(fl26_swiss_chcup_fechamento(year_test,fim,2)==2 && fim[0]==esperado && fim[1]==vice);
  assert(winner_now(68)>>14==esperado);
  qtd=0;int anterior=year_test++;day_test=13;*(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  assert(fl26_swiss_chcup_fechamento(anterior,fim,2)==2 && fim[0]==esperado && fim[1]==vice);
  assert(fl26_swiss_kept_winner(68,90)>>14==esperado);
  printf("Copa Chile %d: 125 jogos, 8 tabelas, 6 páginas de chaves e campeão %u em janeiro\n",anterior,esperado);
  free(block_test);return 0;
}
