#define main testar_manifesto_original
#include "test_interior_chaves.c"
#undef main

static int rl,fl;

int teste_direitos(unsigned tipo,int ano,uint32_t* out,int cap)
{
  return (tipo?fl:rl)?direitos(tipo,ano,out,cap):0;
}

static void reiniciar(uint32_t* fisico,uint32_t* regional_fisico,unsigned n)
{
  memset(regs,0,sizeof regs);
  memset(rounds,0,sizeof rounds);
  memset(pool,0,sizeof pool);
  memset(ti_edicao,0,sizeof ti_edicao);
  qtd=0;g_nfinal=0;g_ncupwin=0;g_year_off=0;g_last_day=-1;
  g_st_off=g_st_day=-0x7fffffff;g_st_user=0;g_st_busy=0;
  rl=fl=0;
  g_new_career=1;g_built_gdate=2027*365;
  year_test=2027;day_test=87;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  for(unsigned g=0;g<4;g++) {
    *(uint32_t*)(regs[g]+0x80)=TI_CID;
    *(uint32_t*)(regs[g]+0x308)=16<<16;
    for(unsigned i=0;i<16;i++) rec_clubs(regs[g])[i]=fisico[g*16+i]<<14;
  }
  *(uint32_t*)(regs[4]+0x80)=TI_CID;
  for(unsigned g=0,k=0;g<8;g++) {
    *(uint32_t*)(regs[5+g]+0x80)=TRFA_CID;
    unsigned z=n==245?trfa_sizes[g]:n/8+(g<n%8);
    *(uint32_t*)(regs[5+g]+0x308)=z<<16;
    for(unsigned i=0;i<z;i++) rec_clubs(regs[5+g])[i]=regional_fisico[k++]<<14;
  }
}

int main(void)
{
  uint32_t fisico[64],historico[245],continuo[181],renovado[181],projecao[65],real[65];
  unsigned caso=ler();
  for(unsigned i=0;i<64;i++) fisico[i]=ler();
  for(unsigned i=0;i<245;i++) historico[i]=ler();
  for(unsigned i=0;i<181;i++) continuo[i]=ler();
  for(unsigned i=0;i<181;i++) renovado[i]=ler();
  real[0]=2027;
  for(unsigned i=1;i<65;i++) real[i]=ler();
  for(unsigned i=0;i<16;i++) regional[i]=ler();
  for(unsigned i=0;i<6;i++) federal[i]=ler();
  block_test=calloc(TODAY_OFF+32,1);assert(block_test);g_base=1;g_tramp_setcl=(unsigned char*)1;
  reiniciar(fisico,historico,245);
  switch (caso) {
    case 0: /* Campo físico de 2026 permanece apenas para consulta. */
      ti_tick(2027,day_test);ti_tick(2027,day_test);
      assert(qtd==960 && ti_leitura(2027,projecao)==2 && !memcmp(projecao+1,fisico,sizeof fisico));
      for(unsigned i=0;i<4;i++) assert(br_reg_matches(TI_GRUPO+i,2027,NULL)==240);
      assert(brazil_layer_gen(NULL,trfa_regs[0],0)==0);
      assert(ti_bloqueia_regional(trfa_regs[7]+1024));
      g_nfinal=0;g_st_off=-0x7fffffff;g_st_user=0;
      g_new_career=0;g_built_gdate=-1;
      state_sync();
      assert(ti_leitura(2027,projecao)==2 && !memcmp(projecao+1,fisico,sizeof fisico));
      break;
    case 1: /* Save legado incompleto de data posterior. */
      g_new_career=0;g_built_gdate=-1;
      ti_tick(2027,day_test);assert(!qtd && !ti_leitura(2027,projecao));
      break;
    case 2: /* Marca enganosa de ano novo com partidas anteriores no motor. */
      day_test=0;g_new_career=0;g_built_gdate=-1;
      career_mark("teste: chamada em 1 de janeiro");
      assert(g_new_career && g_built_gdate==2027*365);
      day_test=87;
      partida(30,0,73375,73376,45,1,0,0,0);
      *(uint16_t*)(pool[qtd]+8)=2026;
      ti_tick(2027,day_test);assert(qtd==1 && !ti_leitura(2027,projecao));
      break;
    case 3: /* Regional atual entrou em atividade e há clubes em duplicidade. */
      partida(trfa_regs[0],0,historico[0],historico[1],241,0,0,0,0);
      ti_tick(2027,day_test);assert(qtd==1 && !ti_leitura(2027,projecao));
      break;
    case 4: /* Um direito do ano anterior bloqueia a projeção ainda incompleta. */
      rl=1;
      ti_tick(2027,day_test);assert(!qtd && !ti_leitura(2027,projecao));
      break;
    case 5: /* O ato da edição prevalece. Campo regional distinto e direitos completos. */
      reiniciar(fisico,renovado,181);rl=fl=1;
      assert(fl26_swiss_interior_inscritos(real,65)==64);
      ti_tick(2027,day_test);
      assert(qtd==960 && ti_leitura(2027,projecao)==1 && !memcmp(projecao,real,sizeof real));
      assert(!ti_bloqueia_regional(trfa_regs[0]));
      break;
    case 8: /* Marca da primeira temporada recuperada do mesmo formato estadual do Swiss. */
      day_test=0;state_store();
      g_new_career=0;g_built_gdate=-1;
      g_st_off=-0x7fffffff;g_st_user=0;
      day_test=87;state_sync();
      assert(g_new_career && g_built_gdate==2027*365);
      ti_tick(2027,day_test);
      assert(qtd==960 && ti_leitura(2027,projecao)==2);
      break;
    case 6: /* Ato configurado ainda sem os direitos. */
      assert(fl26_swiss_interior_inscritos(real,65)==64);
      ti_tick(2027,day_test);assert(!qtd && !ti_leitura(2027,projecao));
      break;
    case 7: /* Regional atual começou sem coincidências. */
      reiniciar(fisico,continuo,181);
      partida(trfa_regs[0],0,continuo[0],continuo[1],241,0,0,0,0);
      ti_tick(2027,day_test);
      assert(qtd==961 && ti_leitura(2027,projecao)==2);
      assert(!ti_bloqueia_regional(trfa_regs[0]));
      break;
    default: abort();
  }
  printf("Interior 2027: cenário %u confirmado.\n",caso);
  free(block_test);
}
