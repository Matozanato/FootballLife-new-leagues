/* Reconcile exactly two promotion slots after the native mover has written
   them. A possible third-tier promotion/relegation was already applied. */
static int ch_chain_swaps(const uint32_t* old,int nold,const uint32_t* upper,int nu,
                          const uint32_t* lower,int nl,uint32_t winner,int wrong[2],int missing[2])
{
    if(nold!=16 || nu!=16 || nl!=16 || !winner || same_club(winner,old[0]) || !in_list(old+1,7,winner))return -1;
    uint32_t target[2]={old[0],winner};
    int changes=0,count=0,need=0;
    for(int k=0;k<nu;k++){
        if(!upper[k] || in_list(upper,k,upper[k]) || in_list(lower,nl,upper[k]))return -1;
        if(!in_list(old,nold,upper[k]))continue;
        if(++count>2)return -1;
        if(!in_list(target,2,upper[k]))wrong[changes++]=k;
    }
    for(int k=0;k<nl;k++){
        if(!lower[k] || in_list(lower,k,lower[k]))return -1;
        if(in_list(target,2,lower[k]))missing[need++]=k;
    }
    return count==2 && changes==need?changes:-1;
}
static void ch_chain_apply(poff_t* p,unsigned char* blk)
{
    int ku=gl_find(p->up),kl=gl_find(p->low);
    if(!blk || ku<0 || kl<0 || !(g_gl[ku].seen&1) || !p->w)return;
    uint32_t lu[MAX_CLUBS],ll[MAX_CLUBS];
    int nu=reg_list(p->up,lu),nl=reg_list(p->low,ll);
    int wrong[2],missing[2];
    int n=ch_chain_swaps(g_gl[kl].stand,g_gl[kl].nstand,lu,nu,ll,nl,p->w,wrong,missing);
    if(n<=0)return;
    club_fn club=(club_fn)(uintptr_t)(g_base+CLUB_RVA);
    unsigned char* top[2],*bottom[2];
    for(int i=0;i<n;i++){
        top[i]=club(blk,lu[wrong[i]]);bottom[i]=club(blk,ll[missing[i]]);
        if(!top[i] || !bottom[i])return;
    }
    for(int i=0;i<n;i++){
        uint32_t h=lu[wrong[i]],slot=lay_slot(top[i]);
        lu[wrong[i]]=ll[missing[i]];ll[missing[i]]=h;
        lay_set_slot(top[i],lay_slot(bottom[i]));lay_set_slot(bottom[i],slot);
    }
    uint64_t fu=g_gl[ku].flag,fl=g_gl[kl].seen&1?g_gl[kl].flag:fu;
    write_list(p->up,lu,nu,fu);write_list(p->low,ll,nl,fl);g_stat[1]++;
}
