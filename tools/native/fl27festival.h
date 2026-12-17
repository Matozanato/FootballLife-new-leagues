#ifndef FL27_FESTIVAL_H
#define FL27_FESTIVAL_H

static const uint8_t festival_path[6][32]={
  {3,2,19,26,11,14,27,9,5,10,21,29,16,22,7,30,4,6,20,8,12,17,28,25,31,13,23,0,18,24,1,15},
  {1,21,24,20,13,31,11,29,6,27,0,7,17,9,16,4,2,23,30,25,14,3,12,26,10,28,5,8,22,15,18,19},
  {0,18,15,10,3,28,12,30,25,22,6,23,7,1,16,5,9,19,20,13,4,31,14,21,29,26,11,27,8,2,17,24},
  {15,11,7,31,29,20,27,6,9,14,23,19,1,22,3,17,26,12,10,13,0,21,30,8,25,16,24,2,4,28,5,18},
  {31,10,19,3,9,24,5,20,13,22,0,12,17,29,7,25,2,14,26,11,15,28,6,21,4,23,1,16,18,30,8,27},
  {19,255,11,13,25,1,17,28,6,255,15,22,3,9,20,29,5,255,12,14,2,7,18,30,24,0,16,23,4,10,27,31}
};

static uint16_t festival_group(int letter)
{
  static const uint8_t index[32]={0,1,2,3,4,5,6,7,30,8,9,10,11,12,13,14,15,16,17,18,19,31,20,21,22,23,29,24,25,26,27,28};
  int g=index[letter];
  return (uint16_t)(3831+(g>=29?4:g/8)+1024*(1+(g>=29?g-29:g%8)));
}

static uint16_t festival_reg(int tier,int round,int start)
{
  if (start<4) return (uint16_t)(764+tier);
  if (start<8) return (uint16_t)(770+2*tier+(start-4)/2);
  return (uint16_t)(787+13*tier+(start-8)/2+(start>16 || (start==16 && round>1)));
}

typedef int (*festival_play_fn)(int,int,int,uint32_t*,int,uint32_t*);

static int festival_round(int tier,int round,const uint32_t* in,uint32_t* out,festival_play_fn play)
{
  int width=32>>round, half=width/2;
  memset(out,0,32*sizeof *out);
  int complete=1;
  for (int start=0;start<32;start+=width) {
    uint32_t field[32], winners[16]={0};
    int n=0;
    for (int j=0;j<width;j+=2) {
      uint32_t a=in[start+j],b=in[start+j+1];
      if (a && b) { field[n++]=a; field[n++]=b; }
    }
    if (n && !play(tier,round,start,field,n,winners)) { complete=0; continue; }
    int match=0;
    for (int j=0;j<half;j++) {
      uint32_t a=in[start+2*j],b=in[start+2*j+1];
      if (!a || !b) { out[start+j]=a?a:b; continue; }
      uint32_t w=winners[match++];
      if (w!=a && w!=b) return 0;
      out[start+j]=w;
      out[start+half+j]=w==a?b:a;
    }
  }
  return complete;
}

#endif
