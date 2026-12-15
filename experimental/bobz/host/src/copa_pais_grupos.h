static uint16_t pais_registrando;

static int pais_grupo_indice(uint16_t rid)
{
  if (rid==RID_CENTRO) return 0;
  if (rid==RID_CUYO) return 1;
  return -1;
}

static int pais_grade_configurar(void)
{
  if (brgrid_count>BRGRID_REGS-2) return 0;
  for (int i=0;i<brgrid_count;i++) if (pais_grupo_indice(brgrid[i].reg)>=0) return 0;
  int anterior=brgrid_count;
  const uint16_t rids[]={RID_CENTRO,RID_CUYO};
  for (unsigned g=0;g<2;g++) {
    uint32_t v[22]={rids[g],3|BRGRID_RETURN|BRGRID_TRAILING_BYE,6,6};
    for (unsigned i=0;i<6;i++) {
      v[4+3*i]=i+1;
      v[5+3*i]=pais_ids[pais_mandos[g][i][0]];
      v[6+3*i]=pais_ids[pais_mandos[g][i][1]];
    }
    if (fl26_swiss_brgrid(v,22)!=6) {brgrid_count=anterior;return 0;}
  }
  return 1;
}

static int pais_reservado(uint16_t rid)
{
  return (pais_grupo_indice(rid)>=0 || rid==RID_CADASTRO || rid==RID_PAIS) && pais_dono(rid,CID_PAIS);
}

static int pais_preparar_grade(void* ctx,uint16_t rid)
{
  if (!pais_reservado(rid)) return -1;
  if (!ctx || !pais_ano_ativo(orc_cal_year()) || rid!=pais_registrando || pais_grupo_indice(rid)<0)
    return 0;
  *(uint32_t*)((unsigned char*)ctx+OFF_LEGS)=2;
  return brgrid_write(ctx,rid)>0;
}

static void pais_abrir_grupo(uint16_t rid,int ano,int hoje,uint32_t campo[3])
{
  int g=pais_grupo_indice(rid);
  if (g<0 || !pais_reservado(rid) || hoje<(int)pais_dias[g][0]-3 ||
      hoje>pais_dias[g][0] || br_reg_matches(rid,ano,NULL)) return;
  pais_registrando=rid;
  br_temporada_anterior_sai(rid,ano,"copa_pais_grupos");
  br_totais_clube_zera(rid,ano,"copa_pais_grupos");
  orc_list(rid,campo,3);
  br_rodadas_nova_edicao(rid,orc_cal_year(),"copa_pais_grupos");
  start_stage(0,rid);
  struct {uint16_t *b,*e,*c;} lista={&rid,&rid+1,&rid+1};
  ((regall_fn)(uintptr_t)(g_base+REGALL_RVA))(0,&lista);
  run_flush();
  pais_registrando=0;
}
