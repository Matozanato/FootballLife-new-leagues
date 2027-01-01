#define APF_C_REG 62464u

typedef struct {br_row_t temporada; int pts_diretos,sg_direto;} apf_c_linha_t;

static int apf_c_comparar(const void* a,const void* b)
{
  const apf_c_linha_t *x=a,*y=b;
  if(x->pts_diretos!=y->pts_diretos)return y->pts_diretos-x->pts_diretos;
  if(x->sg_direto!=y->sg_direto)return y->sg_direto-x->sg_direto;
  if(x->temporada.gd!=y->temporada.gd)return y->temporada.gd-x->temporada.gd;
  return y->temporada.gf-x->temporada.gf;
}

static int apf_c_classificar(int ano,uint32_t* ret,unsigned cap)
{
  unsigned char* r=get_rec(APF_C_REG);
  if(!ret || cap<2 || !r || *(const uint32_t*)(r+0x80)!=831)return 0;
  int n=rec_count(r),jogados;
  if(n!=11 && n!=12)return 0;
  if(br_reg_matches(APF_C_REG,ano,&jogados)!=n*(n-1) || jogados!=n*(n-1))return 0;
  br_row_t linhas[12]={0};
  for(int i=0;i<n;i++)linhas[i]=(br_row_t){.club=rec_clubs(r)[i],.pos=i};
  uint16_t reg=APF_C_REG;
  br_count(linhas,n,&reg,1,ano,0,NULL,0,1);
  for(int i=0;i<n;i++)if(linhas[i].played!=2*(n-1))return 0;
  br_sort(linhas,n);
  uint32_t total=0;
  const unsigned char* partidas=br_matches(&total);
  for(int p=0;p<2;){
    int q=p+1;while(q<n && linhas[p].pts==linhas[q].pts)q++;
    if(q==p+1){ret[p]=linhas[p].club>>14;p=q;continue;}
    apf_c_linha_t parciais[12]={0};
    for(int i=p;i<q;i++)parciais[i-p].temporada=linhas[i];
    for(uint32_t j=0;partidas && j<total;j++){
      const unsigned char* m=partidas+(size_t)j*MATCH_STRIDE;
      if(*(const uint16_t*)m==0xffff || *(const uint16_t*)(m+4)!=APF_C_REG || *(const uint16_t*)(m+8)!=ano)continue;
      uint32_t h=*(const uint32_t*)(m+0x14),a=*(const uint32_t*)(m+0x18);
      int i=0,k=0;
      while(i<q-p && !same_club(parciais[i].temporada.club,h))i++;
      while(k<q-p && !same_club(parciais[k].temporada.club,a))k++;
      if(i==q-p || k==q-p || i==k)continue;
      int saldo=(int)m[0x1c]-m[0x1f];
      parciais[i].pts_diretos+=saldo>0?3:saldo==0;
      parciais[k].pts_diretos+=saldo<0?3:saldo==0;
      parciais[i].sg_direto+=saldo;parciais[k].sg_direto-=saldo;
    }
    qsort(parciais,q-p,sizeof *parciais,apf_c_comparar);
    for(int i=p;i<q && i<2;i++){
      /* O último empate exige jogo extra ou sorteio da APF. */
      if(i+1<q && !apf_c_comparar(parciais+i-p,parciais+i-p+1))return 0;
      ret[i]=parciais[i-p].temporada.club>>14;
    }
    p=q;
  }
  return 2;
}

__declspec(dllexport) int fl26_swiss_apf_c_acessos(int ano,uint32_t* ids,int n)
{
  uint32_t classificados[2];
  if(!ids || n<2 || apf_c_classificar(ano,classificados,2)!=2)return 0;
  memcpy(ids,classificados,sizeof classificados);
  return 2;
}
