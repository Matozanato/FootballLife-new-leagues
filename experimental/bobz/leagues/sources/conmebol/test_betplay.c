/* Bracket-independent replay of the three Colombian fixture grids. */
#include <assert.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
typedef struct { unsigned char *b,*e,*c; } vec_t;
typedef struct { uint32_t md,side; } cell_t;
typedef struct { vec_t clubs;uint32_t padded,legs,days; } fixture_t;
#define OFF_CLUBS offsetof(fixture_t,clubs)
#define OFF_PADDED offsetof(fixture_t,padded)
#define OFF_LEGS offsetof(fixture_t,legs)
#define OFF_MATCHDAYS offsetof(fixture_t,days)
static cell_t matches[2][20][20];
static cell_t* cell_at(void* c,unsigned leg,unsigned a,unsigned b) {
    (void)c;return leg<2 && a<20 && b<20 ? &matches[leg][a][b] : NULL;
}
static void init(void* c){(void)c;memset(matches,0xff,sizeof matches);}
typedef void (*grid_fn)(void*);
#define GRID_RVA 0
static uintptr_t g_base;
#define br_managed_field(...) ((void)0)
#define brreg_defer_grid(reg) 0
#define logf(...) ((void)0)
#include "brasil_grid.h"

static unsigned input(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
int main(int argc,char** argv){
    g_base=(uintptr_t)init;
    unsigned plans=argc==2 && !strcmp(argv[1],"4")?4:3;
    for(unsigned r=0;r<plans;r++){
        unsigned len=input(),v[724];assert(len<=724);for(unsigned k=0;k<len;k++)v[k]=input();
        unsigned n=v[1]&255,legs=(v[1]&BRGRID_RETURN)?2:1;
        assert(fl26_swiss_brgrid(v,len)==v[3]);
        for(unsigned year=2026;year<=2028;year++){
            uint32_t clubs[20];unsigned orders[20];
            for(unsigned k=0;k<n;k++){
                unsigned id=brgrid[r].ids[k];
                if(year>2026 && k==0 && (v[1]&BRGRID_REPLACE))id=84000+year;
                unsigned pos=(k+year)%n;orders[k]=pos;clubs[pos]=id<<14;
            }
            unsigned char* h=(unsigned char*)clubs;fixture_t f={{h,h+n*4,h+n*4},n,legs,0};
            assert(brgrid_write(&f,v[0])==1 && f.days==v[2]);
            unsigned total=0;
            for(unsigned turn=0;turn<legs;turn++)for(unsigned i=0;i<n;i++)for(unsigned j=0;j<n;j++)
                if(matches[turn][i][j].side==0)total++;
            assert(total==v[3]);
            for(unsigned k=0;k<v[3];k++){
                unsigned a=0,b=0;while(a<n && brgrid[r].ids[a]!=v[5+3*k])a++;while(b<n && brgrid[r].ids[b]!=v[6+3*k])b++;
                assert(a<n && b<n);
                unsigned turn=0;
                for(unsigned p=0;p<k;p++)
                    if(v[5+3*p]==v[6+3*k] && v[6+3*p]==v[5+3*k])turn=1;
                const cell_t *home=&matches[turn][orders[a]][orders[b]],*away=&matches[turn][orders[b]][orders[a]];
                assert(home->side==0 && away->side==1 && home->md+1==v[4+3*k] && home->md==away->md);
            }
        }
    }
    printf("%u partidas por temporada em tres temporadas, mandos, fases e substituicao de clube.\n",plans==4?644:620);
}
