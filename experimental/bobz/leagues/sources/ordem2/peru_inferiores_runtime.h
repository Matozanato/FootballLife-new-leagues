/* Fechamento da Liga2, Liga3 e Copa Perú antes de os registros de dezembro serem liberados. */
#define PE_INF_ARQUIVO 65485u
#define PE_INF_CAMPO 65487u
#define PE_INF_COPA 65489u
#define PE_INF_TRADICION 65491u
#define PE_INF_LIGA3 65492u
#include "peru_inferiores_mov.h"

static uint32_t pe_inf_inscritos[74];
static int pe_inf_registrando;

__declspec(dllexport) int fl26_swiss_peru_inscritos(const uint32_t* v,int n)
{
  if (!v || n!=74 || v[0]!=2027 || !pe_inf_lista(v+1,50) || !pe_inf_lista(v+51,23)) return 0;
  memcpy(pe_inf_inscritos,v,sizeof pe_inf_inscritos);
  return 73;
}

static const final_t* pe_inf_registro(unsigned rid,int ano,unsigned n)
{
  const final_t* f=final_of(rid);
  return f && f->n==n && f->club[0]==(uint32_t)ano?f:NULL;
}

static int pe_inf_publicado(int ano)
{
  return pe_inf_registro(PE_INF_COPA,ano,26) && pe_inf_registro(PE_INF_COPA+1,ano,26) &&
         pe_inf_registro(PE_INF_TRADICION,ano,24) && pe_inf_registro(PE_INF_LIGA3,ano,33);
}

static const uint32_t* pe_inf_liga3_edicao(int ano,unsigned g)
{
  const final_t* f=pe_inf_registro(PE_INF_LIGA3,ano,33);
  return f && pe_inf_publicado(ano)?f->club+1+8*g:NULL;
}

static uint32_t pe_inf_copa_time(int ano,unsigned pos)
{
  const final_t* f=pe_inf_registro(PE_INF_COPA+pos/25,ano,26);
  return f && pe_inf_publicado(ano)?f->club[1+pos%25]:cperu_ids[pos];
}

static uint32_t pe_inf_tradicion_time(int ano,unsigned g,unsigned pos)
{
  const final_t* f=pe_inf_registro(PE_INF_TRADICION,ano,24);
  if (!f || !pe_inf_publicado(ano)) return tc_clubes[g][pos];
  for (unsigned i=0;i<g;i++) pos+=tc_larguras[i];
  return f->club[1+pos];
}

static int pe_inf_ativo(void)
{
  return liga3_ativo() && cperu_ativo() && tc_ativa();
}

static int pe_inf_leitura(int ano,uint32_t* v)
{
  return fl26_swiss_kept_table(PE_INF_ARQUIVO+(ano&1),390,v,14)==14 && v[0]==(uint32_t)ano;
}

static void pe_inf_tick(int ano,int dia)
{
  if (ano!=2026 || dia<325 || !pe_inf_ativo()) return;
  uint32_t v[14],c2[4],campo[38]={(uint32_t)ano};
  if (pe_inf_leitura(ano,v)) return;
  if (fl26_swiss_pe2_fechamento(ano,c2,4)!=4 ||
      fl26_swiss_liga3_movimentos(ano,v+3,9)!=9 ||
      fl26_swiss_copa_peru_acessos(ano,v+12,2)!=2) return;
  v[0]=(uint32_t)ano;v[1]=c2[2];v[2]=c2[3];
  for (unsigned i=1;i<14;i++) {
    if (!v[i] || v[i]>0x3ffffu) return;
    for (unsigned j=1;j<i;j++) if (v[i]==v[j]) return;
  }
  unsigned p=1;
  for (unsigned g=0;g<4;g++) {
    uint32_t origem[10];
    if (!liga3_campo(g,origem)) return;
    for (unsigned j=0;j<liga3_larguras[g];j++) campo[p++]=origem[j]>>14;
  }
  if (p!=38) return;
  chsc_reter(PE_INF_CAMPO+(ano&1),campo,p);
  chsc_reter(PE_INF_ARQUIVO+(ano&1),v,14);
}

/* Liga2: 2 descensos. Liga3: campeão e 8 descensos. Copa Perú: campeão e vice. */
__declspec(dllexport) int fl26_swiss_peru_inferiores(int ano,uint32_t* out,int cap)
{
  uint32_t v[14];
  if (!pe_inf_ativo()) return -1;
  if (!out || cap<13 || !pe_inf_leitura(ano,v)) return 0;
  memcpy(out,v+1,13*sizeof *out);
  return 13;
}

static int pe_inf_campo(int ano,uint32_t* out)
{
  uint32_t v[38];
  if (fl26_swiss_kept_table(PE_INF_CAMPO+(ano&1),390,v,38)!=38 || v[0]!=(uint32_t)ano) return 0;
  memcpy(out,v+1,37*sizeof *out);
  return 1;
}

static int pe_inf_defer(int ano)
{
  uint32_t v[14];
  return pe_inf_inscritos[0]==(uint32_t)ano && pe_inf_ativo() && pe_inf_leitura(ano-1,v);
}

static void pe_inf_gravar(uint16_t rid,unsigned char* r,const uint32_t* lista,unsigned n)
{
  uint32_t* meta=(uint32_t*)(r+0x30c);
  *meta=(*meta & ~0x7fu)|n;
  orc_list(rid,lista,n);
}

static int pe_inf_aplicar(int ano,int dia)
{
  if (pe_inf_publicado(ano)) return 1;
  if (dia>78 || !pe_inf_defer(ano)) return 0;
  static const uint16_t rids[]={344,62976,62977,62978,62979};
  static const unsigned n[]={18,8,8,8,8};
  unsigned anterior_n[5];unsigned char* regs[5];uint32_t meta_anterior[5];
  uint32_t anterior[5][18],novo[5][18],direitos[13],base[37],tradicao[4],terceira[4][8];
  if (fl26_swiss_peru_inferiores(ano-1,direitos,13)!=13 || !pe_inf_campo(ano-1,base) ||
      fl26_swiss_tradicion_fecho(ano-1,tradicao,4)!=4) return 0;
  const uint8_t prefs[][4]={{0,1,2,3},{3,2,1,0},{2,1,3,0},{1,0,2,3}};
  if (!pe_inf_liga3(base,direitos,tradicao,prefs,terceira)) return 0;
  for (unsigned i=0,p=0;i<5;i++) {
    unsigned char* r=regs[i]=get_rec(rids[i]);
    if (!r || br_reg_matches(rids[i],ano,NULL)) return 0;
    unsigned tamanho=anterior_n[i]=rec_count(r);
    if (tamanho!=(i?liga3_larguras[i-1]:18)) return 0;
    meta_anterior[i]=*(uint32_t*)(r+0x30c);
    memcpy(anterior[i],rec_clubs(r),tamanho*sizeof(uint32_t));
    if (i) for (unsigned j=0;j<tamanho;j++) if (!has_club(anterior[i],tamanho,base[p++]<<14)) return 0;
    for (unsigned k=0;k<n[i];k++) novo[i][k]=i?terceira[i-1][k]:anterior[i][k]>>14;
  }
  if (!pe_inf_liga2(novo[0],direitos)) return 0;
  unsigned char* elite=get_rec(226);
  if (!elite || rec_count(elite)!=18) return 0;
  for (unsigned i=0;i<5;i++) for (unsigned j=0;j<n[i];j++) {
    uint32_t t=novo[i][j];
    if (has_club(rec_clubs(elite),18,t<<14)) return 0;
    for (unsigned k=0;k<i;k++) if (pe_inf_pos(novo[k],n[k],t)>=0) return 0;
    if (pe_inf_pos(pe_inf_inscritos+1,73,t)>=0) return 0;
  }
  for (unsigned i=1;i<74;i++) {
    uint32_t t=pe_inf_inscritos[i];
    if (has_club(rec_clubs(elite),18,t<<14) || br_registered_team(t)>>14!=t) return 0;
  }
  for (unsigned i=0;i<5;i++) for (unsigned j=0;j<n[i];j++) {
    uint32_t t=novo[i][j],h=br_registered_team(t);
    if (h>>14!=t) return 0;
    novo[i][j]=h;
  }
  if (g_nfinal+(final_of(PE_INF_COPA)==NULL)+(final_of(PE_INF_COPA+1)==NULL)+
      (final_of(PE_INF_TRADICION)==NULL)+(final_of(PE_INF_LIGA3)==NULL)>FINAL_N) return 0;
  for (unsigned i=0;i<5;i++) {
    pe_inf_gravar(rids[i],regs[i],novo[i],n[i]);
    if (rec_count(regs[i])==n[i]) {
      unsigned j=0;
      while (j<n[i] && has_club(rec_clubs(regs[i]),n[i],novo[i][j])) j++;
      if (j==n[i]) continue;
    }
    for (unsigned j=0;j<=i;j++) {
      pe_inf_gravar(rids[j],regs[j],anterior[j],anterior_n[j]);
      *(uint32_t*)(regs[j]+0x30c)=meta_anterior[j];
    }
    return 0;
  }
  uint32_t campo[33]={(uint32_t)ano};
  for (unsigned g=0;g<2;g++) {
    memcpy(campo+1,pe_inf_inscritos+1+25*g,25*sizeof(uint32_t));
    chsc_reter(PE_INF_COPA+g,campo,26);
  }
  memcpy(campo+1,pe_inf_inscritos+51,23*sizeof(uint32_t));
  chsc_reter(PE_INF_TRADICION,campo,24);
  memcpy(campo+1,terceira,sizeof terceira);
  chsc_reter(PE_INF_LIGA3,campo,33);
  return pe_inf_publicado(ano);
}

static void pe_inf_abrir(int ano,int dia)
{
  if (dia<42 || dia>85 || (!pe_inf_publicado(ano) && !pe_inf_defer(ano))) return;
  if (!pe_inf_aplicar(ano,dia) && dia<79) return;
  uint16_t rid=344;
  if (br_reg_matches(rid,ano,NULL)) return;
  pe_inf_registrando=1;
  start_stage(0,rid);
  struct {uint16_t *b,*e,*c;} args={&rid,&rid+1,&rid+1};
  ((regall_fn)(uintptr_t)(g_base+REGALL_RVA))(0,&args);
  run_flush();
  pe_inf_registrando=0;
}
