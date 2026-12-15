#define COL_I 168u
#define COL_II 169u
#define COL_QF 160u
#define COL_GROUPS 1193u
#define COL_FINAL 161u

typedef struct {unsigned club;int points, gf, ga, away_gf, away_ga, games, head, wins;unsigned last;} co_row_t;
static int co_registering,co_year,co_day=-1,co_timeline;
static int co_opened(void)
{
    if(!g_base)return 0;
    const unsigned char* rec=get_rec(COL_GROUPS);
    return rec && *(const uint16_t*)rec==COL_GROUPS && *(const uint32_t*)(rec+0x80)==122;
}
static int co_config(const brreg_t* c) {
    return (c->league==COL_I && c->cup==COL_QF) || (c->league==COL_GROUPS && c->cup==COL_FINAL);
}
static int co_owned_playoff(uint16_t reg)
{
    if((reg!=COL_QF && reg!=COL_FINAL) || !co_opened())return 0;
    for(int i=0;i<brreg_count;i++)if(brreg[i].cup==reg && co_config(brreg+i))return 1;
    return 0;
}
static int co_cmp(const void* x,const void* y)
{
    const co_row_t *a=x,*b=y;
    int ka[]={a->points,a->head,a->gf-a->ga,a->gf,a->away_gf,-a->ga,-a->away_ga};
    int kb[]={b->points,b->head,b->gf-b->ga,b->gf,b->away_gf,-b->ga,-b->away_ga};
    for(unsigned t=0;t<sizeof ka/sizeof *ka;t++)if(ka[t]!=kb[t])return kb[t]-ka[t];
    return a->last<b->last?1:a->last>b->last?-1:0;
}
static void co_add(co_row_t* row,int gf,int ga,int away)
{
    row->games++;row->wins+=gf>ga;row->points+=gf>ga?3:gf==ga;row->gf+=gf;row->ga+=ga;
    if(away){row->away_gf+=gf;row->away_ga+=ga;}
}
static int co_table(unsigned reg,int year,co_row_t* rows)
{
    unsigned n=reg==COL_GROUPS?8:20;
    unsigned char* rec=get_rec(reg);
    if(!rec || rec_count(rec)!=n)return 0;
    const brgrid_t* grid=NULL;
    for(int i=0;i<brgrid_count;i++)if(brgrid[i].reg==reg && brgrid[i].clubs==n)grid=&brgrid[i];
    unsigned slots[32],expected=reg==COL_GROUPS?24:190;
    if(!grid || grid->count!=expected || !brgrid_slots(grid,rec_clubs(rec),slots))return 0;
    unsigned char needed[20][20]={{0}};
    for(unsigned i=0;i<n;i++)rows[i]=(co_row_t){.club=rec_clubs(rec)[i]};
    for(unsigned i=0;i<grid->count;i++)needed[slots[grid->pairs[i].home]][slots[grid->pairs[i].away]]=1;
    uint16_t seen[190];
    unsigned count=0;uint32_t cap=0;const unsigned char* ms=br_matches(&cap);
    for(uint32_t k=0;ms && k<cap;k++){
        const unsigned char* m=ms+(size_t)k*MATCH_STRIDE;
        if(*(const uint16_t*)m==0xffff || *(const uint16_t*)(m+4)!=reg || *(const uint16_t*)(m+8)!=year)continue;
        unsigned h=0,a=0;while(h<n && !same_club(rows[h].club,*(const uint32_t*)(m+0x14)))h++;
        while(a<n && !same_club(rows[a].club,*(const uint32_t*)(m+0x18)))a++;
        if(h==n || a==n || count>=expected || !needed[h][a] || !(m[7]&0x40))return 0;
        const uint16_t id=*(const uint16_t*)m;
        for(unsigned j=0;j<count;j++)if(seen[j]==id)return 0;
        needed[h][a]=0;seen[count++]=id;
        co_add(rows+h,m[0x1c],m[0x1f],0);co_add(rows+a,m[0x1f],m[0x1c],1);
    }
    return count==expected;
}
#include "contrato.h"

static int co_ato_cobre(const co_ato_t* a,unsigned x,unsigned y)
{
    return a && x && y && ((a->casa==x && a->fora==y) || (a->casa==y && a->fora==x));
}
static int co_vaga_bancada(unsigned reg,int year,co_row_t* rows,const co_ato_t* a,
                          const unsigned char* ms,unsigned cap)
{
    qsort(rows,20,sizeof(*rows),co_cmp);
    unsigned winner=0;
    if (!co_cmp(rows+7,rows+8)) {

        int triplo=!co_cmp(rows+6,rows+7) || !co_cmp(rows+8,rows+9);
        if (!triplo && co_ato_cobre(a,rows[7].club>>14,rows[8].club>>14)) {
            winner=co_jogo_desempate(a,reg,year,rows[7].club>>14,rows[8].club>>14,ms,cap);
            if (!winner) return 0;
        }
    }
    for(int j=0;j<20;j++){
        unsigned seed=(rows[j].club>>14)^(year*65537u+reg);
        rows[j].last=br_verde_sorteio(&seed);
    }
    qsort(rows,20,sizeof(*rows),co_cmp);
    if (winner && (rows[8].club>>14)==winner) {
        co_row_t temp=rows[7];rows[7]=rows[8];rows[8]=temp;
    }
    return 1;
}
static int co_regular(unsigned reg,int year,co_row_t* rows)
{
    if (!co_table(reg,year,rows)) return 0;
    uint32_t cap=0;
    const co_ato_t* ato=co_ato_para(reg,year);
    const unsigned char* ms=ato?br_matches(&cap):NULL;
    return co_vaga_bancada(reg,year,rows,ato,ms,cap);
}
static int co_venue(unsigned id)
{
    if(id==141161 || id==140362)return 1;
    if(id==141208 || id==141387)return 2;
    if(id==141220 || id==140582)return 3;
    return 0;
}
static int co_draw(const co_row_t* ranked,int year,unsigned phase,unsigned slots[8])
{
    static const unsigned first[8]={0,7,2,5,6,3,1,4};
    static const unsigned second[8]={0,7,4,5,1,3,6,2};
    const unsigned* published=phase==COL_I?first:second;
    for(int i=0;i<8;i++)slots[i]=published[i];
    if(year==2026)return 1;
    unsigned seed=(unsigned)year*397u+phase;
    for(int i=0;i<8;i++)seed=seed*33u+(ranked[i].club>>14);
    if(!seed)seed=1;
    for(int attempt=0;attempt<720;attempt++){
        unsigned ranks[6]={2,3,4,5,6,7};
        for(int i=5;i>0;i--){unsigned j=br_verde_sorteio(&seed)%(i+1),temp=ranks[i];ranks[i]=ranks[j];ranks[j]=temp;}
        unsigned k=0;for(int i=0;i<8;i++)if(published[i]>1)slots[i]=ranks[k++];
        if(phase==COL_I)return 1;

        int valid=1;
        for(int g=0;g<2;g++)for(int a=0;a<4;a++)for(int b=a+1;b<4;b++){
            int va=co_venue(ranked[slots[4*g+a]].club>>14),vb=co_venue(ranked[slots[4*g+b]].club>>14);
            if(va && va==vb && a+b!=3)valid=0;
        }
        if(valid)return 1;
    }
    return 0;
}
static int co_field(brreg_t* cfg,int year,int games)
{
    co_row_t ranked[20];unsigned slot[8];
    if(!co_regular(COL_II,year,ranked) || !co_draw(ranked,year,COL_II,slot))return 0;
    uint32_t next[BRREG_GROUPS][BRREG_GROUP_SIZE]={{0}};
    for(int i=0;i<8;i++)next[i/4][i%4]=ranked[slot[i]].club>>14;
    if(games){
        unsigned char* rec=get_rec(COL_GROUPS);if(!rec || rec_count(rec)!=8)return 0;
        for(int g=0;g<2;g++)for(int j=0;j<4;j++){
            unsigned k=0;while(k<8 && rec_clubs(rec)[k]>>14!=next[g][j])k++;
            if(k==8)return 0;
        }
    }
    return brreg_apply_field(cfg,next);
}
static int co_seeds(const brreg_t* cfg,int year,br_row_t groups[BRREG_GROUPS][BRREG_GROUP_SIZE])
{
    if(cfg->league==COL_I){
        co_row_t ranked[20];unsigned slot[8];
        if(!co_regular(COL_I,year,ranked) || !co_draw(ranked,year,COL_I,slot))return 0;
        for(unsigned j=0;j<8;j++)groups[0][j]=(br_row_t){.club=ranked[slot[j]].club};
        return 1;
    }
    co_row_t all[20],regular[20];
    if(!co_table(COL_GROUPS,year,all) || !co_regular(COL_II,year,regular))return 0;
    for(int g=0;g<2;g++){
        co_row_t four[4];
        for(int j=0;j<4;j++){
            int k=0;while(k<8 && all[k].club>>14!=cfg->ids[g][j])k++;
            if(k==8 || all[k].games!=6)return 0;
            four[j]=all[k];four[j].head=(j==0);
            unsigned pos=0;while(pos<8 && !same_club(four[j].club,regular[pos].club))pos++;
            if(pos==8)return 0;
            four[j].last=8-pos;
        }
        qsort(four,4,sizeof(*four),co_cmp);
        desempate_sorteio(four,4,sizeof *four,co_cmp,year);
        groups[g][0]=(br_row_t){.club=four[0].club};
    }
    return 1;
}

static int co_home(const brreg_t* cfg,int phase,int year,uint32_t* left,uint32_t* right)
{
    int opening=cfg->league==COL_I;unsigned source=opening?COL_I:COL_II;
    co_row_t rows[20],two[2]={0};
    if(!co_regular(source,year,rows))return 0;
    if(opening && phase==0)return 1;
    for(int side=0;side<2;side++){
        unsigned id=side?*right:*left;int i=0;while(i<20 && !same_club(rows[i].club,id))i++;
        if(i==20)return 0;
        two[side]=rows[i];two[side].last=0;
        if(!opening){

            two[side].gf=two[side].ga=two[side].away_gf=two[side].away_ga=0;
        }
        if(opening && phase==1 && i<2){
            if(side){uint32_t tmp=*left;*left=*right;*right=tmp;}
            return 1;
        }
    }
    int extra=opening?COL_QF:COL_GROUPS;uint32_t cap=0;const unsigned char* ms=br_matches(&cap);
    for(uint32_t k=0;ms && k<cap;k++){
        const unsigned char* m=ms+(size_t)k*MATCH_STRIDE;
        if(*(const uint16_t*)m==0xffff || !(m[7]&0x40) || *(const uint16_t*)(m+4)!=extra || *(const uint16_t*)(m+8)!=year)continue;
        for(int side=0;side<2;side++){
            if(same_club(two[side].club,*(const uint32_t*)(m+0x14)))co_add(two+side,m[0x1c],m[0x1f],0);
            if(same_club(two[side].club,*(const uint32_t*)(m+0x18)))co_add(two+side,m[0x1f],m[0x1c],1);
        }
    }
    int expect=19+(opening?2*phase:6);
    if(two[0].games!=expect || two[1].games!=expect)return 0;
    int cmp=co_cmp(two,two+1);
    if(!cmp){unsigned seed=(unsigned)year+(*left>>14)+(*right>>14);cmp=(br_verde_sorteio(&seed)&1)?1:-1;}
    if(cmp>0){uint32_t tmp=*left;*left=*right;*right=tmp;}
    return 1;
}
