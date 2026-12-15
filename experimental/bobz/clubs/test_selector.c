/* Build twice against the generated sources in your private directory. */
#undef NDEBUG
#include <assert.h>
#ifdef NDEBUG
#error Tests require assertions
#endif
#ifdef TEST_CLUBS
#include "fl26clubs.c"
int main(void){
    uint32_t divisions[]={81,701,123,702,82,703,512,704};
    assert(fl26_clubs_divisions(divisions,4)==2);
    assert(g_dv_slot[1]==82 && g_dv_key[1]==703);
    uint32_t ids[]={91001,91002,91003};
    assert(fl26_clubs_field(701,2042,ids,3)==3);
    assert(fl26_clubs_field(701,2043,ids+1,2)==2);
    assert(g_fd_used==3 && g_fd_ids[g_fd_off[701]]==91002);
    assert(fl26_clubs_field(4096,2042,ids,3)==-1);
    assert(fl26_clubs_field(701,2043,NULL,0)==0 && g_fd_count==0);
    uint32_t tiers[]={91001,3,91002,4,91001,5,91003,10};
    assert(fl26_clubs_ftier(tiers,4)==2 && g_lref[91001]==5);
    puts("Division, field and tier tests passed");
    return 0;
}
#else
#include "fl26confgroups.c"
int main(void){
    fl26_confgroups_cname(401,"North");
    fl26_confgroups_cname_lang("spa",401,"Norte");
    fl26_confgroups_cname_lang("invalid",401,"Rejected");
    assert(g_nv==1 && strcmp(g_vname[0][401],"Norte")==0);
    assert(strcmp(cname(401),"North")==0);
    uint32_t ids[]={91001,91002,91003};
    fl26_confgroups_raeview(81,ids,3,"North Premier");
    ids[1]=91004;
    fl26_confgroups_raeview(1024,ids,3,"Invalid");
    assert(g_nview==1 && g_view[0].t[1]==91002 && g_view[0].n==3);
    assert(HeapFree(GetProcessHeap(),0,g_view[0].t));
    puts("Country label, language and career selector tests passed");
    return 0;
}
#endif
