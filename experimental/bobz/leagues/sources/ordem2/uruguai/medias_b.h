/* AUF B/C. Both earned C places precede every other qualifier. Historic
   averages are computed with integer numerators and real game counts. */
#define AUF_B_REG 345
#define AUF_B_SIZE 14
typedef struct { uint32_t id; uint16_t points, games; } auf_season_row_t;
static int auf_season_store(int year, auf_season_row_t *rows, int save);
#include "auf_b_abertura.h"

static int auf_b_current(int year,auf_season_row_t* stats,uint32_t* handles)
{
    uint32_t capacity=0;
    const unsigned char* matches=br_matches(&capacity);
    unsigned n=0,games=0;
    uint8_t duels[AUF_B_SIZE][AUF_B_SIZE]={0};
    memset(stats,0,AUF_B_SIZE*sizeof *stats);
    for(unsigned i=0;matches && i<capacity;i++) {
        const unsigned char* m=matches+(size_t)i*MATCH_STRIDE;
        if(*(const uint16_t*)m==0xffff || *(const uint16_t*)(m+4)!=AUF_B_REG ||
           *(const uint16_t*)(m+8)!=year)continue;
        if(!(m[7]&0x40))return 0;
        uint32_t pair[2]={*(const uint32_t*)(m+0x14),*(const uint32_t*)(m+0x18)};
        unsigned pos[2], score[2]={m[0x1c],m[0x1f]};
        for(unsigned p=0;p<2;p++) {
            uint32_t id=pair[p]>>14;
            if(!id || id==0x3ffffu)return 0;
            unsigned k=0;
            while(k<n && stats[k].id!=id)k++;
            if(k==n) { if(n==AUF_B_SIZE)return 0;stats[n++].id=id;handles[k]=pair[p]; }
            pos[p]=k;
            stats[k].games++;
            stats[k].points+=score[p]>score[1-p]?3:score[p]==score[1-p];
        }
        if(pos[0]==pos[1] || duels[pos[0]][pos[1]]++)return 0;
        games++;
    }
    return n==AUF_B_SIZE && games==n*(n-1);
}
static int auf_b_rank(int year,uint32_t* clubs,uint8_t* played)
{
    auf_season_row_t current[AUF_B_SIZE],saved[AUF_B_SIZE];
    uint32_t handles[AUF_B_SIZE],old_handles[AUF_B_SIZE];
    if(!auf_b_current(year,current,handles))return 0;
    const auf_season_row_t* previous=saved;
    if(!auf_b_current(year-1,saved,old_handles) && !auf_season_store(year-1,saved,0)) {
        if(year==2027) previous=auf_b_2026;
        else if(year==2026) previous=auf_b_2025;
        else {
            previous=NULL;
            logf("AUF Segunda %d: no unique previous edition, using current points per game provisionally",year);
        }
    }
    if(!auf_season_store(year,current,1))logf("AUF Segunda %d: complete edition is available in the match table only",year);
    br_row_t average[AUF_B_SIZE]={0};
    for(int i=0;i<AUF_B_SIZE;i++) {
        average[i]=(br_row_t){.club=handles[i],.pts=current[i].points,.played=current[i].games,.pos=i};
        for(int j=0;previous && j<AUF_B_SIZE;j++)if(previous[j].id==current[i].id) {
            average[i].pts+=previous[j].points;average[i].played+=previous[j].games;break;
        }
    }
    auf_c_sort(average,AUF_B_SIZE,1);
    /* An exact tie across the relegation boundary needs a federation decision. */
    int cut=AUF_B_SIZE-2;
    if(average[cut-1].pts*average[cut].played==average[cut].pts*average[cut-1].played)return 0;
    for(int i=0;i<AUF_B_SIZE;i++){clubs[i]=average[i].club;played[i]=current[0].games;}
    return AUF_B_SIZE;
}
__declspec(dllexport) int fl26_swiss_auf_table(uint16_t reg,int year,uint32_t* clubs,uint8_t* played,int capacity)
{
    if((reg!=AUF_B_REG && reg!=AUF_C_INICIAL) || year<2026)return -1;
    if(!clubs || !played || capacity<AUF_B_SIZE)return 0;
    if(reg==AUF_B_REG)return auf_b_rank(year,clubs,played);
    uint32_t promoted[2];
    if(fl26_swiss_auf_c_acessos(year,promoted,2)!=2)return 0;
    for(int i=0;i<brreg_count;i++) {
        brreg_t cfg=brreg[i];
        if(cfg.league!=reg || cfg.cup!=AUF_C_CHAVE || !brreg_in_year(&cfg,year))continue;
        br_row_t groups[BRREG_GROUPS][BRREG_GROUP_SIZE],rows[BRREG_GROUP_SIZE];
        cfg.year=(uint16_t)year;
        int n=brreg_tables(&cfg,year,groups,rows);
        if(n<3 || n>capacity)return 0;
        int placed=0;
        for(int first=0;first<3;first++)for(int j=0;j<n;j++) {
            uint32_t id=rows[j].club>>14;
            if(first<2 ? id!=promoted[first] : (id==promoted[0] || id==promoted[1]))continue;
            if(!rows[j].played || (first<2 && placed!=first))return 0;
            clubs[placed]=rows[j].club;played[placed++]=(uint8_t)rows[j].played;
        }
        return placed==n?n:0;
    }
    return 0;
}
