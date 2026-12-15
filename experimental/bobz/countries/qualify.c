#include <stdint.h>
#include <string.h>
#include <stdio.h>
#include <assert.h>
#ifndef _WIN32
#define __declspec(x)
#endif
#include "brasil_qualificacao.h"

int main(void) {
    uint32_t v[256], out[96];
    unsigned n=0;
    v[n++]=2; v[n++]=1000; v[n++]=3000; /* already in higher tiers */
    v[n++]=2; v[n++]=901; v[n++]=902;
    for (unsigned s=0; s<27; ++s) {
        unsigned q=s<10 ? 3 : 2;
        v[n++]=q;
        v[n++]=q+1;
        for (unsigned i=0; i<=q; ++i) v[n++]=1000+10*s+i;
    }
    for (unsigned i=0; i<32; ++i) v[n++]=3000+i;
    /* The last-32 input must overlap an existing berth or exclusion
       twice, otherwise 2 + 64 + 31 would exceed 96. */
    v[n-1]=1001;
    v[n++]=2; v[n++]=5000; v[n++]=5001;
    assert(fl26_join_brd_qualify(v,n,out,96)==96);
    assert(out[0]==901 && out[2]==1001 && out[4]==1003 && out[95]==3030);
    assert(br_ids_valid(out,96));
    assert(!fl26_join_brd_qualify(v,n,out,95));
    assert(!fl26_join_brd_qualify(v,n-1,out,96));
    v[n-4]=3031;
    assert(!fl26_join_brd_qualify(v,n,out,96));
    uint32_t move[]={3,3,1,1,3,101,102,103,201,202,203,103,201};
    uint32_t next[]={3,3,101,102,201,202,203,103};
    assert(fl26_join_brstate_move(move,13,out,96)==8);
    assert(!memcmp(next,out,sizeof next));
    puts("96 qualified, 3 invalid requests rejected, both divisions updated");
    return 0;
}
