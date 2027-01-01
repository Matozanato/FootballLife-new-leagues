#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
enum { CAL_MAXCLUBS=48 };
static unsigned registers[64], size[64], games[64], nr, writes, date_year, fail_team;
static uint32_t saved[64][CAL_MAXCLUBS];
static unsigned slot(unsigned rid) {
    for(unsigned i=0;i<nr;i++)if(registers[i]==rid)return i;
    assert(0);return 0;
}
static int cal_list(uint16_t reg,uint32_t* out){
    unsigned i=slot(reg);memcpy(out,saved[i],size[i]*sizeof *out);return size[i];
}
static int league_matches(uint16_t reg){ return games[slot(reg)]; }
static uint32_t club_handle(uint32_t id,int multi){ assert(multi);return (id>>14)==fail_team?0:id|1; }
static int game_date(void){ return (int)date_year*365+10; }
static void logf(const char* fmt,...){ (void)fmt; }
static void fixture_store(unsigned reg,unsigned n,uint32_t* handles){
    unsigned i=slot(reg);size[i]=n;memcpy(saved[i],handles,n*sizeof *handles);writes++;
}
#include "field_replay.h"
int main(void){
    unsigned n,vec[38],total=0;
    while(scanf("%u",&n)==1 && n){
        assert(n>=8 && n<=38);
        for(unsigned k=0;k<n;k++)assert(scanf("%u",vec+k)==1);
        assert(fl26_join_field_block(vec,n)==vec[4] && fl26_join_field_block(vec,n)==vec[4]);
        total+=vec[4];registers[nr++]=vec[2];
    }
    assert(nr>=1 && total<=255);
    assert(field_block_count==nr);
    const field_block_t* first=field_blocks;
    for(unsigned i=0;i<nr;i++)if(field_blocks[i].start==1)first=field_blocks+i;
    date_year=first->year;
    /* Promocional: both native lists initially contain all 16 entries. */
    if(first->cid==842 && nr==2 && total==16){
        for(unsigned i=0;i<nr;i++){
            size[i]=total;
            for(unsigned b=0;b<nr;b++){
                const field_block_t* block=field_blocks+b;
                for(unsigned k=0;k<block->size;k++)
                    saved[i][block->start-1+k]=(block->ids[k]<<14)|1;
            }
        }
        seed_field_blocks(registers[1]);
        assert(writes==2 && size[0]==8 && size[1]==8);
        for(unsigned i=0;i<nr;i++)for(unsigned k=0;k<8;k++)
            assert((saved[i][k]>>14)==field_blocks[i].ids[k]);
        writes=0;
    }
    /* Boot with the native prefix cloned into more than one regulation. */
    for(unsigned i=0;i<nr;i++){
        size[i]=nr==1 && first->size==2 ? 1 : 2;
        for(unsigned j=0;j<size[i];j++)saved[i][j]=first->ids[j]<<14|1;
    }
    games[nr-1]=1;seed_field_blocks(registers[0]); assert(writes==0);games[nr-1]=0;
    date_year++;seed_field_blocks(registers[0]);assert(writes==0);date_year--;
    fail_team=field_blocks[nr-1].ids[0];seed_field_blocks(registers[0]);assert(writes==0);fail_team=0;
    seed_field_blocks(registers[0]);assert(writes==nr);
    for(unsigned i=0;i<nr;i++){
        assert(size[i]==field_blocks[i].size);
        for(unsigned k=0;k<size[i];k++)assert((saved[i][k]>>14)==field_blocks[i].ids[k]);
        seed_field_blocks(registers[i]);assert(writes==nr);
    }
    saved[0][0]=(262101u<<14)|1; /* alternate incumbent from a career, same edition, before match one */
    seed_field_blocks(registers[0]);assert(writes==nr && saved[0][0]>>14==262101u);
    if(nr>1){ size[nr-1]=0;seed_field_blocks(registers[0]);assert(writes==nr && size[nr-1]==0); }
    vec[6]=vec[7];assert(!fl26_join_field_block(vec,6+vec[4]));
    printf("%u clubes, %u regulamentos: abertura, recarga, campo alterado, edicao e fixture preservados.\n",total,nr);
}
