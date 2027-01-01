#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
#include "fl26swiss.c"
static unsigned char local_rec[0x314];
static uint32_t ranking[4][16],drop[2];
static int ready,nmatches,published,year_id;
static unsigned char* test_rec(unsigned reg){assert(reg==72);return local_rec;}
static int test_order(unsigned r,unsigned y,uint32_t* out,int n){
    unsigned ids[]={1015,988,33,12};
    for(int i=0;i<4;i++)if(r==ids[i]){if(!ready)return 0;memcpy(out,ranking[i],16*sizeof *out);return 16;}
    assert(0);return 0;
}
static int test_last(unsigned r,unsigned y,uint32_t* a,int n){memcpy(a,drop,sizeof drop);return 2;}
static void test_list(uint16_t reg,const uint32_t* cl,unsigned n){
    assert(reg==72 && !sp_defer(year_id) && !nmatches && n<=32);
    assert((*(uint32_t*)(local_rec+0x30c)&0x7f)==n);
    for(unsigned i=0;i<n;i++)rec_clubs(local_rec)[n-i-1]=cl[i];
    *(uint32_t*)(local_rec+0x308)=n<<16;published++;
    const brgrid_t* grid=brreg_grid(72,n);assert(grid);
    nmatches=grid->count;
}
static unsigned ler(void){unsigned i;assert(scanf("%u",&i)==1);return i;}
static void registrar(int (*fn)(const uint32_t*,int),int answer){
    unsigned n=ler();uint32_t data[1500];assert(n<1500);for(unsigned j=0;j<n;j++)data[j]=ler();assert(fn(data,n)==answer);
}
int main(void){
    registrar(fl26_swiss_brgrid,48);registrar(fl26_swiss_brregional,4);
    for(unsigned l=0;l<4;l++)for(unsigned j=0;j<16;j++)ranking[l][j]=100+16*l+j;
    drop[0]=ranking[3][0];drop[1]=ranking[3][1];
    unsigned editions[]={12,16,20,32,13,17};
    for(unsigned k=0;k<6;k++){
        unsigned size=editions[k];year_id=2028+k;unsigned n=0;
        uint32_t entries[130]={year_id,0};
        uint32_t expected[32];unsigned used[4]={0};
        for(unsigned j=0;j<10;j++)for(unsigned l=0;l<4;l++){
            if(j==0 && l==0)continue; /* first-placed club refuses */
            unsigned id=ranking[l][j],g=l;
            if(n<size && j>= (l==3?2u:0u) && used[l]<size/4+(l<(size%4))){
                expected[n++]=id;used[l]++;
            } else if(l!=3 || j>1)continue;
            unsigned p=2;
            while(entries[p])p+=2;
            entries[p]=g+1;entries[p+1]=id;
        }
        unsigned cnt=0;while(entries[2+2*cnt])cnt++;
        assert(n==size);
        if(size==32){
            entries[2+2*cnt]=1;entries[3+2*cnt]=ranking[0][15];cnt++;
        }
        assert(fl26_swiss_sp_adesoes(entries,2+2*cnt)==cnt);
        int old=published;nmatches=0;ready=0;
        assert(sp_defer(year_id));sp_tick(year_id,197);assert(published==old);
        ready=1;sp_tick(year_id,193);assert(published==old);
        sp_tick(year_id,197);assert(published==old+1);
        assert(rec_count(local_rec)==size && !sp_defer(year_id));
        for(unsigned i=0;i<n;i++){
            unsigned found=0;for(unsigned j=0;j<n;j++)found+=(rec_clubs(local_rec)[j]>>14)==expected[i];
            assert(found==1);
        }
        brgrid_t first=*brreg_grid(72,n);brreg_t cfg=brreg[0];assert(first.count==cfg.games);
        unsigned games=0;
        for(unsigned g=0;g<4;g++){games+=used[g]*(used[g]-1);assert(cfg.group_sizes[g]==used[g]);}
        assert(first.count==games);
        sp_last_year=-1; /* another load, saved club order differs from the technical council's */
        sp_tick(year_id,232);assert(published==old+1 && !memcmp(&first,brreg_grid(72,n),sizeof first));
        printf("Copa Paulista %d: %u participantes, %u partidas em %u rodadas\n",year_id,n,games,first.rounds);
    }
    sp_tick(2027,197);assert(brreg[0].games==48 && brreg_grid(72,16)->count==48);
    return 0;
}
