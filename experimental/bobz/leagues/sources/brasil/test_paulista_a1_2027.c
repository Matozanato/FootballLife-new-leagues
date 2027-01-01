#include <assert.h>
#include <stdint.h>
#include <stdio.h>
static int ano;
#include "fl26swiss.c"

static void reler(uint32_t* out)
{
  for (unsigned i=0;i<196;i++) assert(scanf("%u",out+i)==1);
}

static void conferir(const brgrid_t* grade,const uint32_t* vetor)
{
  assert(grade->reg==1015 && grade->clubs==16 && grade->rounds==8 && grade->count==64);
  for (unsigned i=0;i<64;i++) {
    const brgrid_pair_t* jogo=grade->pairs+i;
    assert(jogo->md+1==vetor[4+3*i] && grade->ids[jogo->home]==vetor[5+3*i] &&
           grade->ids[jogo->away]==vetor[6+3*i]);
  }
}

static uint64_t data_base(uint64_t rid,void* destino)
{
  (void)rid;
  static date_t datas[38];
  unsigned char* ini=(unsigned char*)datas;
  *(vec_t*)destino=(vec_t){ini,ini+sizeof datas,ini+sizeof datas};
  return 123;
}

int main(void)
{
  uint32_t anterior[196],oficial[196],datas[8];
  reler(anterior);reler(oficial);
  for (unsigned i=0;i<8;i++) assert(scanf("%u",datas+i)==1);
  assert(fl26_swiss_brgrid(anterior,196)==64);
  uint32_t base[]={1015,8,9,12,16,19,23,30,37,44};
  assert(fl26_swiss_br_dates(base,sizeof base/sizeof *base)==1);
  g_tramp_date=(void*)data_base;
  for (ano=2026;ano<=2028;ano++) {
    vec_t janela={0};uint64_t resultado=0;
    assert(br_grid_dates(1015,&janela,&resultado) && resultado==123);
    assert(janela.e-janela.b==8*sizeof(date_t));
    conferir(brgrid,ano==2027?oficial:anterior);
    assert(brgrid_count==1);
    for (unsigned i=0;i<8;i++) {
      const date_t* r=(const date_t*)janela.b+i;
      assert(r->day==(ano==2027?datas[i]:base[i+2]));
    }
  }
  pa1_grade(1015,2027);
  conferir(brgrid,oficial);
  assert(fl26_swiss_brgrid(anterior,196)==64);
  pa1_grade(1015,2027);
  conferir(brgrid,oficial);
  pa1_grade(1015,2026);
  conferir(brgrid,anterior);
  puts("Paulistão A1: 64 mandos e oito datas oficiais em 2027. Troca de edição preserva a matriz anterior.");
}
