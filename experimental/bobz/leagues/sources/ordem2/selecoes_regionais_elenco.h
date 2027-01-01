#include <stdlib.h>

#define SR_LISTA 18

typedef struct { uint64_t handle; uint16_t nivel; uint8_t goleiro,procedural; } sr_atleta;

static int sr_comparar(const void* a, const void* b)
{
  const sr_atleta* x=a; const sr_atleta* y=b;
  if (x->goleiro!=y->goleiro) return (int)y->goleiro-x->goleiro;
  if (x->procedural!=y->procedural) return (int)x->procedural-y->procedural;
  if (x->nivel!=y->nivel) return (int)y->nivel-x->nivel;
  uint32_t p=(uint32_t)(x->handle>>32),q=(uint32_t)(y->handle>>32);
  return (p>q)-(p<q);
}

static unsigned sr_escolher(sr_atleta* a,unsigned n,uint64_t out[SR_LISTA])
{
  qsort(a,n,sizeof *a,sr_comparar);
  unsigned escolhidos=0,goleiros=0;
  for (unsigned i=0;i<n && escolhidos<SR_LISTA;i++) {
    uint32_t pid=(uint32_t)(a[i].handle>>32);
    if (!pid || (a[i].goleiro && goleiros==2)) continue;
    if (!a[i].goleiro && goleiros!=2) return 0;
    unsigned j=0;
    while (j<escolhidos && (uint32_t)(out[j]>>32)!=pid) j++;
    if (j!=escolhidos) continue;
    out[escolhidos++]=a[i].handle;
    goleiros+=a[i].goleiro;
  }
  return escolhidos==SR_LISTA?escolhidos:0;
}

static unsigned sr_guardar(unsigned ano,const uint64_t elenco[SR_LISTA],uint32_t* dados)
{
  dados[0]=ano;
  for (unsigned i=0;i<SR_LISTA;i++) {
    dados[1+2*i]=(uint32_t)elenco[i];
    dados[2+2*i]=(uint32_t)(elenco[i]>>32);
  }
  return 1+2*SR_LISTA;
}

static unsigned sr_recuperar(unsigned ano,const uint32_t* dados,unsigned n,uint64_t elenco[SR_LISTA])
{
  if (n!=1+2*SR_LISTA || dados[0]!=ano) return 0;
  for (unsigned i=0;i<SR_LISTA;i++) {
    uint32_t pid=dados[2+2*i];
    if (!pid) return 0;
    for (unsigned j=0;j<i;j++) if (elenco[j]>>32==pid) return 0;
    elenco[i]=(uint64_t)pid<<32 | dados[1+2*i];
  }
  return SR_LISTA;
}

static int sr_gravar_elenco(unsigned char* time,const uint64_t* elenco,unsigned n)
{
  if (!time || n!=SR_LISTA) return 0;
  unsigned antigo=time[0x426]&0x7f;
  if (antigo>91) return 0;
  memcpy(time+0x14c,elenco,n*sizeof *elenco);
  if (antigo>n) memset(time+0x14c+n*sizeof *elenco,0,(antigo-n)*sizeof *elenco);
  time[0x426]=(uint8_t)((time[0x426]&0x80)|n);
  return 1;
}
