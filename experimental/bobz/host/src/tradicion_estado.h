#ifndef BR_KIND_KO
#define BR_KIND_KO 46u
#endif

#define TC_REG 63002u
#define TC_ARQUIVO 65480u

static unsigned tc_corte(unsigned g)
{
  return tc_jogos[g]-tc_janeiro[g];
}

static int tc_ler(unsigned g,int ano,int janeiro,uint32_t* placares)
{
  unsigned ini=janeiro?tc_corte(g):0,fim=janeiro?tc_jogos[g]:tc_corte(g);
  uint16_t rid=TC_REG+g+(janeiro?4:0);
  uint32_t cap=0;
  const unsigned char* m=br_matches(&cap);
  memset(placares+ini,0,(fim-ini)*sizeof *placares);
  for (unsigned i=0;m && i<cap;i++,m+=MATCH_STRIDE) {
    if (*(const uint16_t*)m==UINT16_MAX || *(const uint16_t*)(m+4)!=rid ||
        *(const uint16_t*)(m+8)!=ano || m[6]>=BR_KIND_KO || !(m[7]&0x40)) continue;
    uint32_t h=*(const uint32_t*)(m+0x14)>>14,b=*(const uint32_t*)(m+0x18)>>14;
    unsigned j=ini;
    while (j<fim && (pe_inf_tradicion_time(janeiro?ano-1:ano,g,tc_mandos[g][j][0])!=h ||
                     pe_inf_tradicion_time(janeiro?ano-1:ano,g,tc_mandos[g][j][1])!=b)) j++;
    if (j==fim || placares[j]) return 0;
    placares[j]=65536u|((uint32_t)m[0x1c]<<8)|m[0x1f];
  }
  return 1;
}

static int tc_arquivo_ler(unsigned g,int ano,uint32_t* placares)
{
  uint32_t v[31];
  unsigned n=tc_corte(g);
  if (fl26_swiss_kept_table(TC_ARQUIVO+g,365,v,31)!=(int)(n+1) || v[0]!=(uint32_t)ano) return 0;
  memcpy(placares,v+1,n*sizeof *placares);
  return 1;
}

static int tc_arquivar(unsigned g,int ano)
{
  uint32_t v[31]={(uint32_t)ano};
  if (tc_arquivo_ler(g,ano,v+1)) return 1;
  if (!tc_ler(g,ano,0,v+1)) return 0;
  unsigned n=tc_corte(g);
  for (unsigned i=1;i<=n;i++) if (!(v[i]&65536u)) return 0;
  chsc_reter(TC_ARQUIVO+g,v,n+1);
  return 1;
}

static void tc_somar(br_row_t* r,int p,int q)
{
  r->played++;r->pts+=p>q?3:p==q;r->w+=p>q;r->gf+=p;r->gd+=p-q;
}

static int tc_tabela(unsigned g,int ano,int em_janeiro,br_row_t* t)
{
  uint32_t p[30]={0};
  if (!tc_arquivo_ler(g,ano,p) && !tc_ler(g,ano,0,p)) return 0;
  if (em_janeiro && !tc_ler(g,ano+1,1,p)) return 0;
  for (unsigned j=0;j<tc_larguras[g];j++) t[j]=(br_row_t){.club=canon_club(pe_inf_tradicion_time(ano,g,j)<<14),.pos=(int)j};
  for (unsigned j=0;j<tc_jogos[g];j++) if (p[j]&65536u) {
    int x=(p[j]>>8)&255,y=p[j]&255;
    tc_somar(t+tc_mandos[g][j][0],x,y);
    tc_somar(t+tc_mandos[g][j][1],y,x);
  }
  return 1;
}
