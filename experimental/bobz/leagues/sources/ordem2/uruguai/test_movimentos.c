/* Adapter for the Mod Studio registration boundary. The extracted cal_exchange
   and cal_swap bodies are the same ones compiled into fl26join.dll. */
#include <assert.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#define CAL_MAXCLUBS 48
#define logf(...) ((void)0)
typedef struct {uint32_t *b,*e,*c;} vec32_t;
typedef struct {uint16_t up,low;unsigned n;} cpair_t;
typedef int(*ec_table_fn)(uint16_t,int,uint32_t*,uint8_t*,int);
typedef unsigned char*(*clubrec_fn)(unsigned char*,uint32_t);
typedef void(*setclubs_fn)(unsigned,vec32_t*,int);
typedef int(*eligible_fn)(uint32_t);
typedef void* HMODULE;
static cpair_t g_cpair[]={{345,17408,2}};
static int g_ncpair=1,g_cpair_done[1],year=2027,ready=1,registrations;
static uint32_t fields[3][48];
static unsigned count[3],ids[]={345,17408,5120};
static unsigned char recs[3][0x314],clubdata[200][4];
static int idx(unsigned id){for(int i=0;i<3;i++)if(ids[i]==id)return i;assert(0);return 0;}
static void* find_record(unsigned id){return recs[idx(id)];}
static void* owner_entries[12];
static void** owner_test=owner_entries;
static unsigned char* club_test(unsigned char* b,uint32_t h){return clubdata[h>>14];}
static unsigned fl26_slot_mask(const unsigned char* ignored){return 127;}
static unsigned fl26_club_slot(const unsigned char* data,unsigned mask){return *data;}
static void fl26_assign_slot(unsigned char* data,unsigned mask,unsigned slot){*data=slot;}
static void setclubs(unsigned reg,vec32_t* v,int replace){
    unsigned p=idx(reg),n=(unsigned)(v->e-v->b);
    assert(n>0 && n<48);
    if(p!=0 && n!=count[p])assert((*(uint32_t*)(recs[p]+0x30c)&127)==n);
    count[p]=n;memcpy(fields[p],v->b,4*n);registrations++;
}
#define g_base 0
#define OWNER_RVA ((uintptr_t)&owner_test)
#define SETCLUBS_RVA ((uintptr_t)&setclubs)
#define CLUBREC_RVA ((uintptr_t)&club_test)
#define CLUB_SLOT_READER_RVA 0
static int calendar_closing_year(int date){return year+1;}
static int game_date(void){return 1;}
static int cal_eligible(uint32_t h){return 1;}
static int ec_filial_eligible(uint32_t h){return 1;}
static int cal_table(unsigned id,uint32_t* c,uint8_t* p){assert(0);return 0;}
static uint32_t club_handle(uint32_t id,int exact){return id;}
static int cal_list(unsigned id,uint32_t* x){if(id==227){x[0]=199u<<14;return 1;}unsigned i=idx(id);memcpy(x,fields[i],4*count[i]);return count[i];}
static int cal_exchanged(unsigned id){return id==17408 && g_cpair_done[0];}
static int club_find(const uint32_t* f,int n,uint32_t h){for(int i=0;i<n;i++)if((f[i]>>14)==(h>>14))return i;return -1;}
static void regional_exchange(const uint16_t* c,int n,unsigned char* b,unsigned m,int z,int x){}
static int ranking(uint16_t reg,int y,uint32_t* out,uint8_t* played,int cap){
    assert(year==y);
    if(!ready)return 0;
    int n=cal_list(reg,out);
    memset(played,reg==345?26:9,n);
    return n;
}
static uint32_t promoted;
static int winner(uint32_t y,uint32_t* out){assert(y==(unsigned)year);*out=promoted;return 1;}
static HMODULE GetModuleHandleA(const char* n){return (void*)1;}
static void* GetProcAddress(HMODULE h,const char* n){
    return !strcmp(n,"fl26_swiss_auf_table")?(void*)ranking:!strcmp(n,"fl26_swiss_auf_d_acesso")?(void*)winner:NULL;
}
#include "auf_exchange.h"
int main(void)
{
    owner_entries[9]=(void*)1;count[0]=14;count[1]=28;count[2]=12;
    for(int i=0;i<3;i++)for(unsigned j=0;j<count[i];j++){fields[i][j]=(i*50+j+1)<<14;clubdata[fields[i][j]>>14][0]=i+1;}
    uint16_t closed[3]={345,17408,5120};
    for(int i=0;i<4;i++,year++){
        g_cpair_done[0]=0;
        uint32_t up[2]={fields[1][0],fields[1][1]},down[2]={fields[0][12],fields[0][13]};
        promoted=fields[2][3]>>14;
        int old=registrations;
        ready=0;cal_exchange(closed,3);assert(old==registrations);
        ready=1;cal_exchange(closed,3);assert(registrations==old+4);
        assert(count[0]==14 && count[1]==29u+i && count[2]==11u-i);
        assert(club_find(fields[2],count[2],promoted<<14)<0 && club_find(fields[1],count[1],promoted<<14)>=0);
        for(int j=0;j<2;j++) {
            assert(club_find(fields[0],14,up[j])>=0 && club_find(fields[1],count[1],down[j])>=0);
            assert(*club_test(0,up[j])==1 && *club_test(0,down[j])==2);
        }
        cal_exchange(closed,3);assert(registrations==old+4);
        printf("AUF %d: B %u, C %u, D %u, ascenso D %u\n",year,count[0],count[1],count[2],promoted);
    }
#ifdef COM_LICENCAS
    for(int k=0;k<2;k++,year++){
        g_cpair_done[0]=0;
        promoted=fields[2][1]>>14;
        unsigned new_id=151+k, retired=fields[1][7]>>14;
        const uint32_t act[]={year+1,new_id,retired};
        assert(fl26_join_auf_licencas(act,3)==1);
        int old=registrations;cal_exchange(closed,3);
        assert(registrations==old+4 && count[1]==32 && count[2]==8);
        assert(club_find(fields[1],32,promoted<<14)>=0 && club_find(fields[1],32,retired<<14)<0);
        assert(club_find(fields[2],8,new_id<<14)>=0 && club_find(fields[2],8,promoted<<14)<0);
        assert(*club_test(0,new_id<<14)==*club_test(0,promoted<<14));
        cal_exchange(closed,3);assert(registrations==old+4);
        printf("AUF %d: B 14, C 32, D 8, ascenso %u, alta %u, baja administrativa %u\n",year,promoted,new_id,retired);
    }
#endif
    return 0;
}
