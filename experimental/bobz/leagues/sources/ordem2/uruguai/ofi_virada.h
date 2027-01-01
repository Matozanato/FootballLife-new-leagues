#include "ofi_virada_dados.h"

static uint16_t ofi_arquivo(int ano){return (uint16_t)(65518+(ano&1));}
static int ofi_registrando_a;

static unsigned ofi_depto(uint32_t id)
{
  return id>=78800 && id<78800+sizeof ofi_deptos?ofi_deptos[id-78800]:0;
}

static int ofi_tem(const uint32_t* ids,unsigned n,uint32_t id)
{
  for (unsigned i=0;i<n;i++) if (ids[i]==id) return 1;
  return 0;
}

static int ofi_arquivo_ler(int ano,uint32_t* ids)
{
  return fl26_swiss_kept_table(ofi_arquivo(ano),550,ids,19)==19 && ids[0]==(uint32_t)ano;
}

static void ofi_arquivo_gravar(int ano)
{
  uint32_t v[19];
  if (ofi_arquivo_ler(ano,v)) return;
  uint32_t perdedores[4];br_row_t ordem[4];
  if (fl26_swiss_ofi_qualificados(OFI_A,ano,v+1,10)!=10 ||
      fl26_swiss_ofi_b_ascensoes(ano,v+11,4)!=4 ||
      !ofib_resultado(ano,51,4,1,NULL,perdedores) || !ofib_mata_ordem(perdedores,4,51,ano,ordem)) return;
  for (unsigned i=0;i<4;i++) v[15+i]=ordem[i].club>>14;
  v[0]=(uint32_t)ano;
  chsc_reter(ofi_arquivo(ano),v,19);
}

static int ofi_preencher(const uint32_t v[19],uint32_t a[32],uint32_t b[52])
{
  if (v[0]<2026) return 0;
  uint32_t lista[32];
  for (unsigned i=0;i<14;i++) {
    uint32_t id=v[i+1];
    if (!ofi_depto(id) || id==78820 || ofi_tem(lista,i,id)) return 0;
    lista[i]=id;
  }
  for (unsigned i=0;i<18;i++) {
    uint32_t id=ofi_departamentais[i];
    if (ofi_tem(lista,14+i,id)) {
      /* shortcut: ficha de 2026 enquanto os setores não publicam o representante da edição. */
      unsigned d=ofi_depto(id);
      id=0;
      for (unsigned j=0;j<52 && !id;j++) {
        uint32_t cand=ofib_abertura[j];
        if (ofi_depto(cand)==d && !ofi_tem(lista,14+i,cand)) id=cand;
      }
      if (!id) for (unsigned j=15;j<19 && !id;j++) {
        uint32_t cand=v[j];
        if (ofi_depto(cand) && !ofi_tem(lista,14+i,cand) && !ofi_tem(ofi_departamentais,18,cand)) id=cand;
      }
    }
    if (!id) return 0;
    lista[14+i]=id;
  }
  for (unsigned i=0;i<32;i++) a[i]=ofi_tem(lista,32,ofia_abertura[i])?ofia_abertura[i]:0;
  for (unsigned i=0;i<32;i++) if (!a[i]) {
    unsigned menor=UINT32_MAX;uint32_t escolha=0;
    for (unsigned j=0;j<32;j++) if (!ofi_tem(a,32,lista[j])) {
      unsigned d=(unsigned)ofib_distancia(ofia_abertura[i]<<14,lista[j]<<14);
      if (d<menor) {menor=d;escolha=lista[j];}
    }
    a[i]=escolha;
  }
  for (unsigned i=0;i<52;i++) b[i]=ofi_tem(a,32,ofib_abertura[i])?0:ofib_abertura[i];
  for (unsigned i=0;i<52;i++) if (!b[i]) {
    unsigned menor=UINT32_MAX;uint32_t escolha=0;
    for (unsigned j=0;j<32;j++) {
      uint32_t t=ofia_abertura[j];
      if (ofi_tem(a,32,t) || ofi_tem(b,52,t)) continue;
      unsigned d=(unsigned)ofib_distancia(ofib_abertura[i]<<14,t<<14);
      if (d<menor) {menor=d;escolha=t;}
    }
    if (!escolha) return 0;
    b[i]=escolha;
  }
  return 1;
}

static int ofi_abertura_ano(int ano,uint32_t a[32],uint32_t b[52])
{
  uint32_t v[19];
  if (ano<=2026 || !ofi_arquivo_ler(ano-1,v)) return 0;
  return ofi_preencher(v,a,b)?1:-1;
}

static int ofi_b_abertura(int ano,uint32_t b[52])
{
  uint32_t a[32];
  int estado=ofi_abertura_ano(ano,a,b);
  if (!estado) memcpy(b,ofib_abertura,sizeof ofib_abertura);
  return estado>=0;
}

static int ofi_a_ativa(void)
{
  const unsigned char* r=get_rec(OFI_A);
  return r && *(const uint32_t*)(r+0x80)==826;
}

static int ofi_a_geracao_propria(int ano)
{
  uint32_t a[32],b[52];
  return ofi_a_ativa() && !ofi_registrando_a && ofi_abertura_ano(ano,a,b) && !br_reg_matches(OFI_A,ano,NULL);
}

static void ofi_a_publicar(const uint32_t* campo)
{
  ofi_registrando_a=1;
  uint16_t rid=OFI_A;
  orc_list(rid,campo,32);
  start_stage(0,rid);
  struct {uint16_t *b,*e,*c;} regs={&rid,&rid+1,&rid+1};
  ((regall_fn)(uintptr_t)(g_base+REGALL_RVA))(0,&regs);
  run_flush();
  ofi_registrando_a=0;
}

static void ofi_virada_tick(int ano,int dia)
{
  if (!ofi_a_ativa() || !ofib_ativo()) return;
  if (dia>=195) ofi_arquivo_gravar(ano);
  for (int i=0;i<brreg_count;i++) {
    brreg_t* c=brreg+i;
    if (c->league!=OFI_A || c->cup!=OFI_A_CUP || !brreg_in_year(c,ano) ||
        dia<(int)c->first-3) continue;
    uint32_t a[32],b[52],v[BRREG_GROUPS][BRREG_GROUP_SIZE]={{0}};
    int dinamico=ofi_abertura_ano(ano,a,b);
    if (dinamico<0) return;
    if (!dinamico) memcpy(a,ofia_abertura,sizeof a);
    int partidas=br_reg_matches(OFI_A,ano,NULL);
    if (partidas) {
      unsigned char* r=get_rec(OFI_A);
      if (rec_count(r)!=32) return;
      for (unsigned j=0;j<32;j++) if (!has_club(rec_clubs(r),32,a[j]<<14)) return;
    }
    for (unsigned j=0;j<32;j++) v[j/4][j%4]=a[j];
    if (!brreg_apply_field(c,v) || !dinamico || partidas || dia>c->first) return;
    for (unsigned j=0;j<32;j++) a[j]=canon_club(a[j]<<14);
    ofi_a_publicar(a);
    return;
  }
}
