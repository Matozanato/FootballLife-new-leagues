#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "selecoes_regionais_elenco.h"

static unsigned ler(void)
{
  unsigned valor=0;
  assert(scanf("%u",&valor)==1);
  return valor;
}

static void banco(void)
{
  static uint32_t usado[262144];
  const unsigned setores=ler();
  assert(setores==67);
  for (unsigned i=0;i<setores;i++) {
    unsigned tid=ler(), n=ler();
    sr_atleta atletas[16*45];
    uint64_t lista[SR_LISTA], recarga[SR_LISTA];
    uint32_t salvo[1+2*SR_LISTA];
    assert(tid==80200+i && n>=SR_LISTA && n<=sizeof atletas/sizeof *atletas);
    for (unsigned j=0;j<n;j++) {
      unsigned pid=ler(),goleiro=ler(),procedural=ler(),nivel=ler();
      assert(pid && pid<262144 && goleiro<=1 && procedural<=1 && nivel<=65535);
      assert(!usado[pid]);
      usado[pid]=tid;
      atletas[j]=(sr_atleta){(uint64_t)pid<<32 | (100+j),(uint16_t)nivel,(uint8_t)goleiro,(uint8_t)procedural};
    }
    assert(sr_escolher(atletas,n,lista)==SR_LISTA);
    assert(atletas[0].goleiro && atletas[1].goleiro);
    for (unsigned j=0;j<SR_LISTA;j++) assert(usado[lista[j]>>32]==tid);
    assert(sr_guardar(2026,lista,salvo)==1+2*SR_LISTA);
    assert(sr_recuperar(2026,salvo,1+2*SR_LISTA,recarga)==SR_LISTA);
    assert(memcmp(lista,recarga,sizeof lista)==0);
  }
  printf("Convocação de referência: %u seleções e %u handles conferidos com PlayerAssignment e recarga.\n",
         setores,setores*SR_LISTA);
}

int main(int argc,char** argv)
{
  if (argc==2 && strcmp(argv[1],"--banco")==0) {
    banco();
    return 0;
  }
  assert(argc==1);
  sr_atleta a[24];
  uint64_t lista[SR_LISTA], recuperada[SR_LISTA], antes[SR_LISTA];
  uint32_t salvo[1 + 2*SR_LISTA];
  unsigned char clube[0x690]={0}, selecao[0x690]={0};
  memset(antes,0,sizeof antes);
  for (unsigned i=0;i<24;i++)
    a[i]=(sr_atleta){((uint64_t)(220001+i)<<32) | (120+i), (uint16_t)(900+i), i<3, i==23};
  a[4].handle=a[3].handle;
  assert(sr_escolher(a,24,lista)==SR_LISTA);
  assert(lista[0]>>32==220003 && lista[1]>>32==220002);
  for (unsigned i=0;i<SR_LISTA;i++)
    for (unsigned j=0;j<i;j++) assert(lista[i]>>32!=lista[j]>>32);
  memcpy(antes,lista,sizeof antes);
  const uint64_t saiu=lista[2];
  assert(saiu>>32==220023);
  for (unsigned i=0;i<24;i++) if (a[i].handle==saiu) a[i].handle=0;
  assert(sr_escolher(a,24,lista)==SR_LISTA && lista[2]!=saiu);
  assert(sr_guardar(2026,antes,salvo)==1+2*SR_LISTA);
  assert(!sr_recuperar(2027,salvo,1+2*SR_LISTA,recuperada));
  assert(!sr_recuperar(2026,salvo,2*SR_LISTA,recuperada));
  assert(sr_recuperar(2026,salvo,1+2*SR_LISTA,recuperada)==SR_LISTA);
  assert(memcmp(antes,recuperada,sizeof antes)==0);
  selecao[0x426]=0x80;
  assert(sr_gravar_elenco(selecao,recuperada,SR_LISTA));
  assert(selecao[0x426]==(0x80|SR_LISTA) && clube[0x426]==0);
  assert(memcmp(selecao+0x14c,antes,sizeof antes)==0);
  assert(!sr_gravar_elenco(selecao,recuperada,SR_LISTA-1));
  assert(sr_escolher(a,10,lista)==0);
  puts("Convocação mantém handles originais, troca atleta antes do corte, congela após o corte e restaura só a seleção.");
}
