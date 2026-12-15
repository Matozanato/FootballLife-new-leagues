typedef struct {
  uint16_t ano,origem,destino,jogos;
  uint8_t n_origem,n_destino,rodadas,chave;
  uint16_t refs[BRREG_GROUP_SIZE];
} pe_grupo_t;
static pe_grupo_t pe_grupos[24];
static unsigned pe_grupos_n;

__declspec(dllexport) int fl26_swiss_peru_grupos(const uint32_t* dados,int n)
{
  const int pisco=dados && n==16 && dados[1]==63278 && dados[2]==63279 &&
    dados[3]==14 && dados[4]==8 && dados[5]==3 && dados[6]==12 && dados[7]==0;
  if (!dados || n<10 || dados[0]<2026 || dados[0]>2999 || dados[1]>=dados[2] ||
      !((dados[1]>=63049 && dados[2]<63057) ||
        (dados[1]>=FL27_EXT_EXTRA && dados[2]<FL27_EXT_EXTRA+16) || pisco) || dados[3]>BRREG_GROUP_SIZE ||
      dados[4]<2 || dados[4]>dados[3] || n!=8+(int)dados[4] ||
      !dados[5] || dados[5]>64 || !dados[6] || dados[6]>BRGRID_PAIRS || dados[7]>1) return 0;
  pe_grupo_t v={.ano=dados[0],.origem=dados[1],.destino=dados[2],.jogos=dados[6],
    .n_origem=dados[3],.n_destino=dados[4],.rodadas=dados[5],.chave=dados[7]};
  for (unsigned i=0;i<v.n_destino;i++) {
    unsigned ref=dados[8+i];
    if (!ref || ref>UINT16_MAX || (v.chave && ref>v.n_destino)) return 0;
    for (unsigned j=0;j<i;j++) if (v.refs[j]==ref) return 0;
    v.refs[i]=ref;
  }
  for (unsigned i=0;i<pe_grupos_n;i++) {
    const pe_grupo_t* p=pe_grupos+i;
    if (p->ano!=v.ano) continue;
    if (p->destino==v.destino) {
      return p->origem==v.origem && p->jogos==v.jogos && p->n_origem==v.n_origem &&
             p->n_destino==v.n_destino && p->rodadas==v.rodadas && p->chave==v.chave &&
             !memcmp(p->refs,v.refs,sizeof v.refs)?n:0;
    }
    if ((p->origem==v.origem) || (p->destino==v.origem && p->n_destino!=v.n_origem) ||
        (p->origem==v.destino && p->n_origem!=v.n_destino)) return 0;
  }
  if (pe_grupos_n==sizeof pe_grupos/sizeof *pe_grupos) return 0;
  pe_grupos[pe_grupos_n++]=v;
  return n;
}

static int pe_group_rid(uint16_t rid,int ano)
{
  for (unsigned i=0;i<pe_grupos_n;i++)
    if ((!ano || pe_grupos[i].ano==pe_ano_regra(ano)) && (pe_grupos[i].origem==rid || pe_grupos[i].destino==rid)) return 1;
  return 0;
}

static unsigned pe_group_prazo(uint16_t origem,int ano)
{
  for (unsigned i=0;i<pe_grupos_n;i++) {
    const pe_grupo_t* p=pe_grupos+i;
    if (p->origem==origem && p->ano==pe_ano_regra(ano) && p->chave)
      return pe_local_data_liga(p->destino,p->rodadas);
  }
  return 0;
}

static const pe_grupo_t* pe_group_entrada(uint16_t rid,int ano)
{
  for (unsigned i=0;i<pe_grupos_n;i++)
    if (pe_grupos[i].destino==rid && pe_grupos[i].ano==pe_ano_regra(ano)) return pe_grupos+i;
  return NULL;
}

static int pe_group_em_curso(uint16_t rid,int ano)
{
  const pe_grupo_t* p;
  while ((p=pe_group_entrada(rid,ano))) {
    if (br_reg_matches(p->origem,ano,NULL)) return 1;
    rid=p->origem;
  }
  return 0;
}

static brreg_t* pe_group_config(uint16_t rid,int ano)
{
  for (int i=0;i<brreg_count;i++) {
    brreg_t* c=brreg+i;
    if (c->league==rid && c->first_year==pe_ano_regra(ano) && (c->active==BRREG_TABLE || c->active==BRREG_STATE)) return c;
  }
  return NULL;
}

static int pe_group_escolher(const pe_grupo_t* p,const brreg_t* c,uint32_t campo[BRREG_GROUP_SIZE])
{
  int jogados;
  if (!c || br_reg_matches(p->origem,p->ano,&jogados)!=c->games || jogados!=c->games) return 0;
  if (p->chave) {
    uint32_t ids[BRREG_TIES];unsigned f=c->nphases?c->nphases-1:BRREG_PHASES;
    if (f>=BRREG_PHASES || c->phases[f].count!=p->n_destino || !brreg_results(c,f,ids,NULL)) return 0;
    for (unsigned i=0;i<p->n_destino;i++) campo[i]=ids[p->refs[i]-1];
    return 1;
  }
  br_row_t grupos[BRREG_GROUPS][BRREG_GROUP_SIZE],ordem[BRREG_GROUP_SIZE];
  if (brreg_tables(c,p->ano,grupos,ordem)!=p->n_origem) return 0;
  for (unsigned i=0;i<p->n_destino;i++) {
    unsigned ref=p->refs[i];
    if (!brreg_valid_ref(c,0,ref)) return 0;
    campo[i]=brreg_seed(ref,c,grupos,ordem,NULL,NULL,NULL);
  }
  return 1;
}

static uint16_t pe_grid_ano[BRGRID_REGS];
static const uint32_t* pe_grid_referencia(const brgrid_t* g,const brreg_t* c)
{

  return pe_grid_ano[g-brgrid]>=c->first_year?g->ids:brgrid_base[g-brgrid];
}

static int pe_group_remap(const brgrid_t* g,int ano,const uint32_t* campo)
{
  unsigned n=g->clubs,r=g->reg;
  uint32_t grade[4+BRGRID_PAIRS*3]={r,g->flags|n,g->rounds,g->count};
  unsigned quantidade=g->count;
  for (unsigned i=0;i<quantidade;i++) {
    const brgrid_pair_t* jogo=g->pairs+i;
    grade[4+3*i]=jogo->md+1;
    grade[5+3*i]=campo[jogo->home]>>14;
    grade[6+3*i]=campo[jogo->away]>>14;
  }
  brreg_t* c=pe_group_config(r,ano);
  uint32_t ids[BRREG_GROUPS][BRREG_GROUP_SIZE]={{0}};
  if (c) {
    const uint32_t* referencia=pe_grid_referencia(g,c);
    if (!referencia) return 0;
    for (unsigned i=0;i<c->ngroups;i++) for (unsigned j=0;j<c->group_sizes[i];j++) {
      unsigned k=0;
      while (k<n && referencia[k]!=c->ids[i][j]) k++;
      if (k==n) return 0;
      ids[i][j]=campo[k]>>14;
    }
  }
  if (fl26_swiss_brgrid(grade,4+3*quantidade)!=(int)quantidade) return 0;
  pe_grid_ano[g-brgrid]=(uint16_t)ano;
  if (c) memcpy(c->ids,ids,sizeof ids);
  return 1;
}

static int pe_group_grade(const pe_grupo_t* p,uint32_t campo[BRREG_GROUP_SIZE],int abrir)
{
  unsigned n=p->n_destino,r=p->destino;
  const brgrid_t* g=brreg_grid(r,n);
  unsigned char* rec=get_rec(r);

  if (!g || !rec || (r==63279 && *(uint32_t*)(rec+0x80)!=106) ||
      (abrir ? rec_count(rec)<n && !(r==63279 && !rec_count(rec)) : rec_count(rec)!=n) ||
      g->count!=p->jogos || g->rounds!=p->rodadas) return 0;
  int iguais=1;
  for (unsigned i=0;i<n;i++) {
    if (!(campo[i]>>14) || campo[i]==UINT32_MAX) return 0;
    iguais&=g->ids[i]==campo[i]>>14;
    for (unsigned j=0;j<i;j++) if (same_club(campo[i],campo[j])) return 0;
    if (!abrir) {
      unsigned j=0;
      while (j<n && !same_club(campo[i],rec_clubs(rec)[j])) j++;
      if (j==n) return 0;
    }
  }

  if ((!iguais || pe_grid_ano[g-brgrid]!=p->ano) && !pe_group_remap(g,p->ano,campo)) return 0;
  if (abrir) cperu_listar(r,campo,n);
  return 1;
}

static void pe_group_tick(int ano,int dia)
{
  int regra=pe_ano_regra(ano);
  for (unsigned i=0;i<pe_grupos_n;i++) {
    pe_grupo_t q=pe_grupos[i];
    const pe_grupo_t* p=&q;
    if (q.ano!=regra) continue;
    q.ano=(uint16_t)ano;
    const brreg_t* c=pe_group_config(p->origem,ano);
    if (!c) continue;
    if (dia>=c->first-3 && dia<=c->first && !pe_group_entrada(p->origem,ano) &&
        !br_reg_matches(p->origem,ano,NULL)) {
      unsigned char* rec=get_rec(p->origem);
      if (rec && rec_count(rec)==p->n_origem && brreg_grid(p->origem,p->n_origem)) {
        uint32_t campo[BRREG_GROUP_SIZE];memcpy(campo,rec_clubs(rec),p->n_origem*sizeof *campo);
        cperu_listar(p->origem,campo,p->n_origem);
      }
    }
    int abertura=pe_local_data_liga(p->destino,p->rodadas);
    if (!abertura || dia<abertura-3) continue;
    int possui=br_reg_matches(p->destino,ano,NULL)!=0;
    if (!possui && dia>abertura) continue;
    uint32_t campo[BRREG_GROUP_SIZE];
    if (pe_group_escolher(p,c,campo)) pe_group_grade(p,campo,!possui);
  }
}
