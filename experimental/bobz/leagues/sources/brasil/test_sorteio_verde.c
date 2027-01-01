#include <assert.h>
#include <stdio.h>
#include "fl26swiss.c"

#ifdef NDEBUG
#error Ative as assercoes para o ensaio de sorteio.
#endif

int main(void)
{
  const uint16_t regs[]={1001,1005,1004,992,1013,1006,997,1000,1002,998,1016,1008};
  uint32_t a[4][BRREG_GROUP_SIZE], b[4][BRREG_GROUP_SIZE];
  brreg_states_t st={.version=1,.year=2027,.pyramid=123};
  for (unsigned f=0; f<12; f++) {
    st.regs[f]=regs[f]; st.counts[f]=5;
    for (unsigned i=0; i<5; i++) st.ids[f][i]=10000+f*10+i;
  }
  /* A terceira vaga de PA e GO tem origem no RNC mesmo quando o terceiro estadual está disponível. */
  uint32_t excluidos[]={10000,73413,2451,1933};
  uint32_t anterior[4][BRREG_GROUP_SIZE];
  for (unsigned ano=2027; ano<2030; ano++) {
    st.year=ano;
    assert(brreg_build_renewed_field(1020,&st,excluidos,4,0,a));
    assert(brreg_build_renewed_field(1020,&st,excluidos,4,0,b));
    assert(!memcmp(a,b,sizeof a));
    if (ano!=2027) assert(memcmp(a,anterior,sizeof a));
    memcpy(anterior,a,sizeof a);
    for (unsigned bloco=0; bloco<2; bloco++) {
      uint32_t usados[12]; unsigned n=0;
      for (unsigned i=0; i<6; i++) {
        unsigned uf=bloco*6;
        uint32_t x=a[bloco*2][i], y=a[bloco*2+1][i], extra=bloco ? 2468 : 5145;
        if (x==extra || y==extra) {
          assert(i<2 && (x==extra ? y : x)==(bloco ? 10060 : 10001));
        } else if (x==10000+(uf+5)*10 || y==10000+(uf+5)*10) {
          assert(i>=4 && (x==10000+(uf+5)*10 ? y : x)==(bloco ? 10061 : 10002));
        } else {
          assert(x>=10000 && y>=10000 && (x-10000)/10==(y-10000)/10);
          unsigned fed=(x-10000)/10;
          assert(fed>=uf && fed<uf+5 && (fed-uf)/2==i/2);
        }
        assert(!brcup_has(excluidos,4,x) && !brcup_has(excluidos,4,y) && x!=y);
        assert(!brcup_has(usados,n,x) && !brcup_has(usados,n,y));
        usados[n++]=x; usados[n++]=y;
      }
      assert(brcup_has(usados,n,bloco ? 2468 : 5145));
    }
  }
  st.counts[3]=1;
  assert(!brreg_build_renewed_field(1020,&st,excluidos,4,0,b));
  puts("Copa Verde: tres sorteios anuais com RNF, RNC, potes, exclusoes e reproducao da edicao.");
  return 0;
}
