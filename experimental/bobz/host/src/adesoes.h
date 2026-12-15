typedef struct { uint16_t year; uint8_t repeat,n; uint32_t id[64]; uint8_t group[64]; } sp_intentions_t;
static sp_intentions_t sp_entries[12];
static unsigned sp_editions;
static int sp_entering;
__declspec(dllexport) int fl26_swiss_sp_adesoes(const uint32_t* v,int n)
{
    if(!v || n<26 || (n-2)%2 || n>130 || v[0]<2027 || v[0]>2999 || v[1]>1)return 0;
    sp_intentions_t entry={.year=v[0],.repeat=v[1]};
    unsigned groups[4]={0};
    for(int i=2;i<n;i+=2) {
        unsigned g=v[i],id=v[i+1];
        if(g<1 || g>4 || !id || id>=0x3ffff || brcup_has(entry.id,entry.n,id))return 0;
        entry.id[entry.n]=id;entry.group[entry.n++]=g-1;groups[g-1]++;
    }
    for(unsigned j=0;j<4;j++)if(groups[j]<3)return 0;
    unsigned i=0;while(i<sp_editions && sp_entries[i].year!=entry.year)i++;
    if(i==sp_editions){if(i==12)return 0;sp_editions++;}
    sp_entries[i]=entry;
    return entry.n;
}
static const sp_intentions_t* sp_edition(int year)
{
    const sp_intentions_t* best=NULL;
    for(unsigned i=0;i<sp_editions;i++){
        const sp_intentions_t* e=&sp_entries[i];
        if((e->year==year || (e->repeat && e->year<year)) && (!best || e->year>best->year))best=e;
    }
    return best;
}
static int sp_select(const sp_intentions_t* e,const uint32_t ranked[4][16],const uint32_t dropped[2],
                     uint32_t groups[4][32],uint8_t* sizes)
{
    uint8_t selected[64]={0},amount[4]={0};
    memset(sizes,0,4);
    for(unsigned level=0;level<4;level++)for(unsigned place=0;place<16 && amount[level]<8;place++) {
        uint32_t id=ranked[level][place];
        if(level==3 && (id==dropped[0] || id==dropped[1]))continue;
        for(unsigned j=0;j<e->n;j++)if(e->id[j]==id) {
            if(selected[j])return 0;
            selected[j]=1;amount[level]++;break;
        }
    }
    unsigned n=0;
    uint8_t target[4]={0};
    for(unsigned i=0;i<e->n;i++){
        target[e->group[i]]++;
        if(!selected[i])continue;
        unsigned g=e->group[i];if(sizes[g]>=8)return 0;
        groups[g][sizes[g]++]=e->id[i];n++;
    }

    for(unsigned level=4;level--;)for(unsigned place=0;place<16 && amount[level]<8;place++){
        uint32_t id=ranked[level][place];
        if(!id || (level==3 && (id==dropped[0] || id==dropped[1])) || brcup_has(e->id,e->n,id))continue;
        unsigned g=4,falta=0,dup=0;
        for(unsigned h=0;h<4;h++){
            dup|=brcup_has(groups[h],sizes[h],id);
            if(target[h]>sizes[h] && target[h]-sizes[h]>falta){falta=target[h]-sizes[h];g=h;}
        }
        if(g==4)break;
        if(dup || sizes[g]>=8)continue;
        groups[g][sizes[g]++]=id;amount[level]++;n++;
    }
    for(unsigned g=0;g<4;g++)if(sizes[g]<3)return 0;
    return n;
}
static brgrid_t sp_base_grid;
static uint32_t sp_base_ids[4][32];
static int sp_last_year=-1,sp_timeline=-1;
static uint64_t sp_digest;
static int sp_layout(brreg_t* cfg,const uint32_t groups[4][32],const uint8_t* sizes)
{
    if(!sp_base_grid.reg){
        const brgrid_t* grid=brreg_grid(72,16);
        if(!grid)return 0;
        sp_base_grid=*grid;memcpy(sp_base_ids,cfg->init_ids,sizeof sp_base_ids);
    }
    uint32_t values[4+3*224]={72,BRGRID_RETURN,0,0};
    unsigned n=0,used=0,max_rounds=0;
    for(unsigned g=0;g<4;g++)n+=sizes[g];
    if(n<12 || n>32)return 0;
    if(n==16 && sizes[0]==4 && sizes[1]==4 && sizes[2]==4 && sizes[3]==4) {
        brgrid_t* grid=(brgrid_t*)brreg_grid(72,16);
        if(!grid)return 0;
        brgrid_t next=sp_base_grid;
        for(unsigned k=0;k<16;k++)for(unsigned g=0;g<4;g++)for(unsigned j=0;j<4;j++)
            if(sp_base_grid.ids[k]==sp_base_ids[g][j])next.ids[k]=groups[g][j];
        *grid=next;used=48;
    } else {
        for(unsigned g=0;g<4;g++) {
            unsigned size=sizes[g],padded=size+(size&1),rr=padded-1;
            if(size<3 || size>8)return 0;
            if(2*rr>max_rounds)max_rounds=2*rr;
            uint32_t wheel[8]={0};memcpy(wheel,groups[g],size*sizeof *wheel);
            for(unsigned r=0;r<rr;r++){
                for(unsigned j=0;j<padded/2;j++){
                    uint32_t a=wheel[j],b=wheel[padded-1-j];
                    if(!a || !b)continue;
                    if((r+j)&1){uint32_t tmp=a;a=b;b=tmp;}
                    unsigned k=4+3*used++;
                    values[k]=r+1;values[k+1]=a;values[k+2]=b;
                }
                uint32_t last=wheel[padded-1];memmove(wheel+2,wheel+1,(padded-2)*sizeof *wheel);wheel[1]=last;
            }
        }

        unsigned first=used;
        for(unsigned i=0;i<first;i++){
            unsigned from=4+3*i,to=4+3*used++;
            values[to]=values[from]+max_rounds/2;values[to+1]=values[from+2];values[to+2]=values[from+1];
        }
        values[1]|=n|(n%2?BRGRID_TRAILING_BYE:0);values[2]=max_rounds;values[3]=used;
        if(fl26_swiss_brgrid(values,4+3*used)!=(int)used)return 0;
    }
    cfg->games=used;
    memcpy(cfg->ids,groups,sizeof cfg->ids);memcpy(cfg->group_sizes,sizes,4);
    return n;
}

static int sp_said_day=-1,sp_said_gate=-1;
static void sp_hold(int year,int day,int gate,int a,int b)
{
    if(day==sp_said_day && gate==sp_said_gate)return;
    sp_said_day=day;sp_said_gate=gate;
    logf("FPF Copa Paulista %d day %d: edition held at gate %d (%d/%d)",year,day,gate,a,b);
}
static int sp_defer(int year)
{
    return !sp_entering && sp_edition(year) && !br_reg_matches(72,year,0);
}
static void sp_tick(int year,int day)
{
    if(!sp_editions)return;
    brreg_t* cfg=NULL;
    for(int i=0;i<brreg_count;i++)if(brreg[i].league==72 && brreg[i].cup==73 && brreg_in_year(&brreg[i],year))cfg=&brreg[i];
    if(!cfg)return;
    const sp_intentions_t* e=sp_edition(year);
    if(!e){
        if(sp_base_grid.reg && sp_last_year!=-1){
            const uint8_t sizes[4]={4,4,4,4};
            sp_layout(cfg,sp_base_ids,sizes);sp_last_year=-1;
        }
        return;
    }
    unsigned char* rec=get_rec(72);if(!rec){sp_hold(year,day,2,0,0);return;}
    int matches=br_reg_matches(72,year,0);
    if(!matches && (day<cfg->first-3 || day>cfg->first))return;
    uint32_t groups[4][32]={{0}};uint8_t sizes[4]={0};unsigned n=0;
    if(matches){
        unsigned saved=rec_count(rec);
        if(saved<12 || saved>32)return;
        for(unsigned j=0;j<e->n;j++){
            unsigned g=e->group[j];
            for(unsigned k=0;k<saved;k++)if(rec_clubs(rec)[k]>>14==e->id[j]){
                if(sizes[g]==8)return;
                groups[g][sizes[g]++]=e->id[j];n++;break;
            }
        }
        if(n!=saved){

            const uint16_t regs[4]={1015,988,33,12};
            uint32_t ranked[4][16],drop[2];unsigned ok=1;
            for(unsigned i=0;i<4 && ok;i++)ok=fl26_swiss_brstate_order(regs[i],year,ranked[i],16)==16;
            ok=ok && fl26_swiss_brstate_group_last(12,year,drop,2)==2;
            memset(groups,0,sizeof groups);
            n=ok?sp_select(e,ranked,drop,groups,sizes):0;
            for(unsigned g=0;n==saved && g<4;g++)for(unsigned j=0;j<sizes[g];j++){
                unsigned k=0;while(k<saved && rec_clubs(rec)[k]>>14!=groups[g][j])k++;
                if(k==saved)n=0;
            }
            if(n!=saved){
                static int dito=-1;
                if(dito!=year){dito=year;logf("FPF Copa Paulista %d day %d: %u listed clubs, %u registered: groups not rebuilt (E3)",year,day,n,saved);}
                return;
            }
        }
        for(unsigned g=0;g<4;g++)if(sizes[g]<3)return;
    } else {
        const uint16_t regs[4]={1015,988,33,12};
        uint32_t ranked[4][16],drop[2];
        for(unsigned i=0;i<4;i++){int got=fl26_swiss_brstate_order(regs[i],year,ranked[i],16);if(got!=16){sp_hold(year,day,10+(int)i,regs[i],got);return;}}
        {int got=fl26_swiss_brstate_group_last(12,year,drop,2);if(got!=2){sp_hold(year,day,20,12,got);return;}}
        n=sp_select(e,ranked,drop,groups,sizes);if(!n){sp_hold(year,day,30,sizes[0]*1000+sizes[1]*100+sizes[2]*10+sizes[3],e->n);return;}
    }
    uint64_t digest=n;
    for(unsigned g=0;g<4;g++)for(unsigned j=0;j<sizes[g];j++)digest=brcup_hash(digest,groups[g][j]+g);
    if(matches && sp_timeline==g_timeline && sp_last_year==year && sp_digest==digest)return;
    uint32_t handles[32];unsigned k=0;
    if(!matches)for(unsigned g=0;g<4;g++)for(unsigned j=0;j<sizes[g];j++){
        uint32_t handle=br_registered_team(groups[g][j]);if(!handle){sp_hold(year,day,40,(int)groups[g][j],(int)g);return;}handles[k++]=handle;
    }
    {int got=sp_layout(cfg,groups,sizes);if(got!=(int)n){if(!matches)sp_hold(year,day,50,got,(int)n);return;}}
    sp_last_year=year;sp_timeline=g_timeline;sp_digest=digest;
    if(matches)return;
    *(uint32_t*)(rec+0x30c)=(*(uint32_t*)(rec+0x30c)&~0x7fu)|n;
    sp_entering=1;
    br_rodadas_nova_edicao(72,orc_cal_year(),"adesoes");
    orc_list(72,handles,n);start_stage(0,72);
    uint16_t id=72;
    struct {uint16_t* b;uint16_t* e;uint16_t* c;} list={&id,&id+1,&id+1};
    ((regall_fn)(uintptr_t)(g_base+REGALL_RVA))(0,&list);
    run_flush();sp_entering=0;
    logf("FPF Copa Paulista %d: %u admissions, groups %u/%u/%u/%u",year,n,sizes[0],sizes[1],sizes[2],sizes[3]);
}
