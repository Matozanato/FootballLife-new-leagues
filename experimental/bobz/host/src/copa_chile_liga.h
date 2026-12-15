#define CH_COPA_GRUPO 23552u
#define CH_COPA_FINAL 24576u
static const unsigned char ch_pos[4][4]={{0,7,8,15},{1,6,9,14},{2,5,10,13},{3,4,11,12}};
static int ch_config(const brreg_t* c){return c->league==CH_COPA_GRUPO && c->cup==CH_COPA_FINAL;}

#define CH_COPA_ORDEM CH_COPA_GRUPO
#define CH_COPA_ORDEM_N 33u
typedef struct {uint32_t club;int pts,gd,w,gf,away;} ch_row;
static int ch_cmp(const void* l,const void* r) {
    const ch_row *a=l,*b=r;
    if(a->pts!=b->pts)return b->pts-a->pts;
    if(a->gd!=b->gd)return b->gd-a->gd;
    if(a->w!=b->w)return b->w-a->w;
    if(a->gf!=b->gf)return b->gf-a->gf;
    return b->away-a->away;
}

static int ch_table(uint16_t reg,int year,const uint32_t* field,unsigned n,ch_row* rows,unsigned needed) {
    uint32_t cap=0;
    const unsigned char* matches=br_matches(&cap);
    uint32_t seen[16]={0};unsigned count=0,ngames=0;
    if(n<2||n>16||!matches||needed>n)return 0;
    memset(rows,0,n*sizeof *rows);
    if(field){for(unsigned i=0;i<n;i++)rows[i].club=field[i];count=n;}
    for(uint32_t i=0;i<cap;i++){
        const unsigned char* m=matches+(size_t)i*MATCH_STRIDE;
        if(*(const uint16_t*)m==0xffff || *(const uint16_t*)(m+4)!=reg || *(const uint16_t*)(m+8)!=year)continue;
        unsigned idx[2];
        for(unsigned j=0;j<2;j++){
            uint32_t id=*(const uint32_t*)(m+0x14+4*j)>>14;
            unsigned k=0;while(k<count && rows[k].club!=id)k++;
            if(k==count && !field){if(!id||id==0x3ffff || count==n)return 0;rows[count++].club=id;}
            idx[j]=k;
        }
        if(idx[0]>=n && idx[1]>=n && field)continue;
        if(idx[0]>=n||idx[1]>=n||idx[0]==idx[1]||!(m[7]&0x40)||(seen[idx[0]]&(1u<<idx[1])))return 0;
        seen[idx[0]]|=1u<<idx[1];ngames++;
        int x=m[0x1c],y=m[0x1f];
        ch_row *a=rows+idx[0],*b=rows+idx[1];
        a->pts+=x>y?3:x==y;b->pts+=y>x?3:x==y;
        a->gd+=x-y;b->gd+=y-x;a->w+=x>y;b->w+=y>x;a->gf+=x;b->gf+=y;b->away+=y;
    }
    if(ngames!=n*(n-1))return 0;
    if(reg==338 && year==2026)for(unsigned k=0;k<n;k++)if(rows[k].club==140858)rows[k].pts-=3;
    qsort(rows,n,sizeof *rows,ch_cmp);

    if(needed)desempate_sorteio(rows,n,sizeof *rows,ch_cmp,year);
    return 1;
}

static int ch_set_decision(ch_row*,unsigned,int);
static int ch_field(brreg_t* cfg,int year,int games) {
    uint32_t groups[BRREG_GROUPS][BRREG_GROUP_SIZE]={{0}},seed[16],current[16];
    unsigned char* rec=get_rec(67);
    if(!rec||rec_count(rec)!=16)return 0;
    for(unsigned k=0;k<16;k++){
        current[k]=rec_clubs(rec)[k]>>14;
        if(!current[k]||current[k]==0x3ffff||brcup_has(current,k,current[k]))return 0;
    }

    int vigente=1;
    for(int g=0;g<4;g++)for(int j=0;j<4;j++)if(!brcup_has(current,16,cfg->init_ids[g][j]))vigente=0;
    if(year==2026 || vigente){
        for(int g=0;g<4;g++)for(int j=0;j<4;j++){
            uint32_t id=cfg->init_ids[g][j];if(!brcup_has(current,16,id))return 0;groups[g][j]=id;
        }
    }else{
        ch_row top[16],second[16];

        if(!ch_table(67,year-1,NULL,16,top,14) || !ch_table(338,year-1,NULL,16,second,0) ||
           !ch_set_decision(second,1362u,year-1)){
            uint32_t salva[CH_COPA_ORDEM_N];
            if(fl26_swiss_kept_table(CH_COPA_ORDEM,360,salva,CH_COPA_ORDEM_N)!=CH_COPA_ORDEM_N ||
               salva[0]!=(uint32_t)(year-1))return 0;
            for(unsigned k=0;k<16;k++){top[k].club=salva[1+k];second[k].club=salva[17+k];}
        }
        unsigned keep=0;for(unsigned k=0;k<16;k++)if(brcup_has(current,16,top[k].club))seed[keep++]=top[k].club;
        if(keep!=14)return 0;
        if(!brcup_has(current,16,second[0].club))return 0;
        for(unsigned k=0;k<16;k++){
            if(!brcup_has(current,16,second[k].club)||brcup_has(seed,keep,second[k].club))continue;
            if(keep==16)return 0;
            seed[keep++]=second[k].club;
        }
        if(keep!=16 || seed[14]!=second[0].club)return 0;
        for(int g=0;g<4;g++)for(int j=0;j<4;j++)groups[g][j]=seed[ch_pos[g][j]];
    }
    if(games){
        unsigned char* saved=get_rec(CH_COPA_GRUPO);
        if(!saved||rec_count(saved)!=16)return 0;
        for(unsigned k=0;k<16;k++)if(!brcup_has(current,16,rec_clubs(saved)[k]>>14))return 0;
    }
    return brreg_apply_field(cfg,groups);
}

static int ch_semis(const brreg_t* cfg,int year,uint32_t* best) {
    unsigned rank[4];
    unsigned char* saved=get_rec(CH_COPA_GRUPO);
    if(!saved || rec_count(saved)!=16)return 0;
    for(unsigned g=0;g<4;g++){
        ch_row table[4];if(!ch_table(CH_COPA_GRUPO,year,cfg->ids[g],4,table,1))return 0;
        unsigned j=0;while(j<4 && cfg->ids[g][j]!=table[0].club)j++;
        if(j==4)return 0;
        unsigned p=g;while(p && rank[p-1]>ch_pos[g][j]){rank[p]=rank[p-1];best[p]=best[p-1];p--;}
        unsigned k=0;while(k<16 && rec_clubs(saved)[k]>>14!=table[0].club)k++;
        if(k==16)return 0;
        rank[p]=ch_pos[g][j];best[p]=rec_clubs(saved)[k];
        if(!(best[p]>>14)||best[p]==UINT32_MAX)return 0;
    }
    return 1;
}
