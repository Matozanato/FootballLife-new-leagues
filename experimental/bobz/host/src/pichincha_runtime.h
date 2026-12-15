#ifndef BR_KIND_KO
#define BR_KIND_KO 46u
#endif

#include "pichincha_dados.h"

#define PICH_CID 894u
#define PICH_REG 63086u
#define PICH_QUAD 63087u
#define PICH_PERM 63088u
#define PICH_DECISAO 64132u

static uint16_t pich_registrando;

static int pich_ativa(void)
{
  const unsigned char* r=get_rec(PICH_DECISAO);
  return r && *(const uint32_t*)(r+0x80)==PICH_CID;
}

static int pich_proprio(uint16_t rid)
{
  return (rid==PICH_DECISAO || (rid>=PICH_REG && rid<=PICH_PERM)) && pich_ativa();
}

static void pich_listar(uint16_t rid,const uint32_t* campo,unsigned n)
{
  pich_registrando=rid;
  asc_ec_listar(rid,campo,n);
  pich_registrando=0;
}

static int pich_grade(unsigned f,const uint32_t* campo)
{
  unsigned n=pich_largura[f],jogos=pich_total[f];
  uint32_t v[4+3*120]={PICH_REG+f,n|BRGRID_RETURN,pich_rodadas[f],jogos};
  for (unsigned i=0;i<jogos;i++) {
    const uint8_t* j=pich_mandos[f][i];
    v[4+3*i]=j[0];
    v[5+3*i]=campo[j[1]]>>14;
    v[6+3*i]=campo[j[2]]>>14;
  }
  return fl26_swiss_brgrid(v,4+3*jogos)==(int)jogos;
}

static int pich_melhor(const br_row_t* a,const br_row_t* b,const int* gols_fora)
{
  if (a->pts!=b->pts) return a->pts-b->pts;
  if (a->gd!=b->gd) return a->gd-b->gd;
  if (a->gf!=b->gf) return a->gf-b->gf;
  return gols_fora[a->pos]-gols_fora[b->pos];
}

static int pich_tabela(uint16_t rid,int ano,const uint32_t* clube,unsigned n,br_row_t* t)
{
  int gols_fora[6]={0};
  unsigned vistos[6]={0},total=0;
  for (unsigned i=0;i<n;i++) t[i]=(br_row_t){.club=clube[i],.pos=(int)i};
  uint32_t cap;
  const unsigned char* m=br_matches(&cap);
  for (unsigned i=0;m && i<cap;i++,m+=MATCH_STRIDE) {
    if (*(const uint16_t*)m==0xffff || *(const uint16_t*)(m+4)!=rid ||
        *(const uint16_t*)(m+8)!=ano || m[6]>=BR_KIND_KO) continue;
    unsigned h=0,a=0;
    while (h<n && !same_club(clube[h],*(const uint32_t*)(m+0x14))) h++;
    while (a<n && !same_club(clube[a],*(const uint32_t*)(m+0x18))) a++;
    if (h==n && a==n) continue;
    if (h==n || a==n || h==a || (vistos[h]&(1u<<a)) || !(m[7]&0x40)) return 0;
    vistos[h]|=1u<<a;
    unsigned x=m[0x1c],y=m[0x1f];
    t[h].pts+=3*(x>y)+(x==y);t[h].gf+=x;t[h].gd+=(int)x-(int)y;
    t[a].pts+=3*(y>x)+(x==y);t[a].gf+=y;t[a].gd+=(int)y-(int)x;
    gols_fora[a]+=y;
    total++;
  }
  if (total!=n*(n-1)) return 0;
  for (unsigned i=1;i<n;i++) for (unsigned j=i;j && pich_melhor(t+j,t+j-1,gols_fora)>0;j--) {
    br_row_t aux=t[j];t[j]=t[j-1];t[j-1]=aux;
  }
  for (unsigned i=0;i+1<n;i++) {
    if (((rid==PICH_REG && (i<2 || i==4)) || (rid==PICH_QUAD && i<2) ||
        (rid==PICH_PERM && i==1)) && !pich_melhor(t+i,t+i+1,gols_fora)) return 0;
  }
  return 1;
}

static int pich_grupos(int ano,const uint32_t* reg,uint32_t* quad,uint32_t* queda)
{
  uint32_t classificados[8];
  for (unsigned g=0;g<4;g++) {
    br_row_t linhas[6];
    if (!pich_tabela(PICH_REG,ano,reg+6*g,6,linhas)) return 0;
    classificados[2*g]=linhas[0].club;
    classificados[2*g+1]=linhas[1].club;
    queda[g]=linhas[5].club;
  }
  for (unsigned i=0;i<8;i++) quad[i]=classificados[pich_chave_quad[i]];
  return 1;
}

static int pich_finais(int ano,const uint32_t* quad,uint32_t* campo)
{
  for (unsigned g=0;g<2;g++) {
    br_row_t tab[4];
    if (!pich_tabela(PICH_QUAD,ano,quad+4*g,4,tab)) return 0;
    campo[g]=tab[0].club;
    campo[2+g]=tab[1].club;
  }
  return 1;
}

static int pich_abriu(int ano)
{
  return pich_ativa() && br_reg_matches(PICH_REG,ano,NULL);
}

static int pich_campo(int ano,uint32_t* reg)
{
  if (ano==2026) {
    for (unsigned i=0;i<24;i++) reg[i]=canon_club(pich_ref[i]<<14);
    return 1;
  }
  unsigned char *a=get_rec(224),*b=get_rec(341);
  if (!a || !b || rec_count(a)!=16 || rec_count(b)!=12) return 0;
  uint32_t nivel[28],base[24],antes[24],virada[4];
  memcpy(nivel,rec_clubs(a),16*sizeof *nivel);
  memcpy(nivel+16,rec_clubs(b),12*sizeof *nivel);
  if (ano>2027 && fl26_swiss_kept_table(PICH_REG,420,base,24)==24) memcpy(antes,base,sizeof antes);
  else { memcpy(base,pich_ref_2027,sizeof base); memcpy(antes,pich_ref,sizeof antes); }
  int tem_virada=fl26_swiss_kept_table(ASC_EC_FINAL,355,virada,4)==4;
  unsigned trocas=0;
  for (unsigned i=0;i<24;i++) {
    uint32_t cand[3]={base[i],antes[i],0},t=0;
    for (unsigned k=0;tem_virada && k<2;k++) if (virada[k]==base[i] || virada[k]==antes[i]) cand[2]=virada[k+2];
    for (unsigned c=0;c<3 && !t;c++) {
      uint32_t h=cand[c]<<14;
      if (!(h>>14) || has_club(nivel,28,h) || has_club(reg,i,h)) continue;
      int alheio=0;
      for (unsigned j=0;c && j<24;j++) alheio|=j!=i && base[j]==cand[c];
      if (!alheio) t=cand[c];
    }
    if (!t) return 0;
    trocas+=t!=base[i];
    reg[i]=canon_club(t<<14);
  }
  static int dito;
  if (trocas && dito!=ano) {
    dito=ano;
    logf("fl26swiss: HOM-01-41 -- Pichincha %d: %u vaga(s) do campo-base com clube na Serie A/B, ocupadas pela regra do ano anterior",
         ano,trocas);
  }
  return 1;
}

static void pich_tick(int ano,int hoje)
{
  if (ano<2026 || !pich_ativa() || hoje<pich_primeiras[0]-3) return;
  uint32_t reg[24],quad[8],permanencia[4],decisao[4];
  if (!pich_campo(ano,reg)) return;
  if (!br_reg_matches(PICH_REG,ano,NULL) && hoje<=pich_primeiras[0] && pich_grade(0,reg)) {
    pich_listar(PICH_REG,reg,24);
    uint32_t ids[24];
    for (unsigned i=0;i<24;i++) ids[i]=reg[i]>>14;
    chsc_reter(PICH_REG,ids,24);
  }
  if (!pich_grupos(ano,reg,quad,permanencia)) return;
  unsigned dias[]={pich_primeiras[1],pich_primeiras[2]};
  uint32_t* campos[]={quad,permanencia};
  for (unsigned i=0;i<2;i++) {
    uint16_t rid=PICH_QUAD+i;
    if (hoje>=dias[i]-3 && hoje<=dias[i] && !br_reg_matches(rid,ano,NULL) && pich_grade(i+1,campos[i]))
      pich_listar(rid,campos[i],pich_largura[i+1]);
  }
  if (!pich_finais(ano,quad,decisao)) return;
  uint16_t datas[][2]={{pich_data_final,0},{pich_data_final,0}};
  chcup_agendar(PICH_DECISAO,50,ano,hoje,decisao,2,datas,pich_data_final,pich_data_final+7);
  uint32_t vencedores[2],perdedores[2];br_row_t tab[4];
  if (chcup_edicao(PICH_DECISAO,50,ano,2,0,vencedores,perdedores) &&
      pich_tabela(PICH_PERM,ano,permanencia,4,tab)) {
    uint32_t resultado[]={vencedores[0]>>14,perdedores[0]>>14,vencedores[1]>>14,perdedores[1]>>14,
                         tab[2].club>>14,tab[3].club>>14};
    chsc_reter(PICH_DECISAO,resultado,6);
    const final_t* salvo=final_of(PICH_DECISAO);
    if (!salvo || salvo->n!=6 || memcmp(salvo->club,resultado,sizeof resultado)) return;
    uint32_t lote[]={ano,resultado[0],resultado[1],resultado[2],resultado[3]};
    fl26_swiss_ascenso_ec_pichincha(lote,5);
  }
}
