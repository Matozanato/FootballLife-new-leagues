/* Supply the simulated game records to the same phase owner and exchange used by the recipe. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
static unsigned char* test_rec(uint16_t);
static unsigned char* test_round(uint16_t,uint32_t);
static unsigned char* test_match(uint16_t);
static unsigned char* test_matches(uint32_t*);
static int record_draw(uint16_t,uint8_t,uint32_t*,unsigned,int,int,int);
static unsigned char* cal;
static unsigned char* test_teams(uint32_t*);
static void test_list(uint16_t,const uint32_t*,unsigned);
static char test_start(uint16_t);
static void test_register(uint16_t);
static int day,test_day[471];
#include "fl26swiss.c"
#include "troca_ven.h"

static unsigned char records[3][0x314],sheets[470][MATCH_STRIDE],rounds[4][0x210];
static unsigned used,scheduled,year,champ,drop;
static uint32_t squads[31],elite[182][4],lower[256][4],expected[17][7];
static unsigned char* test_rec(uint16_t r){return r==VEN_TOP?records[0]:r==VEN_LOW?records[1]:r==VEN2_FINAL?records[2]:NULL;}
static unsigned char* test_round(uint16_t r,uint32_t k){return r==VEN2_FINAL && k>=0x32 && k<=0x35?rounds[k-0x32]:NULL;}
static unsigned char* test_match(uint16_t n){return n>0 && n<=used?sheets[n-1]:NULL;}
static unsigned char* test_matches(uint32_t* cap){*cap=used;return sheets[0];}
static unsigned char* test_teams(uint32_t* n){*n=0;return NULL;}
static void test_list(uint16_t r,const uint32_t* v,unsigned n){assert(r==VEN2_FINAL && v && n>=2 && n<=8);}
static char test_start(uint16_t r){(void)r;assert(0);return 0;}
static void test_register(uint16_t r){(void)r;assert(0);}
static unsigned input(void){unsigned n;assert(scanf("%u",&n)==1);return n;}
static void read_vec(uint32_t* v,unsigned n){for(unsigned j=0;j<n;j++)v[j]=input();}
static unsigned change(unsigned id){return year==2028 && id==champ?drop:year==2028 && id==drop?champ:id;}
static void field(unsigned reg,uint32_t* ids,unsigned n){
    unsigned char* rec=test_rec(reg);*(uint16_t*)rec=reg;*(uint32_t*)(rec+0x308)=n<<16;
    for(unsigned j=0;j<n;j++)rec_clubs(rec)[(j+year)%n]=(change(ids[j])<<14)|j;
}
static unsigned add(unsigned reg,unsigned h,unsigned a,unsigned x,unsigned y,int complete){
    assert(used<470);unsigned char* m=sheets[used++];
    *(uint32_t*)m=used;*(uint16_t*)(m+4)=reg;*(uint16_t*)(m+8)=year;*(uint32_t*)(m+0x14)=h;*(uint32_t*)(m+0x18)=a;
    m[0x1c]=x;m[0x1f]=y;m[7]=complete?0x40:0;return used;
}
static int record_draw(uint16_t reg,uint8_t kind,uint32_t* clubs,unsigned count,int yr,int first,int second){
    assert(reg==VEN2_FINAL && yr==year && day==first);
    unsigned phase=kind-0x32, f=scheduled++;
    assert(f==(year==2026?phase:phase-1));
    unsigned char* rd=rounds[phase];rd[0x204]=count;
    const unsigned size[]={1,4,2,1};assert(count==size[phase] && ((phase==0)==(second==0)));
    const unsigned hist[8][8]={
      {77960,73619,2,1,0,0}, {73621,73618,0,2,0,1},{73627,73625,1,1,2,2,3,4},
      {73628,73616,0,0,1,1,4,3},{77960,73620,0,3,2,1},
      {73627,73618,2,2,3,1},{73616,73620,2,0,4,1},{73620,73618,1,1,1,1,4,5}
    };
    const unsigned start[]={0,1,5,7};
    for(unsigned i=0;i<count;i++){
      const unsigned *s=hist[start[phase]+i];unsigned h=clubs[2*i],a=clubs[2*i+1];
      unsigned x=s[2],y=s[3],z=s[4],w=s[5],ph=s[6],pa=s[7];
      if(year==2026)assert((h>>14)==s[0] && (a>>14)==s[1]);
      else {x=(year==2027 && h>>14==73625)?3:0;y=(year==2027 && a>>14==73625)?3:1;z=w=ph=pa=0;}
      const unsigned id=add(reg,h,a,x,y,0);
      test_day[id]=first;
      uint32_t* slot=ko_slot(rd,i);slot[0]=h;slot[1]=a;slot[2]=UINT32_MAX;slot[3]=i<<22;
      uint16_t* ms=(uint16_t*)(slot+2);ms[0]=id;
      if(second){unsigned back=add(reg,a,h,z,w,0);ms[1]=back;test_day[back]=second;test_match(back)[0x1e]=ph;test_match(back)[0x21]=pa;}
    }
    return 1;
}

int main(void){
    uint32_t spec[800];unsigned n=input();read_vec(spec,n);assert(fl26_swiss_brgrid(spec,n)==182);
    n=input();read_vec(spec,n);assert(fl26_swiss_brgrid(spec,n)==256);
    for(int i=0;i<2;i++){n=input();read_vec(spec,n);assert(fl26_swiss_brregional(spec,n)==4-i);}
    read_vec(squads,31);
    for(unsigned i=0;i<182;i++)read_vec(elite[i],4);
    for(unsigned i=0;i<256;i++)read_vec(lower[i],4);
    for(unsigned i=0;i<17;i++)read_vec(expected[i],7);
    cal=calloc((size_t)TODAY_OFF+16,1);assert(cal);
    g_base=1;g_tramp_setcl=(void*)1;
    for(year=2026;year<=2028;year++){
        memset(rounds,0,sizeof rounds);memset(sheets,0,sizeof sheets);memset(records,0,sizeof records);scheduled=used=0;
        *(uint16_t*)(cal+TODAY_OFF+8)=year;
        brreg_t* c=&brreg[year!=2026];c->year=year;day=c->first;
        assert(brreg_in_year(c,year) && fl26_swiss_brregional_blocks_legacy(VEN2_FINAL,year));
        field(VEN_TOP,squads,14);field(VEN_LOW,squads+14,17);
        for(unsigned j=0;j<182;j++)add(VEN_TOP,change(elite[j][0])<<14,change(elite[j][1])<<14,elite[j][2],elite[j][3],1);
        for(unsigned j=0;j<(year==2026?242:256);j++)add(VEN_LOW,change(lower[j][0])<<14,change(lower[j][1])<<14,lower[j][2],lower[j][3],1);
        br_row_t groups[BRREG_GROUPS][BRREG_GROUP_SIZE],overall[BRREG_GROUP_SIZE];
        assert(brreg_tables(c,year,groups,overall)==17);
        if(year==2026){
            unsigned k=0;
            for(unsigned g=0;g<2;g++)for(int j=0;j<c->group_sizes[g];j++){
                const br_row_t *r=&groups[g][j];const uint32_t* m=expected[k++];
                assert((r->club>>14)==m[0] && r->played==m[1] && r->w==m[2] && r->gf==m[5] && r->gd==(int)m[5]-(int)m[6] && r->pts==3*m[2]+m[3]);
            }
        }
        uint32_t hi[14],lo[17];uint8_t ph[14],pl[17];
        assert(fl26_swiss_ven_table(VEN_LOW,year,lo,pl,17)==0);
        unsigned char* last=test_match(used);last[7]=0;
        assert(!brreg_tables(c,year,groups,overall));last[7]=0x40;
        unsigned saved=*(uint16_t*)last;*(uint16_t*)last=saved-1;assert(!brreg_tables(c,year,groups,overall));*(uint16_t*)last=saved;
        for(int f=0;f<c->nphases;f++){
            day=c->phases[f].first;
            if(!f)add(VEN2_FINAL,1<<14,2<<14,0,0,0);
            unsigned before=used;brreg_tick();assert(scheduled==f+1);
            uint32_t result[4];assert(!brreg_results(c,f,result,NULL));
            for(unsigned i=before+1;i<=used;i++)test_match(i)[7]=0x40;
            day=c->phases[f].second?c->phases[f].second:c->phases[f].first;
            assert(brreg_results(c,f,result,NULL));
        }
        assert(fl26_swiss_ven_table(VEN_TOP,year,hi,ph,14)==14);
        if(year==2027){
            assert(fl26_swiss_ven_table(VEN_LOW,year,lo,pl,17)==-2);
            assert(fl26_swiss_cup_winner(VEN_LOW)>>14==73625);
        } else{
            assert(fl26_swiss_ven_table(VEN_LOW,year,lo,pl,17)==17);
            uint32_t winner=fl26_swiss_cup_winner(VEN_LOW);
            assert(same_club(lo[0],winner));
            uint32_t lhi[14],llo[17],raises[1],falls[1];int nh=14,nl=17;
            memcpy(lhi,rec_clubs(test_rec(VEN_TOP)),sizeof lhi);memcpy(llo,rec_clubs(test_rec(VEN_LOW)),sizeof llo);
            assert(cal_swap(hi,ph,14,lhi,&nh,lo,pl,17,llo,&nl,1,NULL,falls,raises)==1);
            if(year==2026){champ=raises[0]>>14;drop=falls[0]>>14;assert(champ==73620 && drop==73603);}
            assert(raises[0]==lo[0] && falls[0]==hi[13]);
            assert(cal_swap(hi,ph,14,lhi,&nh,lo,pl,17,llo,&nl,1,NULL,falls,raises)==-2);
            test_match(used)[7]=0;assert(!fl26_swiss_ven_table(VEN_LOW,year,lo,pl,17));
        }
    }
    free(cal);puts("FUTVE 2: tabelas, 2026 com repescagem, quartas/semis/final, penaltis, filiais e acessos em tres temporadas.");
}


