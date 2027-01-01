#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
static unsigned char* partida(void*,uint64_t);
static void rebuild_test(void);
#include "fl26swiss.c"

static unsigned char games[14][MATCH_STRIDE], *calendario;
static unsigned moves, rebuilds;
static unsigned char* partida(void* blk,uint64_t id)
{
    assert(blk==calendario);
    return id>=1 && id<=14?games[id-1]:NULL;
}
static void rebuild_test(void) { rebuilds++; }

static void set_date(unsigned char* m,unsigned day)
{
    unsigned month=0;
    while(month<11 && day>=(unsigned)MONTH0[month+1]) month++;
    m[10]=(uint8_t)(month+1);
    m[11]=(uint8_t)(day-MONTH0[month]+1);
}

static char inserir(void* ctx,uint64_t day,uint64_t id)
{
    (void)ctx;
    uint16_t* n;
    uint32_t* v=br_day_matches(calendario,(int)day,&n);
    assert(*n<CAL_IDCAP && v[*n]==0xffff);
    v[(*n)++]=(uint32_t)id;
    set_date(partida(calendario,id),(unsigned)day);
    moves++;
    return 1;
}

int main(void)
{
    g_live_stride=0x100;
    g_live_count=0x80;
    g_live_id_width=4;
    g_live_id_cap=32;
    g_live_day=365*g_live_stride;
    g_live_user=g_live_day+32;
    calendario=calloc(1,g_live_user+16);
    assert(calendario);
    *(uint16_t*)(calendario+TODAY_OFF+8)=2026;
    *(uint32_t*)(calendario+USER_CLUB_OFF)=73427u<<14;
    brcup.first_season=2026;
    br_native_scheduler=(unsigned char*)inserir;
    for(int d=0;d<365;d++) {
        uint16_t* n;
        uint32_t* v=br_day_matches(calendario,d,&n);
        for(unsigned i=0;i<CAL_IDCAP;i++) v[i]=0xffff;
    }
    for(unsigned i=0;i<14;i++) {
        unsigned rid,d,h,a;
        assert(scanf("%u%u%u%u",&rid,&d,&h,&a)==4);
        unsigned char* m=games[i];
        *(uint32_t*)m=i+1;
        *(uint16_t*)(m+4)=(uint16_t)rid;
        m[7]=0x20;
        *(uint16_t*)(m+8)=2026;
        *(uint32_t*)(m+0x14)=h<<14;
        *(uint32_t*)(m+0x18)=a<<14;
        inserir(NULL,d,i+1);
    }
    moves=0;
    br_calendar_dirty=1;
    br_reconcile_rest(calendario);
    assert(moves==7 && rebuilds==1);
    unsigned total=0, seen=0;
    int last=-2;
    for(int d=0;d<365;d++) {
        uint16_t* n;
        uint32_t* v=br_day_matches(calendario,d,&n);
        for(unsigned i=0;i<*n;i++) {
            assert(v[i]>=1 && v[i]<=14 && !(seen&(1u<<v[i])));
            assert(br_booked_day(partida(calendario,v[i]),2026)==d);
            assert(d-last>=BR_MIN_MATCH_GAP);
            last=d;
            seen|=1u<<v[i];
            total++;
        }
    }
    assert(total==14);
    br_calendar_dirty=1;
    br_reconcile_rest(calendario);
    assert(moves==7 && rebuilds==1);
    free(calendario);
    puts("Joinville: 7 conflitos, 14 partidas preservadas, intervalo retomado e segunda passagem inalterada.");
    return 0;
}
