static unsigned char copas[8][0x314], rounds[8][6][0x210];
typedef struct {unsigned region,phase,home,away,x,y,w;} jogo_publicado_t;
static jogo_publicado_t replay[246];
static unsigned testes_de_chave, alternativa;

static unsigned char* trfa_reg_chave(uint16_t id)
{
  for (unsigned i=0;i<8;i++) if (trfa_regs[i]+1024==id) return copas[i];
  return NULL;
}

static unsigned char* trfa_rodada(uint16_t rid,uint32_t kind)
{
  for (unsigned i=0;i<8;i++) if (trfa_regs[i]+1024==rid && kind>=50 && kind<=55)
    return rounds[i][kind-50];
  return NULL;
}

static unsigned char* trfa_jogo(uint16_t id) {return id<total?jogos[id]:NULL;}

static void trfa_preencher(unsigned jogo,unsigned rid,unsigned kind,uint32_t a,uint32_t b,int perna)
{
  unsigned char* m=jogos[jogo];
  memset(m,0,MATCH_STRIDE);
  *(uint16_t*)m=jogo;
  *(uint16_t*)(m+4)=rid;
  m[6]=(uint8_t)kind;
  *(uint16_t*)(m+8)=2026;
  *(uint32_t*)(m+0x14)=a;
  *(uint32_t*)(m+0x18)=b;
  unsigned region=0;
  while (trfa_regs[region]+1024!=rid) region++;
  for (unsigned i=0;i<246 && kind<54;i++) {
    jogo_publicado_t p=replay[i];
    if (p.region!=region || p.phase+50!=kind || p.home!=a>>14 || p.away!=b>>14) continue;
    if (p.x!=255) {
      m[0x1c]=p.x;
      m[0x1f]=p.y;
    } else {
      m[0x1e]=5;
      m[0x21]=4;
    }
    if (perna==1 && p.w) {
      m[0x1e]=p.w==p.home?5:4;
      m[0x21]=p.w==p.away?5:4;
    }
    testes_de_chave++;
    return;
  }
  assert(kind>=54);
  m[0x1c]=(!perna && (kind!=55 || !alternativa))?2:0;
  m[0x1f]=kind==55 && alternativa?2:0;
}

static int trfa_gravar_chave(uint16_t rid,uint8_t kind,uint32_t* campo,unsigned duelos,int ida,int volta)
{
  unsigned char* rd=trfa_rodada(rid,kind);
  assert(rd && !ko_slots(rd));
  rd[0x204]=(uint8_t)duelos;
  assert(ida==trfa_datas[kind-50] && (kind==55?volta==0:volta==ida+7));
  for (unsigned i=0;i<duelos;i++) {
    assert(total+(volta!=0)<900);
    uint32_t* slot=ko_slot(rd,i);
    uint32_t a=campo[2*i],b=campo[2*i+1];
    slot[0]=a;slot[1]=b;slot[2]=UINT32_MAX;slot[3]=i<<22;
    uint16_t* legs=(uint16_t*)(slot+2);
    legs[0]=(uint16_t)total;
    trfa_preencher(total++,rid,kind,a,b,0);
    if (volta) {
      legs[1]=(uint16_t)total;
      trfa_preencher(total++,rid,kind,b,a,1);
    }
  }
  return 1;
}

static void testar_chaves(void)
{
  for (unsigned i=0;i<246;i++) {
    jogo_publicado_t p={ler(),ler(),ler(),ler(),ler(),ler(),ler()};
    replay[i]=p;
  }
  for (unsigned r=0;r<8;r++) {
    *(uint16_t*)copas[r]=(uint16_t)(trfa_regs[r]+1024);
    *(uint32_t*)(copas[r]+0x80)=825;
  }
  uint32_t federal0[4];
  for (alternativa=0;alternativa<2;alternativa++) {
    memset(rounds,0,sizeof rounds);
    total=632;
    testes_de_chave=0;
    uint32_t federal[4],interior[12];
    trfa_tick(2027,trfa_datas[0]);assert(total==632);
    for (unsigned f=0;f<=5;f++) {
      unsigned antes=total;
      assert(!fl26_swiss_trfa_access(2026,federal,interior));
      trfa_tick(2026,trfa_datas[f]);
      unsigned total_esperado=0;
      for (unsigned r=0;r<8 && f<5;r++) total_esperado+=2*trfa_duelos[r][f];
      if (f==5) total_esperado=4;
      assert(total==antes+total_esperado);
      trfa_tick(2026,trfa_datas[f]);assert(total==antes+total_esperado);
      for (unsigned i=antes;i<total;i++) jogos[i][7]=0x40;
    }
    assert(testes_de_chave==246 && fl26_swiss_trfa_access(2026,federal,interior)==4);
    for (unsigned i=0;i<4;i++) {
      for (unsigned j=0;j<12;j++) assert(federal[i]!=interior[j]);
      if (!alternativa) federal0[i]=federal[i];
      else assert(federal0[i]!=federal[i]);
    }
#ifdef TRFA_FECHO
    g_base=1;g_nfinal=0;
    trfa_tick(2026,trfa_datas[5]+1);
    memset(rounds,0,sizeof rounds);
    ano=2027;
    uint32_t arquivo[16];assert(fl26_swiss_trfa_abertura(2026,arquivo,16)==16);
    assert(!memcmp(federal,arquivo,sizeof federal) && !memcmp(interior,arquivo+4,sizeof interior));
    assert(!fl26_swiss_trfa_abertura(2025,arquivo,16));
    ano=2026;g_base=0;
#endif
  }
  total=632;
  puts("246 mandos publicados, duas finais alternativas, quatro vagas ao Federal A e 12 ao Interior.");
#ifdef TRFA_FECHO
  puts("As 16 vagas permanecem legíveis em janeiro após a remoção das partidas decisivas.");
#endif
}
