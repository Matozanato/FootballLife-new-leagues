#define PE_TACNA_PRELIM 63014u
#define PE_TACNA_GRUPO 63016u
#define PE_TACNA_FINAL 64040u
#define PE_TACNA_CID 847u

static int pe_tacna_ativo(void)
{
  unsigned char* f=get_rec(PE_TACNA_FINAL);
  return f && *(const uint32_t*)(f+0x80)==PE_TACNA_CID;
}

static int pe_tacna_ordem(const br_row_t* a,const br_row_t* b)
{
  if (a->pts!=b->pts) return b->pts-a->pts;
  if (a->gd!=b->gd) return b->gd-a->gd;
  return b->gf-a->gf;
}

static int pe_tacna_quadrangular(int ano,uint32_t campo[4])
{
  int p;
  const uint16_t id=PE_TACNA_PRELIM;
  unsigned char* r=get_rec(id);
  const brgrid_t* g=brreg_grid(id,6);
  unsigned slots[6];
  if (!r || rec_count(r)!=6 || !g || !brgrid_slots(g,rec_clubs(r),slots) ||
      br_reg_matches(id,ano,&p)!=6 || p!=6) return 0;
  br_row_t t[6],perde[3];
  int empates=0;
  for (unsigned i=0;i<6;i++) t[i]=(br_row_t){.club=rec_clubs(r)[slots[i]]};
  br_count(t,6,&id,1,ano,0,NULL,0,1);
  for (unsigned i=0;i<3;i++) {
    const brgrid_pair_t* jogo=g->pairs+i;
    const br_row_t *a=t+jogo->home,*b=t+jogo->away;
    if (jogo->md || a->played!=2 || b->played!=2 || a->gd==b->gd) return 0;
    campo[i]=a->gd>b->gd?a->club:b->club;
    perde[i]=a->gd>b->gd?*b:*a;
    if (!i || pe_tacna_ordem(perde+i,perde)<0) {
      perde[0]=perde[i];empates=0;
    } else if (!pe_tacna_ordem(perde+i,perde)) empates=1;
  }
  /* shortcut: a regra de 2026 identifica Locumba no boletim. Em nova carreira a repescagem
     usa pontos, saldo e gols e aguarda uma decisão se esses critérios empatarem. */
  if (empates) return 0;
  campo[3]=perde[0].club;
  return 1;
}

static int pe_tacna_finalistas(int ano,uint32_t campo[2])
{
  unsigned char* r=get_rec(PE_TACNA_GRUPO);
  const uint16_t id=PE_TACNA_GRUPO;
  int p;
  if (!r || rec_count(r)!=4 || br_reg_matches(id,ano,&p)!=6 || p!=6) return 0;
  br_row_t t[4];
  for (unsigned i=0;i<4;i++) t[i]=(br_row_t){.club=rec_clubs(r)[i]};
  br_count(t,4,&id,1,ano,0,NULL,0,1);
  for (unsigned i=0;i<4;i++) if (t[i].played!=3) return 0;
  for (unsigned i=1;i<4;i++) {
    br_row_t c=t[i];unsigned j=i;
    while (j && pe_tacna_ordem(&c,t+j-1)<0) {t[j]=t[j-1];j--;}
    t[j]=c;
  }
  if (!pe_tacna_ordem(t+1,t+2)) return 0;
  campo[0]=t[1].club;campo[1]=t[0].club;
  return 1;
}

static void pe_tacna_tick(int ano,int dia)
{
  if (dia<204 || dia>234 || (ano!=2026 && !pe_local_regulamento(ano,PE_TACNA_PRELIM)) || !pe_tacna_ativo()) return;
  if (dia<=206 && !br_reg_matches(PE_TACNA_GRUPO,ano,NULL)) {
    uint32_t campo[4];
    if (!pe_tacna_quadrangular(ano,campo)) return;
    const unsigned cruzamentos[6][2]={{2,3},{1,0},{0,3},{1,2},{2,0},{3,1}};
    uint32_t v[22]={PE_TACNA_GRUPO,BRGRID_REPLACE|4,3,6};
    for (unsigned i=0;i<6;i++) {
      v[4+3*i]=i/2+1;v[5+3*i]=campo[cruzamentos[i][0]]>>14;
      v[6+3*i]=campo[cruzamentos[i][1]]>>14;
    }
    if (fl26_swiss_brgrid(v,22)==6) cperu_listar(PE_TACNA_GRUPO,campo,4);
  }
  if (dia>=231) {
    uint32_t campo[2],flags[2];
    const uint8_t kind=54;
    br_new_edition(PE_TACNA_FINAL,&kind,1,ano,"Tacna");
    if (br_round_legs(PE_TACNA_FINAL,kind,ano,1,flags) && !br_all_legs(flags,1,0) &&
        pe_tacna_finalistas(ano,campo)) {
      orc_list(PE_TACNA_FINAL,campo,2);
      brreg_schedule(PE_TACNA_FINAL,kind,campo,1,ano,dia,234,0,234,"Tacna");
    }
  }
}
