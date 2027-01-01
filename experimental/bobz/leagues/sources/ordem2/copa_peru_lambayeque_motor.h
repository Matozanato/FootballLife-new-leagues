/* FL27 0.4.1b: decisão por pontos somente nas voltas de Lambayeque 2026. */
#define PE_LAMB_FIM_RVA 0x4493d0u
#define PE_LAMB_FIM_CALL_RVA 0x44991cu
#define PE_LAMB_ESTADO_PARTIDA_RVA 0x36f3dc8u

static const unsigned char* pe_lamb_ida_no_registro(const unsigned char* volta, int ano)
{
  const uint16_t rid=PE_LAMB_CHAVE;
  if (!volta || *(const uint16_t*)(volta+8)!=ano ||
      (ano!=2026 && !pe_local_regulamento(ano,PE_LAMB_LIGA))) return NULL;
  uint32_t regra=*(const uint32_t*)(volta+4);
  unsigned kind=(regra>>16)&0xfff;
  if ((uint16_t)regra!=rid || ((regra>>28)&3)!=1 || (volta[7]&0x40) ||
      kind<0x32 || kind>0x34) return NULL;
  uint16_t id=*(const uint16_t*)volta;
  if (!id || id==0xffff || ko_match(id)!=volta) return NULL;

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
    ida=ko_match(ids[0]);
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

static uint8_t pe_lamb_penaltis(uint16_t id)
{
#ifdef PE_AREQUIPA_PROVINCIAL
  if (pe_areq_penaltis_diretos(id)) return 1;
#endif
  return pe_lamb_eh_volta(id) ? 1 : ((pe_lamb_opcao_fn)(uintptr_t)(g_base+PE_LAMB_PK_RVA))(id);
}

static uint8_t pe_lamb_prorrogacao(uint16_t id)
{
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
  {PE_LAMB_FIM_CALL_RVA,PE_LAMB_FIM_RVA,pe_lamb_fim_da_volta,{0xe8,0xaf,0xfa,0xff,0xff,0x8b,0xd0,0xeb,0x05}},
  {PE_LAMB_IA_CALL_RVA,PE_LAMB_IA_DECIDIDA_RVA,pe_lamb_ia_decidida,{0xe8,0xcd,0xe9,0xff,0xff,0x84,0xc0,0x0f,0x85}},
  {0x1526702u,PE_LAMB_ET_RVA,pe_lamb_prorrogacao,{0xe8,0x29,0x5a,0xff,0xff,0x0f,0xb6,0xd0,0x49}},
  {0x1526793u,PE_LAMB_PK_RVA,pe_lamb_penaltis,{0xe8,0xe8,0x6d,0xff,0xff,0x0f,0xb6,0xd0,0x49}},
  {0x1332e56u,PE_LAMB_PK_RVA,pe_lamb_penaltis,{0xe8,0x25,0xa7,0x1e,0x00,0x84,0xc0,0x75,0x3f}},
  {0x1332ea1u,PE_LAMB_ET_RVA,pe_lamb_prorrogacao,{0xe8,0x8a,0x92,0x1e,0x00,0x84,0xc0,0x74,0x17}},
  {0x1332ec4u,PE_LAMB_PK_RVA,pe_lamb_penaltis,{0xe8,0xb7,0xa6,0x1e,0x00,0x84,0xc0,0x74,0x17}},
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
  const unsigned char fim[]={0x48,0x89,0x5c,0x24,0x10,0x48,0x89,0x74,0x24,0x18};
  const unsigned char ia[]={0x40,0x55,0x57,0x48,0x83,0xec,0x28,0x8b,0x42,0x04};
  const unsigned char match_id[]={0x0f,0xb7,0x41,0x08,0xc3};
  return !memcmp((const void*)(uintptr_t)(base+PE_LAMB_FIM_RVA),fim,sizeof fim) &&
         !memcmp((const void*)(uintptr_t)(base+PE_LAMB_IA_DECIDIDA_RVA),ia,sizeof ia) &&
         !memcmp((const void*)(uintptr_t)(base+0x1854f00u),match_id,sizeof match_id);
}

static void pe_lamb_instalar(uint64_t base)
{
  int configurado=0;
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
