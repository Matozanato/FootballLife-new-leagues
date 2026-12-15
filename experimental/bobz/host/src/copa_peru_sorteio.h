static int pe_parear(const uint32_t* campo,const unsigned* pos,const uint8_t* distritos,
                     unsigned largura,uint32_t livres,uint32_t* pares)
{
  if (!livres) return 1;
  unsigned a=(unsigned)__builtin_ctz(livres);
  livres&=livres-1;
  for (uint32_t candidatos=livres;candidatos;candidatos&=candidatos-1) {
    unsigned b=(unsigned)__builtin_ctz(candidatos);
    if (pos[a]/largura==pos[b]/largura || distritos[pos[a]]==distritos[pos[b]]) continue;
    if (pe_parear(campo,pos,distritos,largura,livres^(1u<<b),pares+2)) {
      pares[0]=campo[a];pares[1]=campo[b];
      return 1;
    }
  }
  return 0;
}

static int pe_sortear_pares(const uint32_t* apurados,unsigned n,const uint32_t* inscritos,
                            const uint8_t* distritos,unsigned total,unsigned largura,
                            unsigned ano,uint32_t* pares)
{
  if (n<2 || n>20 || n%2 || !largura || total>40 || total%largura) return 0;
  uint32_t campo[20];
  unsigned pos[20];
  uint8_t por_grupo[40]={0},por_distrito[40]={0};
  for (unsigned i=0;i<n;i++) {
    uint32_t id=apurados[i]>>14;
    unsigned p=0,j=i;
    while (p<total && inscritos[p]>>14!=id) p++;
    if (!id || p==total || distritos[p]>=40 ||
        ++por_grupo[p/largura]>2 || ++por_distrito[distritos[p]]>2) return 0;
    while (j && campo[j-1]>>14>id) {
      campo[j]=campo[j-1];pos[j]=pos[j-1];j--;
    }
    if (j && campo[j-1]>>14==id) return 0;
    campo[j]=apurados[i];pos[j]=p;
  }
  uint32_t semente=ano;
  for (unsigned i=n;i>1;i--) {
    semente=semente*1664525u+1013904223u;
    unsigned j=semente%i,p=pos[i-1];
    uint32_t clube=campo[i-1];
    campo[i-1]=campo[j];pos[i-1]=pos[j];
    campo[j]=clube;pos[j]=p;
  }
  return pe_parear(campo,pos,distritos,largura,(1u<<n)-1,pares);
}
