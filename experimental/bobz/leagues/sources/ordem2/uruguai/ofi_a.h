/* OFI 2026, arts. «Segunda etapa» e «Definición de posiciones». */
#define OFI_A 50176u
#define OFI_A_CUP 51200u
#define OFI_PERMANENCIA 0x31u

static int ofi_ordenar_chave(uint32_t *clubes,unsigned n,const brreg_t* cfg,uint8_t kind)
{
    if(!n || n>8) return 0;
    br_row_t rows[8];
    memset(rows,0,sizeof rows);
    for(unsigned i=0;i<n;i++) {rows[i].club=clubes[i];rows[i].pos=i;}
    br_count(rows,n,&cfg->cup,1,cfg->year,cfg->cup,&kind,1,1);
    for(unsigned i=0;i<n;i++) if(rows[i].played!=2)return 0;
    auf_c_sort(rows,n,0);
    for(unsigned i=0;i<n;i++)clubes[i]=rows[i].club;
    return 1;
}

static void ofi_permanencia(brreg_t* cfg,int day)
{
    const brreg_phase_t* quartas=&cfg->phases[1];
    if(day<(int)quartas->first-3 || day>quartas->first)return;
    uint32_t derrotados[8];
    if(!brreg_results(cfg,0,NULL,derrotados) ||
       !ofi_ordenar_chave(derrotados,8,cfg,brreg_phase_kind(cfg,0)))return;
    const uint8_t kind=OFI_PERMANENCIA;
    br_new_edition(cfg->cup,&kind,1,cfg->year,"OFI permanencia");
    uint32_t presentes[2];
    if(!br_round_legs(cfg->cup,kind,cfg->year,2,presentes) || (presentes[0]==3 && presentes[1]==3))return;
    uint32_t clubes[]={derrotados[3],derrotados[0],derrotados[2],derrotados[1]};
    brreg_schedule(cfg->cup,kind,clubes,2,cfg->year,day,quartas->first,quartas->second,
                   cfg->phases[2].first-1,"OFI permanencia");
}

__declspec(dllexport) int fl26_swiss_ofi_qualificados(uint32_t rid,int ano,uint32_t* out,int cap)
{
    if(rid!=OFI_A || !out || cap<10)return 0;
    for(int i=0;i<brreg_count;i++) {
        brreg_t* c=brreg+i;
        if(c->league!=OFI_A || c->cup!=OFI_A_CUP || c->year!=ano)continue;
        brreg_phase_t permanencia={0};permanencia.count=2;permanencia.second=1;
        uint32_t clubes[10];
        if(!brreg_results(c,0,clubes,NULL) ||
           !brreg_kind_results(c,OFI_PERMANENCIA,&permanencia,clubes+8,NULL))return 0;
        for(unsigned i=0;i<10;i++){
            if(!clubes[i] || has_club(clubes,i,clubes[i]))return 0;
        }
        for(unsigned i=0;i<10;i++)out[i]=clubes[i]>>14;
        return 10;
    }
    return 0;
}
