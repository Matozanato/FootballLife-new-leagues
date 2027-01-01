/* Chilean season-end places. Dispatched only for the configured seven-team
   Liguilla; the four-team format of an older world retains its own path. */
static unsigned ch_closing_year(void)
{
    unsigned char* b=block();
    if(!b)return 0;
    int d=*(const uint16_t*)(b+lay_today()),y=*(const uint16_t*)(b+lay_today()+8);
    return d<60 && y>2026?(unsigned)(y-1):d>=300 && d<365?(unsigned)y:0;
}
static int ch_chain_order(uint16_t rid,uint32_t* out)
{
    if(rid!=338)return -1;
    HMODULE mod=GetModuleHandleA("fl26brasil.dll");
    typedef int (*order_fn)(unsigned,uint32_t*,int);
    order_fn get=mod?(order_fn)(void*)GetProcAddress(mod,"fl26_swiss_ch_ascenso_order"):NULL;
    if(!get)return -1;
    uint32_t ids[16];int n=get(ch_closing_year(),ids,16);
    if(n!=16)return n<0?-1:0;
    for(int i=0;i<16;i++)out[i]=ids[i]<<14;
    return n;
}
static uint32_t ch_chain_winner(void)
{
    HMODULE mod=GetModuleHandleA("fl26brasil.dll");
    typedef uint32_t (*winner_fn)(unsigned);
    winner_fn read=mod?(winner_fn)(void*)GetProcAddress(mod,"fl26_swiss_ch_liguilla_winner"):NULL;
    return read?read(ch_closing_year())<<14:0;
}
