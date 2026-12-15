static int cal_swap_selected(uint32_t* a,int na,uint32_t* b,int nb,const uint32_t* cairam,
                            const uint32_t* subiram,uint32_t* down,uint32_t* up,int n)
{
  if (n<1 || n>15 || na<=n || nb<=n) return 0;
  for (int i=0;i<n;i++) for (int j=0;j<i;j++)
    if (cairam[i]==cairam[j] || subiram[i]==subiram[j]) return 0;
  int ai[15],bi[15];
  for (int k=0;k<n;k++) {
    ai[k]=bi[k]=-1;
    if (!cairam[k] || !subiram[k]) return 0;
    for (int i=0;i<na;i++) {
      uint32_t id=a[i]>>14;
      if (id==subiram[k]) return 0;
      if (id==cairam[k]) {if (ai[k]>=0) return 0; ai[k]=i;}
    }
    for (int i=0;i<nb;i++) {
      uint32_t id=b[i]>>14;
      if (id==cairam[k]) return 0;
      if (id==subiram[k]) {if (bi[k]>=0) return 0; bi[k]=i;}
    }
    if (ai[k]<0 || bi[k]<0) return 0;
  }
  for (int k=0;k<n;k++) {
    down[k]=a[ai[k]];
    up[k]=b[bi[k]];
    a[ai[k]]=up[k];
    b[bi[k]]=down[k];
  }
  return n;
}

static int cal_swap_ids(uint32_t* a,int na,uint32_t* b,int nb,const uint32_t* cairam,
                       const uint32_t* subiram,uint32_t* down,uint32_t* up)
{
  return cal_swap_selected(a,na,b,nb,cairam,subiram,down,up,2);
}
