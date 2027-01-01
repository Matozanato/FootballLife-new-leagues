/* A complete saved field is authoritative. Bootstrap only an unopened edition. */
enum { FIELD_BLOCKS_MAX=128, FIELD_BLOCKS_PER_COMP=64, FIELD_BLOCK_CLUBS=32 };
typedef struct {
    uint16_t cid, year, reg;
    uint8_t start, size, total;
    uint32_t ids[FIELD_BLOCK_CLUBS];
} field_block_t;
static field_block_t field_blocks[FIELD_BLOCKS_MAX];
static unsigned field_block_count;

__declspec(dllexport) int fl26_join_field_block(const uint32_t* v,int n)
{
    if (!v || n<8 || !v[0] || v[0]>1023 || v[1]<2026 || v[1]>2999 ||
        !v[2] || v[2]>=65535 || !v[3] || v[3]>255 || v[4]<2 ||
        v[4]>FIELD_BLOCK_CLUBS || v[5]>255 || v[3]+v[4]-1>v[5] || n!=6+(int)v[4]) return 0;
    for (unsigned k=0;k<v[4];k++) {
        if (!v[6+k] || v[6+k]>262143) return 0;
        for (unsigned j=0;j<k;j++) if (v[6+j]==v[6+k]) return 0;
    }
    unsigned same_comp=0;
    for (unsigned i=0;i<field_block_count;i++) {
        const field_block_t* b=field_blocks+i;
        if (b->year!=v[1]) continue;
        if (b->reg==v[2]) return b->cid==v[0] && b->start==v[3] && b->size==v[4] &&
            b->total==v[5] && !memcmp(b->ids,v+6,b->size*sizeof *v) ? b->size:0;
        if (b->cid!=v[0]) continue;
        same_comp++;
        if (b->total!=v[5] || (b->start<v[3]+v[4] && v[3]<b->start+b->size)) return 0;
        for (unsigned j=0;j<b->size;j++) for (unsigned k=0;k<v[4];k++)
            if (b->ids[j]==v[6+k]) return 0;
    }
    if (field_block_count>=FIELD_BLOCKS_MAX || same_comp>=FIELD_BLOCKS_PER_COMP) return 0;
    field_block_t* b=field_blocks+field_block_count++;
    b->cid=v[0]; b->year=v[1]; b->reg=v[2]; b->start=v[3]; b->size=v[4]; b->total=v[5];
    memcpy(b->ids,v+6,b->size*sizeof *v);
    return b->size;
}

static void field_store(unsigned reg,unsigned n,uint32_t* handles)
{
    unsigned char* rec=(unsigned char*)find_record((uint16_t)reg);
    uint32_t* count=(uint32_t*)(rec+0x30c);
    *count=(*count & ~0x7fu) | n;
    vec32_t list={handles,handles+n,handles+CAL_MAXCLUBS};
    ((setclubs_fn)(uintptr_t)(g_base+SETCLUBS_RVA))((uint16_t)reg,&list,1);
}

static int field_open(const field_block_t* trigger)
{
    const field_block_t* blocks[FIELD_BLOCKS_PER_COMP];
    uint32_t prior[FIELD_BLOCKS_PER_COMP][CAL_MAXCLUBS],next[FIELD_BLOCKS_PER_COMP][CAL_MAXCLUBS];
    uint32_t physical[255]={0},seen[255];
    unsigned sizes[FIELD_BLOCKS_PER_COMP],used=0,filled=0,found=0;
    int complete=1;
    for (unsigned i=0;i<field_block_count;i++) {
        const field_block_t* b=field_blocks+i;
        if (b->cid!=trigger->cid || b->year!=trigger->year) continue;
        if (used==FIELD_BLOCKS_PER_COMP) return 0;
        blocks[used++]=b;
        memcpy(physical+b->start-1,b->ids,b->size*sizeof *physical);
        filled+=b->size;
    }
    if (filled!=trigger->total) return 0;
    for (unsigned i=0;i<used;i++) {
        const field_block_t* b=blocks[i];
        int n=cal_list(b->reg,prior[i]);
        if (n<0 || n>=CAL_MAXCLUBS) return 0;
        sizes[i]=(unsigned)n;
        if ((unsigned)n!=b->size) complete=0;
        for (int j=0;j<n;j++) {
            unsigned id=prior[i][j]>>14;
            if (!id || found>=trigger->total) { complete=0; continue; }
            for (unsigned k=0;k<found;k++) if (seen[k]==id) complete=0;
            seen[found++]=id;
        }
    }
    if (complete) return 0;
    for (unsigned i=0;i<used;i++) {
        const field_block_t* b=blocks[i];
        if (league_matches(b->reg)!=0) return 0;
        int own_prefix=1,physical_prefix=1;
        for (unsigned j=0;j<sizes[i];j++) {
            unsigned id=prior[i][j]>>14;
            own_prefix&=j<b->size && id==b->ids[j];
            physical_prefix&=j<trigger->total && id==physical[j];
        }
        if (!own_prefix && !physical_prefix) return 0;
        for (unsigned j=0;j<b->size;j++) {
            uint32_t id=b->ids[j];
            next[i][j]=club_handle(id<<14,1);
            if (!next[i][j] || (next[i][j]>>14)!=id) return 0;
        }
    }
    for (unsigned i=0;i<used;i++) {
        const field_block_t* b=blocks[i];
        uint32_t check[CAL_MAXCLUBS];
        field_store(b->reg,b->size,next[i]);
        if (cal_list(b->reg,check)==b->size && !memcmp(check,next[i],b->size*sizeof *check)) continue;
        for (unsigned j=0;j<=i;j++) field_store(blocks[j]->reg,sizes[j],prior[j]);
        return 0;
    }
    return (int)filled;
}

static void seed_field_blocks(uint16_t reg)
{
    for (unsigned i=0;i<field_block_count;i++) {
        const field_block_t* b=field_blocks+i;
        if (b->reg!=reg) continue;
        int date=game_date();
        if (date>=0 && date/365==b->year) {
            int n=field_open(b);
            if (n) logf("fieldblock: opened %d clubs of competition %u in %u",n,b->cid,b->year);
            return;
        }
    }
}
