static int apf_interligas_id_clube(uint32_t id)
{
  return id && id<0x40000u && (id<190200u || id>=190267u);
}

static int apf_impar_trocar(uint32_t inter[16],uint32_t* metro,int* n,uint32_t ufi[14],
                            const uint32_t proxima_ufi[14],const uint32_t d[8],unsigned fora,int ano)
{
  if (ano<2028 || (ano&1) || *n<16 || *n>21 || fora>7 || (d[3]!=d[1] && d[3]!=d[2])) return 0;
  if (!apf_interligas_id_clube(d[7])) return 0;
  uint32_t id[8];
  for(unsigned i=0;i<8;i++) {
    if(!d[i] || d[i]>=0x40000u) return 0;
    for(unsigned j=0;j<i;j++) if(d[i]==d[j] && i!=3) return 0;
    id[i]=d[i]<<14;
  }
  const int campeao=club_find(metro,*n,id[0]),vice=club_find(metro,*n,id[1]);
  if (campeao<0 || vice<0 || club_find(ufi,14,id[2])<0 || club_find(inter,16,id[7])>=0 ||
      club_find(metro,*n,id[7])>=0) return 0;
  uint32_t a[16],b[21];int nb=0;
  memcpy(a,inter,sizeof a);
  for(int i=0;i<*n;i++) if(i!=campeao && (d[3]!=d[1] || i!=vice)) b[nb++]=metro[i];
  for(unsigned i=0;i<3;i++) {
    int pos=club_find(inter,16,id[4+i]);
    if (pos<0 || club_find(metro,*n,id[4+i])>=0 || club_find(ufi,14,id[4+i])>=0) return 0;
    int inscrito=club_find(proxima_ufi,14,id[4+i])>=0;
    if (inscrito!=!!(fora&(1u<<i))) return 0;
    if (!inscrito) {
      if (nb==21) return 0;
      b[nb++]=inter[pos];
    }
    a[pos]=i==0?id[0]:i==1?id[3]:id[7];
  }
  if(nb<16 || (d[3]==d[1] && club_find(proxima_ufi,14,id[2])<0)) return 0;
  for(unsigned i=0;i<16;i++) if(!a[i] || club_find(a,i,a[i])>=0 || club_find(b,nb,a[i])>=0) return 0;
  for(int i=0;i<nb;i++) if(!b[i] || club_find(b,i,b[i])>=0) return 0;
  for(unsigned i=0;i<14;i++) {
    uint32_t t=proxima_ufi[i];
    if(!(t>>14) || club_find(proxima_ufi,i,t)>=0 || club_find(a,16,t)>=0 || club_find(b,nb,t)>=0) return 0;
  }
  memcpy(inter,a,sizeof a);memcpy(metro,b,(size_t)nb*sizeof *b);
  memcpy(ufi,proxima_ufi,14*sizeof *ufi);*n=nb;
  return 1;
}
