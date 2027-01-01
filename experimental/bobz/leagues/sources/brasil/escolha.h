/* Decision from the declared closing checkpoint, active only for the complete
   selective standings of the same competition and edition. */
typedef struct {uint16_t year,n;uint32_t serie_d,copa,order[32];} sp_decision_t;
static sp_decision_t sp_decisions[16];
static unsigned sp_decision_count;
__declspec(dllexport) int fl26_join_sp_escolha(const uint32_t* v,int n)
{
    if(!v || n<5 || n>35 || v[0]<2027 || v[0]>2999 || !v[1] || v[1]==v[2] || !v[2])return 0;
    const uint32_t* order=v+3;
    unsigned count=n-3;
    if(!br_ids_valid(order,count) || !brd_contains(order,count,v[1]) || !brd_contains(order,count,v[2]))return 0;
    unsigned i=0;
    while(i<sp_decision_count && sp_decisions[i].year!=v[0])i++;
    if(i==sp_decision_count){if(i==16)return 0;sp_decision_count++;}
    sp_decision_t next={.year=v[0],.n=count,.serie_d=v[1],.copa=v[2]};
    memcpy(next.order,order,count*sizeof *order);sp_decisions[i]=next;
    return count;
}
static const sp_decision_t* sp_choice(unsigned state,unsigned year)
{
    if(br_federations[state].reg!=1015 || br_fed_selective[state]!=72)return NULL;
    const br_order_t* live=&br_selective_order[state];
    for(unsigned i=0;i<sp_decision_count;i++){
        const sp_decision_t* d=&sp_decisions[i];
        if(d->year==year && live->year==year && d->n==live->size &&
           !memcmp(d->order,live->ids,d->n*sizeof *live->ids))return d;
    }
    return NULL;
}
static int sp_available(const sp_decision_t* d,const uint32_t* ids,unsigned count)
{
    return !brd_contains(ids,count,d->serie_d) && !brd_contains(ids,count,d->copa);
}
static int sp_correct(const sp_decision_t* d,const uint32_t* field,int n,int cup)
{
    unsigned want=cup?128:BRD_TEAMS;
    return n==(int)want && brd_contains(field,want,cup?d->copa:d->serie_d) &&
           !brd_contains(field,want,cup?d->serie_d:d->copa);
}
