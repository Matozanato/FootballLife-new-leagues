#define PE_LAMB_FIM_RVA 0x4493d0u
#define PE_LAMB_FIM_CALL_RVA 0x44991cu
#define PE_LAMB_ESTADO_PARTIDA_RVA 0x36f3dc8u

#include "selecoes_regionais_motor_combinado.h"

static const unsigned char* pe_lamb_ida_no_registro(const unsigned char* volta, int ano)
{
  const uint16_t rid=PE_LAMB_CHAVE;
  if (!volta || *(const uint16_t*)(volta+8)!=ano || (ano!=2026 && !pe_local_regulamento(ano,PE_LAMB_LIGA))) return NULL;
  uint32_t regra=*(const uint32_t*)(volta+4);
  unsigned kind=(regra>>16)&0xfff;
  if ((uint16_t)regra!=rid || ((regra>>28)&3)!=1 || (volta[7]&0x40) ||
      kind<0x32 || kind>0x34) return NULL;
  uint16_t id=*(const uint16_t*)volta;
  if (!id || id==0xffff || ko_match_rk(id,rid,kind)!=volta) return NULL;

  const uint32_t casa=*(const uint32_t*)(volta+0x14), fora=*(const uint32_t*)(volta+0x18);
  if (!(casa>>14) || !(fora>>14) || same_club(casa,fora)) return NULL;
  const unsigned char* ida=NULL;
  unsigned char* round=ko_round(rid,kind);
  int count=ko_slots(round);
  if (count>16) return NULL;
  for (int i=0;i<count;i++) {
    const uint32_t* slot=ko_slot(round,i);
    const uint16_t* ids=(const uint16_t*)(slot+2);
    if (ids[1]!=id) continue;
    if (ida || !ids[0] || ids[0]==id || !same_club(fora,slot[0]) || !same_club(casa,slot[1])) return NULL;
    ida=ko_slot_match(round,i,0);
    if (!ida || *(const uint16_t*)(ida+4)!=rid || *(const uint16_t*)(ida+8)!=ano ||
        !(ida[7]&0x40) || !same_club(fora,*(const uint32_t*)(ida+0x14)) ||
        !same_club(casa,*(const uint32_t*)(ida+0x18))) return NULL;
  }
  return ida;
}

static const unsigned char* pe_lamb_ida_da_volta(const unsigned char* info, int ano)
{
  uint16_t id=*(const uint16_t*)(info+8);
  if (info[0xc]!=1 || !id || id==0xffff) return NULL;
  const unsigned char* volta=ko_match(id);
  if (!volta || !same_club(*(const uint32_t*)(info+0x138),*(const uint32_t*)(volta+0x14)) ||
      !same_club(*(const uint32_t*)(info+0x7c8),*(const uint32_t*)(volta+0x18))) return NULL;
  return pe_lamb_ida_no_registro(volta,ano);
}

static int pe_lamb_empate_em_pontos(const unsigned char* ida, int casa_volta, int fora_volta)
{
  int primeira=ida[0x1c]-ida[0x1f];
  int segunda=fora_volta-casa_volta;
  return (primeira>0)-(primeira<0)+(segunda>0)-(segunda<0)==0;
}

static int pe_lamb_fim_da_volta(void* processo)
{
  int ofi=sro_fim_humano(processo,0);
  if (ofi>=0) return ofi;
  typedef int (*fim_fn)(void*);
  typedef void* (*placar_fn)(const void*);
  typedef uint8_t (*gols_fn)(const void*, int);
  fim_fn original=(fim_fn)(uintptr_t)(g_base+PE_LAMB_FIM_RVA);
  if (!pe_lamb_motor_ativo) return original(processo);
  const unsigned char* owner=((owner_fn)(uintptr_t)(g_base+OWNER_RVA))();
  const unsigned char* menu=owner ? *(const unsigned char* const*)(owner+0x50) : NULL;
  const unsigned char* jogo=*(const unsigned char* const*)(g_base+PE_LAMB_ESTADO_PARTIDA_RVA);
  const unsigned char* regras=jogo ? *(const unsigned char* const*)(jogo+0x2c0) : NULL;
  if (!menu || !regras || regras[0x66] || !regras[0x67]) return original(processo);

  const unsigned char* ida=pe_lamb_ida_da_volta(menu+0x35960,orc_cal_year());
  const unsigned char* instancia=*(const unsigned char* const*)((const unsigned char*)processo+0x17860);
  const unsigned char* partida=instancia ? *(const unsigned char* const*)instancia : NULL;
  const unsigned char* placar=partida ? *(const unsigned char* const*)(partida+0xe0) : NULL;
  if (!ida || !placar || regras[0x6a]!=ida[0x1c] || regras[0x6b]!=ida[0x1f]) return original(processo);
  placar=((placar_fn)(uintptr_t)(g_base+0xa3e8a0u))(placar);
  if (!placar) return original(processo);

  gols_fn gols=(gols_fn)(uintptr_t)(g_base+0x8c9df0u);
  return pe_lamb_empate_em_pontos(ida,gols(placar,5),gols(placar+0x59650,5)) ? 8 : 10;
}

#define PE_LAMB_IA_DECIDIDA_RVA 0x1331810u
#define PE_LAMB_IA_CALL_RVA 0x1332e3eu

static uint8_t pe_lamb_ia_decidida(void* processo, unsigned char* volta)
{
  if (pe_lamb_motor_ativo && volta && sru_final_em_jogo(*(const uint16_t*)volta) &&
      ko_match_rk(*(const uint16_t*)volta,*(const uint16_t*)(volta+4),volta[6])==volta) return volta[0x1c]!=volta[0x1f];
  int ofi=pe_lamb_motor_ativo?sro_ia_resultado(volta,orc_cal_year()):-1;
  if (ofi>=0) return (uint8_t)ofi;
  typedef uint8_t (*decidida_fn)(void*,unsigned char*);
  decidida_fn original=(decidida_fn)(uintptr_t)(g_base+PE_LAMB_IA_DECIDIDA_RVA);
  const unsigned char* ida=pe_lamb_motor_ativo && volta ? pe_lamb_ida_no_registro(volta,orc_cal_year()):NULL;
  return ida ? !pe_lamb_empate_em_pontos(ida,volta[0x1c],volta[0x1f]) : original(processo,volta);
}

static int pe_lamb_eh_volta(uint16_t id)
{
  return pe_lamb_motor_ativo && id && id!=0xffff && pe_lamb_ida_no_registro(ko_match(id),orc_cal_year());
}

#define PE_LAMB_ET_RVA 0x151c130u
#define PE_LAMB_PK_RVA 0x151d580u

typedef uint8_t (*pe_lamb_opcao_fn)(uint16_t);

#ifdef PE_AREQUIPA_PROVINCIAL
static int pe_areq_penaltis_diretos(uint16_t id)
{
  const unsigned char* m=pe_lamb_motor_ativo && id && id!=0xffff?ko_match(id):NULL;
  if (!m || !pe_areq_rid(PE_AREQ_HEX,*(const uint16_t*)(m+8))) return 0;
  const uint32_t regra=*(const uint32_t*)(m+4);
  unsigned fase=(regra>>16)&0xfff,perna=(regra>>28)&3;
  return (uint16_t)regra==PE_AREQ_CHAVE &&
         ((fase==PE_AREQ_UNICO && perna==2) || (fase==PE_AREQ_IDA && perna==1));
}
#endif

static int br_desempate_regional(uint16_t id, uint8_t* pk)
{
  const unsigned char* m = id && id != 0xffff ? ko_match(id) : NULL;
  if (!m) return 0;
  uint32_t regra = *(const uint32_t*)(m + 4);
  unsigned cup = (uint16_t)regra, fase = (regra >> 16) & 0xfff, perna = (regra >> 28) & 3;
  if (cup == 64130 && (fase == 51 || fase == 52)) { *pk = 0; return 1; }
  if (cup == 1017 && fase == 51) { *pk = 1; return 1; }
  if ((cup == 64130 && fase == 54) || (cup == 1017 && fase >= 52 && fase <= 53) ||
      (cup == 73 && fase >= 50 && fase <= 53) || (cup == 78 && fase >= 48 && fase <= 53)) {
    if (perna > 1) return 0;
    *pk = perna == 1;
    return 1;
  }
  return 0;
}

static int br_g06(uint16_t id, uint8_t* pk)
{
  const unsigned char* m = id && id != 0xffff ? ko_match(id) : NULL;
  if (!m) return 0;
  uint32_t regra = *(const uint32_t*)(m + 4);
  unsigned rid = (uint16_t)regra, fase = (regra >> 16) & 0xfff;
  switch (rid) {
    case 788: case 789: case 812: case 820: case 821:
    case 126: case 1250: case 2174: case 3198: case 3412: case 4222: case 5459:
      *pk = 2; return 1;
    case 543: if (fase < 46 || fase > 53) return 0; *pk = 2; return 1;
    case 838: *pk = fase <= 52 ? 0 : 2; return 1;
  }
  return 0;
}

static int br_piramide_ko(uint16_t id, uint8_t* pk)
{
  static const struct { uint16_t rid; uint8_t fase, tipo; } T[] = {
    {77, 53, 2}, {64287, 52, 1}, {64287, 53, 1}, {64288, 51, 1}, {64288, 52, 1}, {64288, 53, 1}, {64289, 52, 1},
    {64289, 53, 2}, {64290, 52, 2}, {64290, 53, 1}, {64291, 52, 2}, {64291, 53, 2}, {64292, 51, 1}, {64292, 52, 2},
    {64292, 53, 2}, {64296, 53, 1}, {64304, 53, 1}, {64295, 53, 1}};
  const unsigned char* m = id && id != 0xffff ? ko_match(id) : NULL;
  if (!m) return 0;
  uint32_t regra = *(const uint32_t*)(m + 4);
  unsigned rid = (uint16_t)regra, fase = (regra >> 16) & 0xfff, perna = (regra >> 28) & 3;
  for (unsigned i = 0; i < sizeof T / sizeof *T; i++)
    if (T[i].rid == rid && T[i].fase == fase) {
      if (T[i].tipo == 2 && perna > 1) return 0;
      *pk = T[i].tipo == 2 ? perna == 1 : 1;
      return 1;
    }
  return 0;
}

static int br_g25(uint16_t id, uint8_t* pk)
{
  const unsigned char* m = id && id != 0xffff ? ko_match(id) : NULL;
  if (!m) return 0;
  uint32_t regra = *(const uint32_t*)(m + 4);
  unsigned rid = (uint16_t)regra, fase = (regra >> 16) & 0xfff;
  switch (rid) {
    case 1018: case 1019: case 816: case 798: case 809: case 987: case 734: case 844: case 185: case 813: case 69: case 71: case 803: case 842: case 826: case 827: case 794: case 172: case 835: case 840: case 989:
      *pk = 2; return 1;
    case 819: *pk = fase <= 51 ? 0 : 2; return 1;
    case 817: *pk = fase <= 52 ? 0 : 2; return 1;
  }
  return 0;
}

static uint8_t pe_lamb_penaltis(uint16_t id)
{
  if (pb_descenso_regra_partida(id)) return 1;
  uint8_t des;
  if (br_desempate_regional(id, &des)) return des;
  if (br_g06(id, &des) && des != 2) return des;
  if (br_piramide_ko(id, &des)) return des;
  if (br_g25(id, &des) && des != 2) return des;
  if (pe_lamb_motor_ativo && co_atos_n && id && id!=0xffff) {
    int dimayor=co_desempate_opcoes(id,ko_match(id),orc_cal_year());
    if (dimayor>=0) return (uint8_t)dimayor;
  }
  if (pe_lamb_motor_ativo && sru_final_em_jogo(id)) return 1;
  if (sro_opcao(id)) return 1;
#ifdef PE_AREQUIPA_PROVINCIAL
  if (pe_areq_penaltis_diretos(id)) return 1;
#endif
  return pe_lamb_eh_volta(id) ? 1 : ((pe_lamb_opcao_fn)(uintptr_t)(g_base+PE_LAMB_PK_RVA))(id);
}

static uint8_t pe_lamb_prorrogacao(uint16_t id)
{
  if (pb_descenso_regra_partida(id)) return 1;
  uint8_t des;
  if (br_desempate_regional(id, &des)) return 0;
  if (br_g06(id, &des)) return 0;
  if (br_piramide_ko(id, &des)) return 0;
  if (br_g25(id, &des)) return 0;
  if (pe_lamb_motor_ativo && co_atos_n && id && id!=0xffff) {
    int dimayor=co_desempate_opcoes(id,ko_match(id),orc_cal_year());
    if (dimayor>=0) return (uint8_t)dimayor;
  }
  if (pe_lamb_motor_ativo && sru_final_em_jogo(id)) return 0;
  const sro_fase* ofi=sro_opcao(id);
  if (ofi) return ofi->final;
#ifdef PE_AREQUIPA_PROVINCIAL
  if (pe_areq_penaltis_diretos(id)) return 0;
#endif
  return pe_lamb_eh_volta(id) ? 0 : ((pe_lamb_opcao_fn)(uintptr_t)(g_base+PE_LAMB_ET_RVA))(id);
}

static const struct {
  uint32_t chamada, destino;
  void* funcao;
  unsigned char contexto[9];
} pe_lamb_ganchos[]={
  {0x449909u,0x4499d0u,sro_fim_prorrogacao,{0,0,0,0,0,0,0,0,0}},
  {0x1332b14u,0x151c240u,sro_ia_gols_fora,{0,0,0,0,0,0,0,0,0}},
  {0x1332b2du,PE_LAMB_PK_RVA,pe_lamb_penaltis,{0,0,0,0,0,0,0,0,0}},
  {PE_LAMB_FIM_CALL_RVA,PE_LAMB_FIM_RVA,pe_lamb_fim_da_volta,{0,0,0,0,0,0,0,0,0}},
  {PE_LAMB_IA_CALL_RVA,PE_LAMB_IA_DECIDIDA_RVA,pe_lamb_ia_decidida,{0,0,0,0,0,0,0,0,0}},
  {0x1526702u,PE_LAMB_ET_RVA,pe_lamb_prorrogacao,{0,0,0,0,0,0,0,0,0}},
  {0x1526793u,PE_LAMB_PK_RVA,pe_lamb_penaltis,{0,0,0,0,0,0,0,0,0}},
  {0x1332e56u,PE_LAMB_PK_RVA,pe_lamb_penaltis,{0,0,0,0,0,0,0,0,0}},
  {0x1332ea1u,PE_LAMB_ET_RVA,pe_lamb_prorrogacao,{0,0,0,0,0,0,0,0,0}},
  {0x1332ec4u,PE_LAMB_PK_RVA,pe_lamb_penaltis,{0,0,0,0,0,0,0,0,0}},
};

static int pe_lamb_assinaturas(uint64_t base)
{
  const IMAGE_DOS_HEADER* dos=(const IMAGE_DOS_HEADER*)(uintptr_t)base;
  if (dos->e_magic!=IMAGE_DOS_SIGNATURE || dos->e_lfanew<0 || dos->e_lfanew>0x1000) return 0;
  const IMAGE_NT_HEADERS64* pe=(const IMAGE_NT_HEADERS64*)(uintptr_t)(base+dos->e_lfanew);
  if (pe->Signature!=IMAGE_NT_SIGNATURE || pe->OptionalHeader.SizeOfImage<PE_LAMB_ESTADO_PARTIDA_RVA+sizeof(void*)) return 0;
  for (unsigned i=0;i<sizeof pe_lamb_ganchos/sizeof *pe_lamb_ganchos;i++)
    if (memcmp((const void*)(uintptr_t)(base+pe_lamb_ganchos[i].chamada),pe_lamb_ganchos[i].contexto,
               sizeof pe_lamb_ganchos[i].contexto)) return 0;
  const unsigned char fim[]={0,0,0,0,0,0,0,0,0,0};
  const unsigned char ia[]={0,0,0,0,0,0,0,0,0,0};
  const unsigned char match_id[]={0,0,0,0,0};
  return !memcmp((const void*)(uintptr_t)(base+PE_LAMB_FIM_RVA),fim,sizeof fim) &&
         !memcmp((const void*)(uintptr_t)(base+PE_LAMB_IA_DECIDIDA_RVA),ia,sizeof ia) &&
         !memcmp((const void*)(uintptr_t)(base+0x1854f00u),match_id,sizeof match_id);
}

static void pe_lamb_instalar(uint64_t base)
{
  int configurado=sro_ativo || sru_abertura_ativa();
  for (int i=0;i<brreg_count;i++)
    if (brreg[i].league==PE_LAMB_LIGA && brreg[i].cup==PE_LAMB_CHAVE && brreg[i].year==2026) configurado=1;
#ifdef PE_AREQUIPA_PROVINCIAL
  if (pe_group_config(PE_AREQ_A,2026) && pe_group_config(PE_AREQ_B,2026)) configurado=1;
#endif
  if (!configurado) return;
  if (!pe_lamb_assinaturas(base)) {
    logf("fl26brasil: Lambayeque desativado: assinaturas divergentes");
    return;
  }
  for (unsigned i=0;i<sizeof pe_lamb_ganchos/sizeof *pe_lamb_ganchos;i++) {
    if (call_retarget(base,pe_lamb_ganchos[i].chamada,pe_lamb_ganchos[i].destino,pe_lamb_ganchos[i].funcao)) {
      logf("fl26brasil: Lambayeque desativado: gancho %u indisponivel",i);
      return;
    }
  }
  pe_lamb_motor_ativo=1;
  logf("fl26brasil: Lambayeque 2026: desempate por pontos instalado");
}
