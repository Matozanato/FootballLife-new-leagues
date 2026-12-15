#include "loading.h"
#include <assert.h>
#include <stdio.h>

typedef struct {uint32_t *key; uint64_t pad;} row_t;
int main(void) {
    row_t rows[64];
    uint32_t keys[64];
    assert(sizeof(row_t) == 16);
    for (unsigned i=0; i<64; i++) {
        keys[i] = i/2;
        rows[i].key = keys+i;
    }
    uint8_t *start=(uint8_t*)rows, *end=start+sizeof(rows);
    assert(tactics_sorted(start,end));
    for (unsigned key=0; key<34; key++) {
        unsigned i=0;
        while(i<64 && keys[i]<key) i++;
        assert(tactics_lower_bound(start,end,key)==start+16*i);
    }
    keys[24]=100;
    assert(!tactics_sorted(start,end));
    assert(tactics_lower_bound(start,start+16,1)==start);

    uint64_t a = (8ULL<<32)|1, b = a+1, c = a|(3ULL<<16);
    uint64_t vec[] = {a, a, 0, a, a};
    assert(plb_add(a) && plb_add(c) && plb_add(9));
    assert(plb_query(a)==20 && plb_query(b)==0 && plb_query(0)==10);
    plb_reset();
    assert(plb_query(a)==0 && plb_query(0)==0);
    assert(ml_in_club_vec(vec,vec+5,c,1));
    assert(ml_in_club_vec(vec,vec+5,7,1));
    assert(!ml_in_club_vec(vec,vec+5,b,1));
    vec[1]=b;
    assert(ml_in_club_vec(vec,vec+5,b,2));
    assert(g_stat_mlc_rebuilds==2);
    assert(dup_insert(0,0) && dup_insert(42,7) && dup_insert(42,7));
    assert(dup_contains(0,0) && dup_contains(42,7));
    assert(!dup_contains(42,8) && !dup_contains(43,7));
    loading_reset();
    assert(!dup_contains(42,7));
    puts("LoadingFix ordering, bonus, membership and duplicate tests passed");
    return 0;
}
