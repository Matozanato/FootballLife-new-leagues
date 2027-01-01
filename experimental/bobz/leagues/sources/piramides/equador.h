/* LigaPro Ecuador. All fixtures and deductions are limited to their league and edition. */
static uint16_t ec_fonte(uint32_t reg)
{
    switch(reg) {
        case 7168: case 9216: case 11264: return 224;
        case 13312: case 15360: return 341;
        default: return 0;
    }
}

static int ec_ativo(uint16_t fonte,unsigned ano)
{
    return fonte == 224 ? ano == 2026 : fonte == 341 && ano >= 2026;
}

/* Points, goal difference, goals for, away goals, head-to-head points.
   A remaining tie needs the league's public draw. */
static int ec_ordem(br_row_t* rows,unsigned size,uint16_t source,uint16_t group,int year)
{
    int away[16]={0}, head[16][16]={{0}};
    uint16_t regs[2]={source,group};
    if (!size || size>16) return 0;
    br_count(rows,size,regs,group?2:1,year,0,NULL,0,1);
    uint32_t count=0;
    const unsigned char* table=br_matches(&count);
    for(uint32_t k=0;table && k<count;k++) {
        const unsigned char* m=table+(size_t)k*MATCH_STRIDE;
        uint16_t rid=*(const uint16_t*)(m+4);
        if (*(const uint16_t*)m==UINT16_MAX || !(m[7]&0x40) || *(const uint16_t*)(m+8)!=year ||
            (rid!=source && (!group || rid!=group))) continue;
        unsigned h=size, a=size;
        for(unsigned i=0;i<size;i++) {
            if(same_club(rows[i].club,*(const uint32_t*)(m+0x14))) h=i;
            if(same_club(rows[i].club,*(const uint32_t*)(m+0x18))) a=i;
        }
        int x=m[0x1c], y=m[0x1f];
        if(a<size) away[a]+=y;
        if(h<size && a<size && rid==(group?group:source)) {
            head[h][a]+=x>y?3:x==y; head[a][h]+=y>x?3:x==y;
        }
    }
    for(unsigned i=0;i<size;i++) {
        rows[i].pos=i;
        if (source==341 && year==2026) {
            unsigned club=rows[i].club>>14;
            if (club==73494 || club==73495) rows[i].pts-=3;
            if (club==73496 || club==73490) rows[i].pts-=6;
        }
    }
    for(unsigned i=1;i<size;i++) for(unsigned j=i;j>0;j--) {
        const br_row_t *a=&rows[j], *b=&rows[j-1];
        int cmp=a->pts-b->pts;
        if (!cmp) cmp=a->gd-b->gd;
        if (!cmp) cmp=a->gf-b->gf;
        if (!cmp) cmp=away[a->pos]-away[b->pos];
        if (cmp<=0) break;
        br_row_t tmp=rows[j];rows[j]=rows[j-1];rows[j-1]=tmp;
    }
    for(unsigned first=0;first<size;) {
        unsigned end=first+1;
        while(end<size && rows[end].pts==rows[first].pts && rows[end].gd==rows[first].gd &&
              rows[end].gf==rows[first].gf && away[rows[end].pos]==away[rows[first].pos]) end++;
        int points[16]={0};
        for(unsigned i=first;i<end;i++) for(unsigned j=first;j<end;j++)
            points[rows[i].pos]+=head[rows[i].pos][rows[j].pos];
        for(unsigned i=first+1;i<end;i++) for(unsigned j=i;j>first &&
            points[rows[j].pos]>points[rows[j-1].pos];j--) {
            br_row_t tmp=rows[j];rows[j]=rows[j-1];rows[j-1]=tmp;
        }
        for(unsigned i=first+1;i<end;i++)
            if(points[rows[i].pos]==points[rows[i-1].pos]) return 0;
        first=end;
    }
    return size;
}
