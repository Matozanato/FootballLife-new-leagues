#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
static uint32_t up[16],lo[16],ranks[16];
static unsigned char clubs[40][0x424],blk[32];
static int writes,year,day;
static int readlist(uint16_t,uint32_t*);
static void writelist(uint16_t,uint32_t*,int,uint64_t);
static unsigned char* club_record(unsigned char*,uint64_t);
#include "fl26chain.c"
static int readlist(uint16_t id,uint32_t* v){if(id!=67 && id!=338)return 0;memcpy(v,id==67?up:lo,sizeof up);return 16;}
static void writelist(uint16_t id,uint32_t* v,int n,uint64_t flag){assert(n==16 && flag==1);memcpy(id==67?up:lo,v,sizeof up);writes++;}
static unsigned char* club_record(unsigned char* b,uint64_t h){assert(b==blk);return (h>>14)<40?clubs[h>>14]:NULL;}
static void init(unsigned x,unsigned y){
    memset(clubs,0,sizeof clubs);writes=0;
    for(unsigned i=0;i<16;i++){
        ranks[i]=(i+1)<<14;
        up[i]=(17+i)<<14;lo[i]=ranks[i];
    }
    for(unsigned j=0;j<2;j++){unsigned k=(j?y:x)-1;uint32_t c=lo[k];lo[k]=up[14+j];up[14+j]=c;}
    for(unsigned j=0;j<16;j++){
        lay_set_slot(clubs[up[j]>>14],23);lay_set_slot(clubs[lo[j]>>14],112);
    }
    int kl=gl_find(338),ku=gl_find(67);assert(kl>=0&&ku>=0);
    memcpy(g_gl[kl].stand,ranks,sizeof ranks);g_gl[kl].nstand=16;
    g_gl[ku].seen=g_gl[kl].seen=1;g_gl[ku].flag=g_gl[kl].flag=1;
}
static void expect(unsigned x,unsigned y){
    assert(in_list(up,16,x<<14) && in_list(up,16,y<<14));
    for(unsigned j=0;j<16;j++){
        assert(!in_list(lo,16,up[j]) && lay_slot(clubs[up[j]>>14])==23 && lay_slot(clubs[lo[j]>>14])==112);
    }
}
int main(void){
    uint16_t setup[]={720,67,338,338,2,7,338,2,338,3,338,4,338,5,338,6,338,7,338,8};
    assert(fl26_chain_playoffs(setup,sizeof setup/sizeof *setup)==1);
    poff_t* p=g_poff;
    p->w=7<<14;
    init(1,7);poff_post();expect(1,7);assert(!writes);
    init(1,2);poff_post();expect(1,7);assert(writes==2);
    init(2,3);poff_post();expect(1,7);assert(writes==2);
    init(2,3);g_gl[gl_find(67)].seen=0;poff_post();expect(2,3);assert(!writes);
    init(2,3);p->w=0;poff_post();expect(2,3);assert(!writes);
    init(2,3);p->w=18<<14;poff_post();expect(2,3);assert(!writes);
    puts("Chain: 0, 1 e 2 promovidos corrigidos, 32 inscricoes e slots preservados, recusas verificadas.");
    return 0;
}
