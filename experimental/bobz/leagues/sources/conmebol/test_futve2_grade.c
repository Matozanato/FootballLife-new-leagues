/* Four group meetings and the fourteen forfeits for the 2026 Liga FUTVE 2. */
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
static cell_t matches[4][20][20];
static cell_t* cell_at(void* c,unsigned leg,unsigned a,unsigned b) {
    (void)c;return leg<4 && a<20 && b<20 ? &matches[leg][a][b] : NULL;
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
int main(void){
    unsigned v[772];
    for(unsigned j=0;j<772;j++)v[j]=input();
    assert(fl26_swiss_brgrid(v,772)==256);
    for(unsigned year=2026;year<=2028;year++){
        unsigned n=17,placed[17];
        uint32_t clubs[18];
        for(unsigned i=0;i<n;i++){
            unsigned id=brgrid[0].ids[i];
            placed[i]=(i+year)%n;
            if(year==2028 && id==73620)id=73602;
            clubs[placed[i]]=id<<14;
        }
        clubs[17]=UINT32_MAX;
        unsigned char* h=(unsigned char*)clubs;fixture_t f={{h,h+72,h+72},18,4,0};
        brgrid_edition=year;
        g_base=(uintptr_t)init;
        assert(brgrid_write(&f,346)==1 && f.days==36 && f.clubs.e-f.clubs.b==68);
        unsigned count=0;
        for(unsigned t=0;t<4;t++)for(unsigned a=0;a<n;a++)for(unsigned b=0;b<n;b++)
            if(matches[t][a][b].side==0) count++;
        assert(count==(year==2026?242u:256u));
        unsigned visits[17][17]={{0}};
        for(unsigned k=0;k<256;k++){
            unsigned a=0,b=0;
            while(a<n && brgrid[0].ids[a]!=v[5+3*k])a++;
            while(b<n && brgrid[0].ids[b]!=v[6+3*k])b++;
            assert(a<n && b<n);
            unsigned t=visits[a][b]++;
            visits[b][a]++;
            const cell_t* home=&matches[t][placed[a]][placed[b]];
            const cell_t* away=&matches[t][placed[b]][placed[a]];
            if(year==2026 && t>=2 && (v[5+3*k]==73623 || v[6+3*k]==73623)){
                assert(home->side==UINT32_MAX && away->side==UINT32_MAX);
            } else assert(home->md+1==v[4+3*k] && away->md==home->md && home->side==0 && away->side==1);
        }
        f.legs=2;assert(brgrid_write(&f,346)==0);
    }
    v[0]=345;assert(!fl26_swiss_brgrid(v,772));
    v[0]=346;v[1]^=BRGRID_FOUR;assert(!fl26_swiss_brgrid(v,772));
    puts("FUTVE 2: 242, 256 e 256 jogos; 14 W.O., folga, mandos, 4 turnos e troca de equipe.");
}
