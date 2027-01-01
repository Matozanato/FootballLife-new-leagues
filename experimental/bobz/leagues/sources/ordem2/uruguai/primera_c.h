/* AUF Primera C. The qualifying series start with 9, 10 and 9 active clubs.
   In the final tournament every club starts from zero. */
#define AUF_C_INICIAL 17408u
#define AUF_C_CHAVE 18432u
#define AUF_C_FINAL 21504u
#define AUF_C_ACESSO 22528u

static int auf_c_pool(const uint32_t* v,int n)
{
    if (!v || n!=23 || v[0]!=AUF_C_INICIAL || v[1]!=AUF_C_FINAL || v[3]!=17) return 0;
    for(unsigned zone=0;zone<3;zone++) for(unsigned j=0;j<6;j++)
        if(v[5+6*zone+j]!=256*zone+j+1) return 0;
    return 1;
}

static int auf_c_better(const br_row_t* a,const br_row_t* b,int relative)
{
    int an=relative && a->played>0?a->played:1, bn=relative && b->played>0?b->played:1;
    if(a->pts*bn!=b->pts*an) return a->pts*bn>b->pts*an;
    if(a->gd*bn!=b->gd*an) return a->gd*bn>b->gd*an;
    if(a->gf*bn!=b->gf*an) return a->gf*bn>b->gf*an;
    return a->pos<b->pos;
}

static void auf_c_sort(br_row_t* rows,unsigned n,int relative)
{
    for(unsigned i=1;i<n;i++) for(unsigned j=i;j && auf_c_better(&rows[j],&rows[j-1],relative);j--) {
        br_row_t x=rows[j-1]; rows[j-1]=rows[j]; rows[j]=x;
    }
}

static uint32_t auf_c_inicial_winner(uint16_t year);
static uint32_t auf_c_seed(unsigned code,const brreg_t* cfg,br_row_t rows[BRREG_GROUPS][BRREG_GROUP_SIZE])
{
    if (cfg->league==AUF_C_FINAL && code==0x1001u) return auf_c_inicial_winner(cfg->year);
    unsigned source=code&0xff00u, rank=code&0xffu;
    if (cfg->league!=AUF_C_INICIAL || cfg->ngroups!=3 ||
        (source!=BRREG_GROUP_LEADERS && source!=BRREG_GROUP_CHALLENGERS) || !rank || rank>3) return 0;
    unsigned place=source==BRREG_GROUP_LEADERS ? 0 : 1;
    br_row_t candidates[3]={rows[0][place],rows[1][place],rows[2][place]};
    auf_c_sort(candidates,3,1);
    return candidates[rank-1].club;
}
