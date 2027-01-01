/* Identificadores do clube nas operações puras, handles apenas na gravação. */
static int pe_inf_pos(const uint32_t* v,unsigned n,uint32_t id)
{
  for (unsigned i=0;i<n;i++) if (v[i]==id) return (int)i;
  return -1;
}

static int pe_inf_lista(const uint32_t* v,unsigned n)
{
  for (unsigned i=0;i<n;i++) if (!v[i] || v[i]>0x3ffffu || pe_inf_pos(v,i,v[i])>=0) return 0;
  return 1;
}

static int pe_inf_liga2(uint32_t campo[18],const uint32_t* v)
{
  if (!pe_inf_lista(campo,18) || !pe_inf_lista(v,13)) return 0;
  int a=pe_inf_pos(campo,18,v[0]),b=pe_inf_pos(campo,18,v[1]);
  if (a<0 || b<0 || pe_inf_pos(campo,18,v[2])>=0 || pe_inf_pos(campo,18,v[11])>=0) return 0;
  campo[a]=v[2];campo[b]=v[11];
  return 1;
}

static int pe_inf_liga3(const uint32_t anterior[37],const uint32_t v[13],const uint32_t tradicao[4],
                        const uint8_t preferencias[4][4],uint32_t nova[4][8])
{
  const unsigned larguras[]={9,10,9,9};
  if (!pe_inf_lista(anterior,37) || !pe_inf_lista(v,13) || !pe_inf_lista(tradicao,4) ||
      pe_inf_pos(anterior,37,v[2])<0 || pe_inf_pos(v,13,tradicao[0])>=0) return 0;
  const uint32_t novos[]={v[0],v[1],v[12],tradicao[0]};
  for (unsigned i=0;i<4;i++) if (pe_inf_pos(anterior,37,novos[i])>=0) return 0;
  unsigned usados[4]={0};
  uint32_t proj[4][8];
  for (unsigned g=0,k=0;g<4;g++) {
    unsigned queda=0;
    for (unsigned i=0;i<larguras[g];i++) {
      uint32_t t=anterior[k++];
      if (t==v[3+2*g] || t==v[4+2*g]) {queda++;continue;}
      if (t==v[2]) continue;
      if (usados[g]==8) return 0;
      proj[g][usados[g]++]=t;
    }
    if (queda!=2) return 0;
  }
  for (unsigned i=0;i<4;i++) {
    unsigned j=0;
    while (j<4 && preferencias[i][j]<4 && usados[preferencias[i][j]]==8) j++;
    if (j==4 || preferencias[i][j]>=4) return 0;
    unsigned g=preferencias[i][j];
    proj[g][usados[g]++]=novos[i];
  }
  for (unsigned g=0;g<4;g++) if (usados[g]!=8) return 0;
  memcpy(nova,proj,sizeof proj);
  return 1;
}
