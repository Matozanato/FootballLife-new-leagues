#include <assert.h>
#include "fl26swiss.c"

static void test_grid_and_dates(void) {
    uint32_t grid[]={1024,2|BRGRID_RETURN,2,2,1,99001,99002,2,99002,99001};
    assert(fl26_swiss_brgrid(grid,10)==2);
    assert(fl26_swiss_brgrid(grid,10)==2 && brgrid_count==1);
    grid[1]=2;
    assert(!fl26_swiss_brgrid(grid,10));
    grid[1]|=BRGRID_RETURN;
    grid[7]=1;
    assert(!fl26_swiss_brgrid(grid,10));
    assert(brgrid_count==1 && brgrid[0].rounds==2);
    uint32_t days[]={2042,2048,99001,99002,12,17,2048,99001,99002,12,18};
    assert(fl26_swiss_br_fixture_days(days,6)==1);
    assert(!fl26_swiss_br_fixture_days(days,11));
    assert(br_fixture_count==1);
    days[9]=364;
    assert(fl26_swiss_br_fixture_days(days,11)==2);
    days[9]=365;
    assert(!fl26_swiss_br_fixture_days(days,11));
    assert(br_fixture_count==2);
    puts("Grid registration, replay and fixture validation passed");
}

static void test_continental(void) {
    uint16_t plan[12+27*6]={3,QA_CCC_KO,QA_CCC_PRE,1,35,42,1,301,0,0,28,0};
    unsigned n=12;
    for(unsigned i=0;i<27;i++) {
        plan[n++]=i<5;
        plan[n++]=1;
        plan[n++]=0;
        plan[n++]=0;
        plan[n++]=0;
        plan[n++]=i+1;
    }
    cq_config config;
    assert(qa_ccc_parse(plan,n)==1);
    plan[n-1]=1;
    assert(!qa_ccc_parse(plan,n));
    plan[n-1]=27;
    assert(cq_parse(&config,plan,n));
    uint32_t field[27], winners[11], next[16];
    cq_source *source=&config.source[0];
    source->status=2;
    assert(cq_resolve(&config,field)==-1);
    source->status=1;
    source->n=28;
    for(unsigned i=0;i<28;i++) source->club[i]=(99001u+i)<<14;
    source->club[26]=source->club[0];
    assert(cq_resolve(&config,field)==1);
    assert(field[26]==source->club[27]);
    int scheduled[11], pending[11]={0};
    for(int i=0;i<11;i++) {scheduled[i]=2; winners[i]=field[5+2*i];}
    assert(cq_handover(field,field+5,scheduled,pending,winners,next));
    assert(next[0]==field[5] && next[1]==field[0] && next[15]==field[25]);
    pending[2]=1;
    assert(!cq_handover(field,field+5,scheduled,pending,winners,next));
    pending[2]=0; winners[2]=field[0];
    assert(!cq_handover(field,field+5,scheduled,pending,winners,next));
    for(int year=2040;year<2140;year++) {
        int edition=365*year+300;
        assert(cq_edition_fill(edition+90,300)==edition);
        assert(cq_edition_day(edition,35)==edition+100);
        assert(cq_snapshot_valid(field,27,edition+10,edition+90,edition,35));
        assert(!cq_snapshot_valid(field,27,edition+100,edition+101,edition,35));
    }
    puts("27 places, duplicate fallback, 11 preliminary ties and 100 edition boundaries passed");
}
static int inspect_grid(void) {
    uint32_t v[4+3*BRGRID_PAIRS];
    unsigned n=0;
    char token[32];
    while (scanf("%31s",token)==1) {
        if (n>=sizeof v/sizeof *v || strlen(token)>10 ||
            strspn(token,"0123456789")!=strlen(token)) return 2;
        unsigned long long word=strtoull(token,NULL,10);
        if (word>UINT32_MAX) return 2;
        v[n++]=(uint32_t)word;
    }
    int games=fl26_swiss_brgrid(v,(int)n);
    if (games<=0 || brgrid_count!=1) return 3;
    const brgrid_t* g=&brgrid[0];
    puts("regulation,round,home,away,leg");
    for (int i=0;i<games;i++) {
        const brgrid_pair_t* pair=&g->pairs[i];
        printf("%u,%u,%u,%u,%u\n",(unsigned)g->reg,(unsigned)pair->md+1,
               g->ids[pair->home],g->ids[pair->away],(unsigned)pair->leg+1);
    }
    return 0;
}
int main(int argc,char** argv) {
    if (argc==2 && !strcmp(argv[1],"--grid")) return inspect_grid();
    if (argc!=1) return 2;
    uint16_t reg=1024;
    assert(fl26_swiss_install(0,&reg,1)==9);
    assert(fl26_brasil_install_layer(0)==9);
    for(unsigned i=0;i<18;i++) assert(ofi_depto(ofi_departamentais[i])==i+1);
    test_grid_and_dates();
    test_continental();
    return 0;
}
