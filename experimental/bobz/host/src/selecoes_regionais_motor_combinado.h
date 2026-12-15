static const sro_fase* sro_fase_da_volta(const unsigned char* m,int ano)
{
  if (!m || *(const uint16_t*)(m+8)!=ano) return NULL;
  uint32_t reg=*(const uint32_t*)(m+4);
  if (((reg>>28)&3)!=1 || (m[7]&0x40)) return NULL;
  unsigned kind=(reg>>16)&0xfff;
  if ((uint16_t)reg!=SRO_RID) return sru_fase_projetada((uint16_t)reg,kind,ano);
  if (!sro_em_edicao(ano)) return NULL;
  for (unsigned i=0;i<SRO_FASES;i++) if (kind==sro_fases[i].kind) return sro_fases+i;
  return NULL;
}

static const unsigned char* sro_ida_da_volta(const unsigned char* m,const sro_fase* fase,int ano)
{
  if (!fase) return NULL;
  uint16_t id=*(const uint16_t*)m;
  if (!id || id==0xffff || ko_match_rk(id,*(const uint16_t*)(m+4),m[6])!=m) return NULL;
  uint16_t rid=*(const uint16_t*)(m+4);
  unsigned cid=rid==SRO_RID?SRO_CID:SRU_CID;
  unsigned char* round=ko_round(rid,fase->kind);
  int n=ko_slots(round);
  if (n!=fase->n) return NULL;
  uint32_t casa=*(const uint32_t*)(m+0x14),fora=*(const uint32_t*)(m+0x18);
  if (!sr_mesma_federacao(casa>>14,cid) || !sr_mesma_federacao(fora>>14,cid) || same_club(casa,fora)) return NULL;
  const unsigned char* ida=NULL;
  for (int i=0;i<n;i++) {
    const uint32_t* slot=ko_slot(round,i);
    const uint16_t* ids=(const uint16_t*)(slot+2);
    if (ids[1]!=id) continue;
    if (ida || !ids[0] || ids[0]==id || !same_club(fora,slot[0]) || !same_club(casa,slot[1])) return NULL;
    ida=ko_slot_match(round,i,0);
    if (!ida || *(const uint16_t*)(ida+4)!=rid || *(const uint16_t*)(ida+8)!=ano || !(ida[7]&0x40) ||
        !same_club(fora,*(const uint32_t*)(ida+0x14)) || !same_club(casa,*(const uint32_t*)(ida+0x18))) return NULL;
  }
  return ida;
}

static const sro_fase* sro_opcao(uint16_t id)
{
  if (!pe_lamb_motor_ativo || !id || id==0xffff) return NULL;
  const unsigned char* m=ko_match(id);
  int ano=orc_cal_year();
  const sro_fase* fase=sro_fase_da_volta(m,ano);
  return sro_ida_da_volta(m,fase,ano)?fase:NULL;
}

static uint8_t sro_ia_gols_fora(uint16_t id)
{
  typedef uint8_t (*original_fn)(uint16_t);
  return sro_opcao(id)?0:((original_fn)(uintptr_t)(g_base+0x151c240u))(id);
}

static int sro_ia_resultado(const unsigned char* volta,int ano)
{
  const sro_fase* fase=sro_fase_da_volta(volta,ano);
  const unsigned char* ida=sro_ida_da_volta(volta,fase,ano);
  return ida?!sro_equilibrio(fase,ida[0x1c],ida[0x1f],volta[0x1c],volta[0x1f]):-1;
}

static int sro_fim_humano(void* processo,int extra)
{
  typedef void* (*placar_fn)(const void*);
  typedef uint8_t (*gols_fn)(const void*,int);
  if (!pe_lamb_motor_ativo || (!sro_ativo && !sru_abertura_ativa())) return -1;
  const unsigned char* owner=((owner_fn)(uintptr_t)(g_base+OWNER_RVA))();
  const unsigned char* menu=owner?*(const unsigned char* const*)(owner+0x50):NULL;
  if (!menu) return -1;
  const unsigned char* info=menu+0x35960;
  uint16_t id=*(const uint16_t*)(info+8);
  if (info[0xc]!=1 || !id || id==0xffff) return -1;
  const unsigned char* volta=ko_match(id);
  int ano=orc_cal_year();
  const sro_fase* fase=sro_fase_da_volta(volta,ano);
  const unsigned char* ida=sro_ida_da_volta(volta,fase,ano);
  if (!ida || (extra && !fase->final) ||
      !same_club(*(const uint32_t*)(info+0x138),*(const uint32_t*)(volta+0x14)) ||
      !same_club(*(const uint32_t*)(info+0x7c8),*(const uint32_t*)(volta+0x18))) return -1;
  const unsigned char* jogo=*(const unsigned char* const*)(g_base+PE_LAMB_ESTADO_PARTIDA_RVA);
  const unsigned char* regras=jogo?*(const unsigned char* const*)(jogo+0x2c0):NULL;
  if (!regras || !!regras[0x66]!=fase->final || !regras[0x67] ||
      regras[0x6a]!=ida[0x1c] || regras[0x6b]!=ida[0x1f]) return -1;
  const unsigned char* instancia=*(const unsigned char* const*)((const unsigned char*)processo+0x17860);
  const unsigned char* partida=instancia?*(const unsigned char* const*)instancia:NULL;
  const unsigned char* placar=partida?*(const unsigned char* const*)(partida+0xe0):NULL;
  if (!placar) return -1;
  placar=((placar_fn)(uintptr_t)(g_base+0xa3e8a0u))(placar);
  if (!placar) return -1;
  gols_fn gols=(gols_fn)(uintptr_t)(g_base+0x8c9df0u);
  const unsigned char* fora=placar+0x59650;
  if (extra) return gols(placar,2)+gols(placar,3)==gols(fora,2)+gols(fora,3)?8:10;
  if (!sro_equilibrio(fase,ida[0x1c],ida[0x1f],gols(placar,5),gols(fora,5))) return 10;
  if (!fase->final) return 8;
  typedef void (*iniciar_extra_fn)(void*,unsigned);
  ((iniciar_extra_fn)(uintptr_t)(g_base+0x443e30u))(processo,regras[0x65]);
  return 4;
}

static int sro_fim_prorrogacao(void* processo)
{
  int fase=sro_fim_humano(processo,1);
  typedef int (*original_fn)(void*);
  return fase>=0?fase:((original_fn)(uintptr_t)(g_base+0x4499d0u))(processo);
}
