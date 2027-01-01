static int ti_pos(const uint32_t* ids,unsigned n,uint32_t t)
{
  for (unsigned i=0;i<n;i++) if (ids[i]==t) return (int)i;
  return -1;
}

static int ti_lista(const uint32_t* ids,unsigned n)
{
  for (unsigned i=0;i<n;i++) if (!ids[i] || ids[i]>262143 || ti_pos(ids,i,ids[i])>=0) return 0;
  return 1;
}

static int ti_inscricao(const uint32_t* plano,const uint32_t* regional,const uint32_t* federal,
                        const uint32_t* inscritos_regional,unsigned n)
{
  if (plano[0]!=2027 || !ti_lista(plano+1,64) || !ti_lista(regional,16) || !ti_lista(federal,6)) return 0;
  for (unsigned i=0;i<16;i++)
    if ((ti_pos(plano+1,64,regional[i])>=0)!=(i>=4)) return 0;
  for (unsigned i=0;i<6;i++)
    if ((ti_pos(plano+1,64,federal[i])>=0)!=(i>=2) || ti_pos(regional,16,federal[i])>=0) return 0;
  for (unsigned i=0;i<n;i++) if (ti_pos(plano+1,64,inscritos_regional[i])>=0) return 0;
  return 1;
}

static int ti_cortes(const uint32_t* plano,const uint32_t* tabelas,uint32_t* sementes,uint32_t* descensos)
{
  if (plano[0]!=2027 || !ti_lista(plano+1,64) || !ti_lista(tabelas,64)) return 0;
  for (unsigned g=0;g<4;g++) {
    const uint32_t* z=plano+1+16*g;const uint32_t* t=tabelas+16*g;
    unsigned queda[2]={0};
    for (unsigned i=0;i<16;i++) if (ti_pos(z,16,t[i])<0) return 0;
    for (unsigned i=0;i<4;i++) sementes[i*4+g]=t[i];
    for (unsigned j=16;j;j--) {
      int regiao=ti_pos(z,16,t[j-1])/8;
      if (queda[regiao]<2) {
        descensos[4*g+2*regiao+1-queda[regiao]]=t[j-1];
        queda[regiao]++;
      }
    }
    if (queda[0]!=2 || queda[1]!=2 || ti_pos(descensos+4*g,4,t[0])>=0 ||
        ti_pos(descensos+4*g,4,t[1])>=0 || ti_pos(descensos+4*g,4,t[2])>=0 ||
        ti_pos(descensos+4*g,4,t[3])>=0) return 0;
  }
  return 1;
}

static void ti_pares(const uint32_t* s,unsigned n,uint32_t* jogos)
{
  for (unsigned i=0;i<n;i++) {jogos[2*i]=s[2*n-1-i];jogos[2*i+1]=s[i];}
}

static int ti_saida(const uint32_t* quartas,const uint32_t* repescagem,const uint32_t* descensos,uint32_t* out)
{
  uint32_t acesso[6];memcpy(acesso,quartas,4*sizeof *acesso);
  memcpy(acesso+4,repescagem,2*sizeof *acesso);
  if (!ti_lista(acesso,6) || !ti_lista(descensos,16)) return 0;
  for (unsigned i=0;i<6;i++) if (ti_pos(descensos,16,acesso[i])>=0) return 0;
  memcpy(out,acesso,sizeof acesso);
  return 1;
}
