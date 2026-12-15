/* Synthetic host for the original route functions. Keep assertions enabled. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#ifndef _WIN32
#define __declspec(x)
#endif
#define logf(...) ((void)0)
#define FE_LIBGROUP 792
#define CONT_MAX 48
#define CONT_KEEP 1
#define FINAL_MAX 8
enum { LIB, SUDA, AFCL };
typedef struct {uint32_t club;} br_row_t;
typedef struct {unsigned comp, reg, rank, alt;} access_t;
static access_t g_access[]={{LIB,701,0,702},{SUDA,702,1,0}};
static unsigned g_naccess=2,g_ncont[3];
static uint32_t g_cont[3][CONT_MAX];
static access_t g_chow[3][CONT_MAX];
static int year=2042;
static int orc_cal_year(void){return year;}
static uint32_t key(uint32_t id){return (id<<14)|(id&16383);}
static int same_club(uint32_t a,uint32_t b){return (a>>14)==(b>>14);}
static int club_find(const uint32_t *v,unsigned n,uint32_t id){
    for(unsigned i=0;i<n;i++) if(same_club(v[i],id))return (int)i;
    return -1;
}
static int has_club(const uint32_t *v,unsigned n,uint32_t id){return club_find(v,n,id)>=0;}
static unsigned char *team_array(uint32_t *n){*n=0;return NULL;}
static uint32_t team_at(unsigned char *p,unsigned i){(void)p;(void)i;return 0;}
static uint32_t full_club(uint32_t id){return key(id);}
static uint32_t canon_club(uint32_t c){return c;}
static void lib9_titleholders(uint32_t *h){h[0]=key(101);h[1]=key(109);}
static uint32_t cup_winner(unsigned reg){assert(reg==701);return key(101);}
static uint32_t access_club_kept(unsigned reg,int pos,int *ft,int mode){
    assert(reg==702 && mode==CONT_KEEP); *ft=1;
    return pos<=4 ? key(100+pos) : 0;
}
#include "routes.h"

int main(void){
    uint32_t line[]={2042,792,1001,0,1003,0};
    assert(fl26_swiss_first_entry(line,6)==2);
    line[4]=1001;
    assert(fl26_swiss_first_entry(line,6)==-1);
    assert(fe_club(792,0)==key(1001) && !fe_club(792,1));
    cont_build();
    assert(g_ncont[LIB]==2 && g_cont[LIB][1]==key(1003));
    ++year;
    assert(!fe_club(792,0));
    cont_build();
    assert(g_ncont[LIB]==1 && g_cont[LIB][0]==key(102));
    assert(g_ncont[SUDA]==1 && g_cont[SUDA][0]==key(103));
    br_row_t table[8];
    for(unsigned i=0;i<8;i++) table[i].club=key(101+i);
    pe1_chave p;
    assert(pe1_plano(table,key(105),key(106),&p) && p.n==2);
    assert(p.semis[0]==key(106) && p.semis[1]==key(101));
    assert(!pe1_plano(table,key(102),key(102),&p));
    uint32_t elite[30]={key(101),key(102)}, lower[2][18]={{key(201)},{key(202)}};
    uint32_t ids[]={201,202,101,102}, moved[4];
    unsigned zones[2];
    assert(lpf_trocar(elite,lower,ids+2,ids,moved,zones)==2);
    assert(zones[1]==1 && lower[1][0]==key(102));
    uint32_t b[12]={key(101),key(102)}, feeders[2][24]={{key(201)},{key(202)}};
    assert(asc_ec_trocar(b,feeders,ids,moved)==2 && b[1]==key(202));
    uint32_t metro[16]={key(101),key(102)}, c[8]={key(201),key(202)};
    assert(apf_bc_trocar(metro,16,c,8,ids,moved)==2 && c[0]==key(101));
    puts("Opening override, continental fallback, Peru bracket and three exchanges passed");
}
