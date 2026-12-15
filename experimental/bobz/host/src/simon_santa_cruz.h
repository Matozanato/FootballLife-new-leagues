static uint32_t simon_santa_campo[8];
static int simon_santa_ano;

__declspec(dllexport) int fl26_swiss_simon_santa_cruz(const uint32_t* v,int n)
{
  if (!v || n!=9 || v[0]<2027 || v[0]>2999) return 0;
  for (unsigned i=1;i<9;i++) {
    if (!v[i] || v[i]>=0x3ffffu) return 0;
    for (unsigned j=1;j<i;j++) if (v[i]==v[j]) return 0;
  }
  if (simon_santa_ano)
    return simon_santa_ano==(int)v[0] && !memcmp(simon_santa_campo,v+1,sizeof simon_santa_campo)?n:0;
  simon_santa_ano=v[0];
  memcpy(simon_santa_campo,v+1,sizeof simon_santa_campo);
  return n;
}

static int simon_repor_oito(uint32_t ids[23],const unsigned pos[8],
                             const uint32_t referencia[8],const uint32_t vagas[8])
{
  unsigned usados=0;
  for (unsigned i=0;i<8;i++) {
    for (unsigned j=0;j<i;j++) if (vagas[i]==vagas[j]) return 0;
    if (!vagas[i]) return 0;
    for (unsigned j=0;j<8;j++) if (referencia[j]==vagas[i]) {
      ids[pos[j]]=vagas[i];usados|=1u<<i;
      break;
    }
  }
  unsigned novo=0;
  for (unsigned i=0;i<8;i++) {
    unsigned j=0;
    while (j<8 && vagas[j]!=referencia[i]) j++;
    if (j<8) continue;
    while (usados&(1u<<novo)) novo++;
    ids[pos[i]]=vagas[novo];usados|=1u<<novo;
  }
  return 1;
}

static int simon_sem_pro(const uint32_t ids[23])
{
  unsigned char* pro=get_rec(223);
  if (!pro || rec_count(pro)!=16) return 0;
  for (unsigned i=0;i<23;i++) if (has_club(rec_clubs(pro),16,ids[i]<<14)) return 0;
  return 1;
}

static int simon_repor_promovidos(uint32_t ids[23],const uint32_t anterior[23],uint16_t rid)
{
  unsigned char* pro=get_rec(223),*rec=get_rec(rid);
  if (!pro || rec_count(pro)!=16) return 1;
  for (unsigned i=0;i<23;i++) {
    if (!has_club(rec_clubs(pro),16,ids[i]<<14)) continue;
    uint32_t novo=0;
    for (unsigned j=0;rec && !novo && j<rec_count(rec);j++) {
      uint32_t c=rec_clubs(rec)[j]>>14;
      int usado=!c || has_club(rec_clubs(pro),16,c<<14);
      for (unsigned k=0;k<23;k++) usado|=ids[k]==c || anterior[k]==c;
      if (!usado) novo=c;
    }
    if (!novo) return 0;
    ids[i]=novo;
  }
  return 1;
}
