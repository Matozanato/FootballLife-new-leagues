static int ti_leitura(int ano,uint32_t* plano);
#define TRFA27_FECHO 65472u

static int trfa27_campos(void)
{
  for (unsigned k=0;k<8;k++) {
    const unsigned char* rec=get_rec(trfa_regs[k]);
    if (!rec || *(const uint32_t*)(rec+0x80)!=TRFA_CID || rec_count((unsigned char*)rec)!=trfa27_sizes[k]) return 0;
    const uint32_t* times=rec_clubs((unsigned char*)rec);
    for (unsigned i=0;i<trfa27_sizes[k];i++)
      if (!has_club(times,trfa27_sizes[k],trfa27_fields[k][i]<<14)) return 0;
  }
  return 1;
}

static int trfa27_carregar_grade(void)
{
  for (unsigned k=0;k<8;k++) {
    const uint32_t* v=trfa27_grade[k];
    int i=0;
    while(i<brgrid_count && (brgrid[i].reg!=v[0] || brgrid[i].clubs!=trfa27_sizes[k])) i++;
    if (i==brgrid_count && fl26_swiss_brgrid(v,4+3*v[3])!=(int)v[3]) return 0;
  }
  return 1;
}

static void trfa27_registrar(uint16_t r)
{
  br_rodadas_nova_edicao(r,orc_cal_year(),"trfa_2027_runtime");
  start_stage(0,r);
  struct {uint16_t *b,*e,*c;} regs={&r,&r+1,&r+1};
  ((regall_fn)(uintptr_t)(g_base+REGALL_RVA))(0,&regs);
  run_flush();
}

static int trfa27_inicio(int ano,int dia)
{
  uint32_t interior[65];
  if (dia<238 || dia>244 || ti_leitura(ano,interior)!=2 ||
      memcmp(interior+1,trfa27_interior,sizeof trfa27_interior)) return 0;
  uint32_t handles[8][32];
  for (unsigned k=0;k<8;k++) {
    unsigned char* r=get_rec(trfa_regs[k]);
    if (!r || *(const uint32_t*)(r+0x80)!=TRFA_CID) return 0;
    if (br_reg_matches(trfa_regs[k],ano,NULL) && !trfa27_campos()) return 0;
    for (unsigned i=0;i<trfa27_sizes[k];i++) {
      uint32_t t=trfa27_fields[k][i];
      handles[k][i]=br_registered_team(t);
      if (handles[k][i]>>14!=t) return 0;
    }
  }
  if (!trfa27_carregar_grade()) return 0;
  if (!trfa27_campos())
    for (unsigned k=0;k<8;k++) orc_list(trfa_regs[k],handles[k],trfa27_sizes[k]);
  if (!trfa27_campos()) return 0;
  for (unsigned k=0;k<8;k++) {
    uint16_t r=trfa_regs[k];
    if (br_reg_matches(r,ano,NULL)) continue;
    trfa27_registrar(r);
  }
  return 1;
}

typedef struct {trfa_place_t linha;unsigned pos,jogos;} trfa27_semente;

static int trfa27_compara(const trfa27_semente* a,const trfa27_semente* b)
{
  if (a->pos!=b->pos) return (int)b->pos-(int)a->pos;
  trfa_place_t x=a->linha,y=b->linha;
  x.m=(trfa_metric_t){x.m.p*(int)b->jogos,x.m.gd*(int)b->jogos,
                    x.m.gf*(int)b->jogos,x.m.away*(int)b->jogos};
  y.m=(trfa_metric_t){y.m.p*(int)a->jogos,y.m.gd*(int)a->jogos,
                    y.m.gf*(int)a->jogos,y.m.away*(int)a->jogos};
  return trfa_compare(&x,&y);
}

static int trfa27_q(const void* a,const void* b){return trfa27_compara(a,b);}
static int trfa27_oito(unsigned regiao,uint32_t* out)
{
  trfa27_semente listas[64];unsigned n=0;
  for (unsigned i=0;i<TRFA27_ZONAS;i++) {
    const trfa_zone_t* g=trfa27_zonas+i;
    if (g->region!=regiao) continue;
    unsigned jogos=2*(g->count-1);
    if (n+g->count>64) return 0;
    if (trfa_sorteio[i]) trfa_log_sorteio(orc_cal_year(),i,g->name);
    for (unsigned p=0;p<g->count;p++) {
      if ((unsigned)br_group_rows[i][p].played!=jogos) return 0;
      trfa27_semente v={trfa_placement[i][p],p,jogos};
      unsigned k=n++;
      for (;k && trfa27_compara(&v,listas+k-1)>0;k--) listas[k]=listas[k-1];
      listas[k]=v;
    }
  }
  if (n<8) return 0;
  desempate_sorteio(listas,n,sizeof *listas,trfa27_q,orc_cal_year());
  for (unsigned i=0;i<8;i++) out[i]=canon_club(listas[i].linha.club<<14);
  return 1;
}

static int trfa27_fase(uint16_t r,uint8_t fase,unsigned duelos,int ano,uint32_t* out)
{
  brreg_t c={.cup=r,.year=ano};
  brreg_phase_t f={.count=duelos,.second=1};
  return brreg_kind_results(&c,fase,&f,out,NULL);
}

static void trfa27_chave(uint16_t r,uint8_t fase,int ano,int dia,int ida,uint32_t* campo,unsigned n)
{
  if (dia<ida-3 || dia>ida+9) return;
  br_new_edition(r,&fase,1,ano,"Regional Amateur de referência 2027");
  uint32_t presentes[2];
  if (!br_round_legs(r,fase,ano,n/2,presentes) ||
      (presentes[0]==(1u<<(n/2))-1 && presentes[1]==presentes[0])) return;
  uint32_t pares[8];
  for (unsigned i=0;i<n/2;i++) {
    pares[2*i]=campo[n-1-i];pares[2*i+1]=campo[i];
  }
  if (brreg_schedule(r,fase,pares,n/2,ano,dia,ida,ida+7,ida+9,"Regional Amateur de referência 2027"))
    br_list(r,pares,n);
}

static void trfa27_tick(int ano,int dia)
{
  if (dia<238) return;
  if (!trfa27_campos() || dia<=244) trfa27_inicio(ano,dia);
  if (dia<280 || !trfa27_campos()) return;
  uint32_t fecho[17]={(uint32_t)ano},tabela[17];
  if (fl26_swiss_kept_table(TRFA27_FECHO,390,tabela,17)==17 && tabela[0]==(uint32_t)ano) return;
  if (!trfa_tables()) return;
  unsigned encerradas=0;
  for (unsigned r=0;r<8;r++) {
    uint16_t rid=trfa_regs[r]+1024;
    uint32_t campo[8],quartas[4],vencedores[2];
    if (!trfa_chave_reg(rid) || !trfa27_oito(r,campo)) continue;
    if (!trfa27_fase(rid,50,4,ano,quartas)) {
      trfa27_chave(rid,50,ano,dia,283,campo,8);
      continue;
    }
    if (!trfa27_fase(rid,51,2,ano,vencedores)) {
      trfa27_chave(rid,51,ano,dia,297,quartas,4);
      continue;
    }
    for (unsigned j=0;j<2;j++) fecho[1+2*r+j]=vencedores[j]>>14;
    encerradas++;
  }
  if (encerradas==8 && g_nfinal<FINAL_N) chsc_reter(TRFA27_FECHO,fecho,17);
}

__declspec(dllexport) int fl26_swiss_trfa_acessos_interior(int ano,uint32_t* out,int cap)
{
  uint32_t v[17];
  if (ano!=2027 || !out || cap<16 || fl26_swiss_kept_table(TRFA27_FECHO,390,v,17)!=17 ||
      v[0]!=(uint32_t)ano) return 0;
  memcpy(out,v+1,16*sizeof *out);
  return 16;
}
