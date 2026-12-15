#define VEN2_FINAL 1370u
#define VEN2_TEAMS 17u
typedef struct {
    int pts, gf, ga, away;
} ven2_direct_t;

static int ven2_config(const brreg_t* cfg) {return cfg->league==VEN_LOW && cfg->cup==VEN2_FINAL;}
static int ven2_reserve(unsigned id) {return id==141051 || id==140662 || id==141285;}

static void ven2_score(br_row_t* rows,ven2_direct_t direct[17][17],int awaywins[17],
                       unsigned h,unsigned a,int x,int y)
{
    unsigned clubs[2]={h,a};int goals[2]={x,y};
    for(unsigned side=0;side<2;side++){
        unsigned t=clubs[side],other=clubs[1-side];int gf=goals[side],ga=goals[1-side];
        int pts=gf>ga?3:gf==ga;
        rows[t].played++;rows[t].pts+=pts;rows[t].w+=gf>ga;rows[t].gd+=gf-ga;rows[t].gf+=gf;
        ven2_direct_t* d=&direct[t][other];d->pts+=pts;d->gf+=gf;d->ga+=ga;
        if(side){d->away+=gf;awaywins[t]+=gf>ga;}
    }
}

static int ven2_order(br_row_t* rows,unsigned n,unsigned needed_from,unsigned needed_to,
                      const ven2_direct_t direct[17][17],const int awaywins[17])
{
    qsort(rows,n,sizeof(*rows),ven_cmp);
    for(unsigned start=0;start<n;){
        unsigned end=start+1;
        while(end<n && !ven_cmp(rows+start,rows+end))end++;
        if(end>start+1 && end>needed_from && start<needed_to){
            ven_rank_t ranks[17]={0};
            for(unsigned i=start;i<end;i++){
                ven_rank_t* r=&ranks[i-start];r->row=rows[i];unsigned a=rows[i].pos;
                for(unsigned j=start;j<end;j++){
                    const ven2_direct_t* d=&direct[a][rows[j].pos];
                    r->tie[0]+=d->pts;r->tie[1]+=d->gf-d->ga;r->tie[2]+=d->gf;r->tie[3]+=d->away;
                }
                r->tie[4]=r->row.w;r->tie[5]=awaywins[a];
            }
            qsort(ranks,end-start,sizeof(*ranks),ven_ties);
            desempate_sorteio(ranks,end-start,sizeof *ranks,ven_ties,orc_cal_year());
            for(unsigned i=start;i<end;i++){
                rows[i]=ranks[i-start].row;
            }
        }
        start=end;
    }
    return 1;
}

static int ven2_rank(const brreg_t* config,unsigned reg,int year,br_row_t groups[BRREG_GROUPS][BRREG_GROUP_SIZE])
{
    const unsigned n=reg==VEN_LOW?17:14;
    const brgrid_t* plan=brreg_grid(reg,n);
    unsigned char* rec=get_rec(reg);
    unsigned slots[32];
    if(!plan || !rec || rec_count(rec)!=n || !brgrid_slots(plan,rec_clubs(rec),slots))return 0;
    if(reg==VEN_LOW && !(plan->flags&BRGRID_FOUR))return 0;
    br_row_t rows[17]={0};
    ven2_direct_t direct[17][17]={0};
    unsigned char needed[17][17]={0};
    int awaywins[17]={0};
    for(unsigned i=0;i<n;i++)rows[i]=(br_row_t){.club=rec_clubs(rec)[i],.pos=(int)i};
    unsigned missing=0;
    for(unsigned i=0;i<plan->count;i++){
        const brgrid_pair_t* p=&plan->pairs[i];unsigned h=slots[p->home],a=slots[p->away];
        if(reg==VEN_LOW && year==2026 && p->leg>=2 && (rows[h].club>>14==140809 || rows[a].club>>14==140809)){
            int lost=rows[h].club>>14==140809;ven2_score(rows,direct,awaywins,h,a,lost?0:3,lost?3:0);
        } else {needed[h][a]++;missing++;}
    }
    uint32_t cap=0;const unsigned char* ms=br_matches(&cap);uint16_t seen[256];unsigned count=0;
    for(uint32_t i=0;ms && i<cap;i++){
        const unsigned char* m=ms+(size_t)i*MATCH_STRIDE;
        unsigned id=*(const uint16_t*)m;
        if(id==0xffff || *(const uint16_t*)(m+4)!=reg || *(const uint16_t*)(m+8)!=year)continue;
        if(!(m[7]&0x40) || count>=256)return 0;
        for(unsigned j=0;j<count;j++)if(seen[j]==id)return 0;
        seen[count++]=(uint16_t)id;
        unsigned h=0,a=0;while(h<n && !same_club(rows[h].club,*(const uint32_t*)(m+0x14)))h++;
        while(a<n && !same_club(rows[a].club,*(const uint32_t*)(m+0x18)))a++;
        if(h==n || a==n || !needed[h][a])return 0;
        needed[h][a]--;missing--;ven2_score(rows,direct,awaywins,h,a,m[0x1c],m[0x1f]);
    }
    if(missing || count!=(reg==VEN_TOP?182u:year==2026?242u:256u))return 0;
    if(reg==VEN_TOP){
        if(!ven2_order(rows,n,n-1,n,direct,awaywins))return 0;
        memcpy(groups[0],rows,n*sizeof(*rows));return n;
    }
    for(unsigned g=0;g<2;g++){
        unsigned nt=config->group_sizes[g];
        for(unsigned i=0;i<nt;i++){
            unsigned p=0;while(p<n && plan->ids[p]!=config->ids[g][i])p++;
            if(p==n || rows[slots[p]].played!=4*(int)(nt-1))return 0;
            groups[g][i]=rows[slots[p]];
        }
        if(!ven2_order(groups[g],nt,0,g==0 && year==2026?5:4,direct,awaywins))return 0;
    }
    return n;
}
