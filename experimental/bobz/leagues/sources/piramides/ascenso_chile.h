/* ANFP, Bases Primera B 2026, arts. 82-86. */
#define CH_B 338u
#define CH_LIGUILLA 720u
#define CH_TITULO 1362u
#define CH_PERMANENCIA 1744u

/* A deciding match is independent of the regular table and of the Liguilla.
   An incomplete, duplicate or mismatched result cannot select a club. */
static uint32_t ch_decision(unsigned reg,int year,uint32_t a,uint32_t b)
{
    uint32_t cap=0,winner=0;
    const unsigned char* pool=br_matches(&cap);
    for(uint32_t i=0;pool && i<cap;i++){
        const unsigned char* m=pool+(size_t)i*MATCH_STRIDE;
        if(*(const uint16_t*)m==0xffff || *(const uint16_t*)(m+4)!=reg || *(const uint16_t*)(m+8)!=year)continue;
        uint32_t h=*(const uint32_t*)(m+0x14)>>14, v=*(const uint32_t*)(m+0x18)>>14;
        if(winner || !(m[7]&0x40) || !((h==a && v==b)||(h==b && v==a)))return 0;
        int delta=(int)m[0x1c]-m[0x1f];
        if(!delta)delta=(int)m[0x1e]-m[0x21];
        if(!delta)return 0;
        winner=delta>0?h:v;
    }
    return winner;
}

/* The first pair in the ranking contains the winner and runner-up. At the
   foot the first of the two survives while the second is relegated. */
static int ch_set_decision(ch_row* pair,unsigned reg,int year)
{
    if(pair[0].pts!=pair[1].pts)return 1;
    uint32_t winner=ch_decision(reg,year,pair[0].club,pair[1].club);
    if(!winner)return 0;
    if(winner==pair[1].club){ch_row swap=pair[0];pair[0]=pair[1];pair[1]=swap;}
    return 1;
}

static int ch_ascenso_config(const brreg_t* cfg)
{
    return cfg->league==CH_B && (cfg->cup==CH_LIGUILLA || cfg->cup==CH_TITULO || cfg->cup==CH_PERMANENCIA);
}

static int ch_ascenso_table(const brreg_t* cfg,int year,br_row_t* ranks)
{
    ch_row rows[16];
    unsigned char* rec=get_rec(CH_B);
    if(!rec || rec_count(rec)!=16 || !ch_table(CH_B,year,NULL,16,rows,8))return 0;
    if(cfg->cup==CH_TITULO && rows[0].pts!=rows[1].pts)return 0;
    if(cfg->cup==CH_PERMANENCIA && (rows[14].pts!=rows[15].pts || !ch_cmp(rows+13,rows+14)))return 0;
    if(cfg->cup==CH_LIGUILLA)ch_set_decision(rows,CH_TITULO,year);
    for(unsigned i=0;i<16;i++){
        unsigned k=0;
        while(k<16 && (rec_clubs(rec)[k]>>14)!=rows[i].club)k++;
        if(k==16)return 0;
        ranks[i]=(br_row_t){.club=rec_clubs(rec)[k],.pos=(int)i,.pts=rows[i].pts};
    }
    return 1;
}

static int ch_ascenso_bye(const br_row_t* order,int year)
{
    return order[0].pts!=order[1].pts || ch_decision(CH_TITULO,year,order[0].club>>14,order[1].club>>14);
}

/* Reads the whole played season without consulting current memberships,
   which may already have moved in the season-end pass. */
__declspec(dllexport) int fl26_swiss_ch_ascenso_order(unsigned year,uint32_t* ranks,int cap)
{
    ch_row rows[16];
    unsigned registered=0;
    for(int i=0;i<brreg_count;i++)registered|=brreg[i].league==CH_B && brreg[i].cup==CH_LIGUILLA;
    if(!registered)return -1;
    if(!ranks || cap<16 || year<2026 || year>2999 ||
       !ch_table(CH_B,year,NULL,16,rows,8) || !ch_set_decision(rows,CH_TITULO,year) ||
       (rows[14].pts==rows[15].pts && !ch_cmp(rows+13,rows+14)) ||
       !ch_set_decision(rows+14,CH_PERMANENCIA,year))return 0;
    for(unsigned i=0;i<16;i++)ranks[i]=rows[i].club;
    return 16;
}
