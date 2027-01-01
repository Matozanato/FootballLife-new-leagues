/* Exercita o menu, a lista e a paginação do módulo com filas do editor em memória. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
static unsigned char* reg(uint16_t);
static unsigned char* partidas(uint32_t*);
static int ano,linhas_tela=8;
static void push(void*,const uint16_t*);
static void* celula(unsigned,unsigned,unsigned);
static void iniciar_grade(void);
#ifdef TEST_CHAVES
static unsigned char* trfa_reg_chave(uint16_t);
static unsigned char* trfa_rodada(uint16_t,uint32_t);
static unsigned char* trfa_jogo(uint16_t);
static int trfa_gravar_chave(uint16_t,uint8_t,uint32_t*,unsigned,int,int);
#endif
#include "fl26swiss.c"
static cell_t matriz[2][32][32];
static void* celula(unsigned l,unsigned i,unsigned j) {
  assert(l<2 && i<32 && j<32); return &matriz[l][i][j];
}
static void iniciar_grade(void) {memset(matriz,0xff,sizeof(matriz));}
static unsigned char registros[8][0x314], jogos[900][MATCH_STRIDE], tela[0x200];
static uint32_t total, eids[632][6], times[8][32], ranking[245];
static uint32_t classificados[8][2][16];
static unsigned quantidades[8][2];
typedef struct {uint16_t items[70]; unsigned n;} vet_t;
static void push(void* v,const uint16_t* rid) {
  vet_t* menu=(vet_t*)v;assert(menu->n<70);menu->items[menu->n++]=*rid;
}
static unsigned char* reg(uint16_t id) {
  for (int k=0;k<8;k++) if (trfa_regs[k]==id) return registros[k];
#ifdef TEST_CHAVES
  return trfa_reg_chave(id);
#else
  return NULL;
#endif
}
static unsigned char* partidas(uint32_t* cap) {*cap=total;return jogos[0];}
static unsigned ler(void) {unsigned v;assert(scanf("%u",&v)==1);return v;}
static uint64_t render(void* self) {
  unsigned char* s=self;
  unsigned g=*(uint32_t*)(s+0x90);
  unsigned char* (*pg)[3]=*(unsigned char* (**)[3])(s+0xa0);
  assert(!strcmp(g_gs_name,trfa_zones[g].name) && pg[g][1]-pg[g][0]==40*trfa_zones[g].count);
  return 123;
}
static uint64_t menu_original(ci_vec_t* menu,uint32_t* comp,uint64_t flags) {
  (void)menu;(void)comp;(void)flags;return 51;
}
#ifdef TEST_CHAVES
#include "test_chaves.h"
#endif
int main(void) {
  for(unsigned k=0;k<8;k++) {
    assert(ler()==trfa_regs[k] && ler()==trfa_sizes[k]);
    for(unsigned j=0;j<trfa_sizes[k];j++) times[k][j]=ler();
  }
  for(unsigned i=0;i<632;i++) for(unsigned j=0;j<6;j++) eids[i][j]=ler();
  for(unsigned i=0;i<245;i++) ranking[i]=ler();
  for(unsigned r=0;r<8;r++) for(unsigned f=0;f<2;f++) {
    quantidades[r][f]=ler();
    assert(quantidades[r][f]<=16);
    for(unsigned i=0;i<quantidades[r][f];i++) classificados[r][f][i]=ler();
  }
  for(unsigned k=0;k<8;k++) {
    uint32_t v[4+3*128]={trfa_regs[k],trfa_sizes[k]|0x300|(trfa_sizes[k]%2?0x400:0),6,0};
    for(unsigned i=0;i<632;i++) if(eids[i][0]==k) {
      unsigned t=4+3*v[3]++;
      v[t]=eids[i][3];v[t+1]=times[k][eids[i][1]];v[t+2]=times[k][eids[i][2]];
    }
    assert(fl26_swiss_brgrid(v,4+3*v[3])==(int)v[3]);
  }
  br_native_comp_menu=(unsigned char*)menu_original;
  g_tramp_stand=(unsigned char*)render;
  for(ano=2026;ano<=2028;ano++) {
    total=0;
    for(unsigned k=0;k<8;k++) {
      unsigned char* r=registros[k];*(uint16_t*)r=trfa_regs[k];*(uint32_t*)(r+0x80)=825;
      *(uint32_t*)(r+0x308)=trfa_sizes[k]<<16;
      unsigned n=trfa_sizes[k],handles[33];unsigned char ctx[128]={0};
      for(unsigned j=0;j<n;j++) rec_clubs(r)[j]=handles[j]=times[k][n-1-j]<<14;
      handles[n]=0x3ffffu<<14;
      unsigned char* p=(unsigned char*)handles;
      *(vec_t*)(ctx+OFF_CLUBS)=(vec_t){p,p+4*(n+n%2),p+4*(n+n%2)};
      *(unsigned*)(ctx+OFF_PADDED)=n+n%2;*(unsigned*)(ctx+OFF_LEGS)=2;
      assert(brgrid_write(ctx,trfa_regs[k])==1 && *(unsigned*)(ctx+OFF_MATCHDAYS)==6);
      for(unsigned l=0;l<2;l++) for(unsigned h=0;h<n;h++) for(unsigned v=0;v<n;v++) {
        if(matriz[l][h][v].side!=0) continue;
        assert(h!=v && matriz[l][v][h].side==1 && matriz[l][v][h].md==matriz[l][h][v].md && total<632);
        unsigned f=0;
        if(ano==2026) {
          while(f<632 && !(eids[f][0]==k && eids[f][1]==n-1-h && eids[f][2]==n-1-v &&
                eids[f][3]==matriz[l][h][v].md+1)) f++;
          assert(f<632);
        }
        unsigned i=total++;unsigned char* m=jogos[i];
        *(uint16_t*)m=i;*(uint16_t*)(m+4)=trfa_regs[k];*(uint16_t*)(m+8)=ano;
        *(uint32_t*)(m+0x14)=handles[h];*(uint32_t*)(m+0x18)=handles[v];
        m[7]=0x40;
        m[0x1c]=ano==2026?eids[f][4]:(ano+i)%4;
        m[0x1f]=ano==2026?eids[f][5]:(ano+i/3)%3;
      }
    }
    assert(total==632);
    uint32_t cid=825;ci_item_t it={0};it.cap=15;ci_vec_t menu={&it,&it+1,&it+1};
    assert(br_group_menu(&menu,&cid,0)==51 && it.type==2 && it.en && !strcmp(it.buf,"standings"));
    vet_t lista={0};grplist_handler(&lista,(int*)&cid,2,0);
    assert(lista.n==70 && g_gs_n==70);
    assert(gs_pages((unsigned char*)br_group_view,70,8)==70);
    assert(gs_pages((unsigned char*)br_group_view,70,1)==245);
    unsigned vistas=0;
    for(unsigned z=0;z<70;z++) {
      const trfa_zone_t* grupo=trfa_zones+z;
      assert(lista.items[z]==TRFA_FIRST_REG);
      unsigned char* rec=reg(grupo->reg);
      unsigned k=0;while(trfa_regs[k]!=grupo->reg)k++;
      unsigned slots[32];assert(brgrid_slots(&brgrid[k],rec_clubs(rec),slots));
      uint32_t want[4]={0};for(unsigned j=0;j<grupo->count;j++) want[j]=rec_clubs(rec)[slots[grupo->index[j]]];
      for(unsigned j=0;j<grupo->count;j++) {
        br_screen_row r=br_group_rows[z][j];unsigned k=0;while(k<grupo->count && want[k]!=r.club)k++;
        assert(k<grupo->count && r.played==2*(grupo->count-1) && r.rank==(int)j+1);
        if(ano==2026) assert(r.club>>14==ranking[vistas]);
        want[k]=0;vistas++;
      }
      *(uint32_t*)(tela+0x90)=z;
      *(unsigned char**)(tela+0xa0)=(unsigned char*)br_group_view;
      *(unsigned char**)(tela+0xa8)=(unsigned char*)(br_group_view+70);
      assert(stand_handler(tela)==123);
    }
    assert(vistas==245);
    if(ano==2026) for(unsigned r=0;r<8;r++) for(unsigned f=0;f<2;f++) {
      uint32_t vagas[16];
      assert(fl26_swiss_trfa_classify(2025,r,f+2,vagas,16)==-1);
      int n=fl26_swiss_trfa_classify(2026,r,f+2,vagas,16);
      assert(n==(int)quantidades[r][f]);
      for(int i=0;i<n;i++) {
        unsigned j=0;
        while(j<(unsigned)n && classificados[r][f][j]!=vagas[i])j++;
        assert(j<(unsigned)n);
      }
    }
#ifdef TEST_CHAVES
    if(ano==2026) testar_chaves();
#endif
    /* Quatro vagas mudam nominalmente neste ensaio, inclusive duas no mesmo bloco. */
    unsigned reposicoes[][2]={{0,0},{0,7},{3,6},{7,10}};
    if(ano==2026) {unsigned descenderam[]={77917,77919,77935,77936};
      for(int i=0;i<4;i++)times[reposicoes[i][0]][reposicoes[i][1]]=descenderam[i];
    } else if(ano==2027) {unsigned outros[]={77930,77905,77918,3008};
      for(int i=0;i<4;i++)times[reposicoes[i][0]][reposicoes[i][1]]=outros[i];
    }
  }
  assert(!br_comp_groups(823));
  *(uint32_t*)(registros[1]+0x308)=0;assert(!br_comp_groups(825));
  puts("245 clubes, 632 jogos e 70 zonas no menu de um CID em tres edicoes; 210 paginas renderizadas em bancada.");
  puts("Apurador nativo: 92 vagas na segunda eliminatoria e 42 na terceira, como na publicacao da edicao.");
  return 0;
}
