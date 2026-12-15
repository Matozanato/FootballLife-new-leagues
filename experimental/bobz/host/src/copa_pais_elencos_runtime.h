#define CPL_ANO 2026
#define CPL_EDICOES 2u
#define CPL_CORTE 222
#define CPL_TID 152000u
#define CPL_MARCA 0x43504c31u
#define CPL_MARCA_DUPLA 0x43504c32u
#define CPL_AUSENTE (SR_LISTA+1u)
_Static_assert(2+CPL_EDICOES*(1+SR_LISTA)<=FINAL_MAX,"sidecar Copa Pais");

typedef struct {
  uint32_t clubes[SR_CLUBES],pids[SR_LISTA];
  uint8_t n;
} cpl_lista;

typedef struct { const uint32_t* pids; unsigned n; } cpl_estado;
static cpl_lista cpl_listas[CPL_EDICOES][SR_COPA_PAIS_TIMES];

static int cpl_edicao(unsigned ano) { return ano>=CPL_ANO && ano<CPL_ANO+CPL_EDICOES; }

static int cpl_regional(uint32_t tid)
{
  return tid>=CPL_TID && tid<CPL_TID+SR_COPA_PAIS_TIMES;
}

__declspec(dllexport) int fl26_swiss_pais_lista(const uint32_t* v,int n)
{
  if (!v || n<3 || !cpl_edicao(v[0]) || !cpl_regional(v[1]) || !v[2] || v[2]>SR_CLUBES ||
      n!=3+(int)v[2]+SR_LISTA) return 0;
  unsigned pos=v[1]-CPL_TID;
  cpl_lista* listas=cpl_listas[v[0]-CPL_ANO];
  cpl_lista l={.n=(uint8_t)v[2]};
  for (unsigned i=0;i<l.n;i++) {
    uint32_t c=v[3+i];
    if (!c || c>=0x3ffff || sr_regional(c) || cpl_regional(c)) return 0;
    for (unsigned j=0;j<i;j++) if (l.clubes[j]==c) return 0;
    l.clubes[i]=c;
  }
  for (unsigned i=0;i<SR_LISTA;i++) {
    uint32_t p=v[3+l.n+i];
    if (!p || p>=262144) return 0;
    for (unsigned j=0;j<i;j++) if (l.pids[j]==p) return 0;
    for (unsigned t=0;t<SR_COPA_PAIS_TIMES;t++) if (t!=pos)
      for (unsigned j=0;j<SR_LISTA;j++) if (listas[t].pids[j]==p) return 0;
    l.pids[i]=p;
  }
  cpl_lista* atual=listas+pos;
  if (atual->n) return atual->n==l.n && !memcmp(atual->clubes,l.clubes,sizeof l.clubes) &&
                     !memcmp(atual->pids,l.pids,sizeof l.pids);
  *atual=l;
  return 1;
}

static int cpl_vinculos(void* bloco,const cpl_lista* l,const uint32_t* pids,unsigned n,
                        uint64_t* handles)
{
  for (unsigned c=0;c<l->n;c++) {
    uint32_t h;
    const unsigned char* t=sr_ler_time(bloco,l->clubes[c],&h);
    if (!t || (t[0x426]&0x7f)>45) return 0;
    for (unsigned k=0;k<(t[0x426]&0x7f);k++) {
      uint64_t v;
      memcpy(&v,t+0x14c+8*k,sizeof v);
      unsigned j=0;
      while (j<n && v>>32!=pids[j]) j++;
      if (j==n) continue;
      if (handles[j] || !sr_ler_atleta(bloco,v)) return 0;
      handles[j]=v;
    }
  }
  return 1;
}

static int cpl_ler_estado(const final_t* salvo,cpl_estado* listas)
{
  if (!salvo) return 1;
  if (salvo->n<2 || salvo->n>FINAL_MAX) return 0;
  const uint32_t* v=salvo->club;
  if (v[0]==CPL_ANO && v[1]==CPL_MARCA && salvo->n<=2+SR_LISTA) {
    listas[0]=(cpl_estado){v+2,salvo->n-2};
    return 1;
  }
  if (v[0]!=CPL_ANO+1 || v[1]!=CPL_MARCA_DUPLA) return 0;
  unsigned k=2;
  for (unsigned i=0;i<CPL_EDICOES;i++) {
    if (k>=salvo->n) return 0;
    unsigned n=v[k++];
    if (n==CPL_AUSENTE) continue;
    if (n>SR_LISTA || n>salvo->n-k) return 0;
    for (unsigned j=0;j<n;j++) if (!v[k+j] || v[k+j]>=262144) return 0;
    listas[i]=(cpl_estado){v+k,n};
    k+=n;
  }
  return k==salvo->n;
}

static void cpl_reter_estado(unsigned pos,unsigned ed,const cpl_estado* listas,const uint64_t* hs,unsigned n)
{
  uint32_t pids[SR_LISTA];
  for (unsigned i=0;i<n;i++) pids[i]=(uint32_t)(hs[i]>>32);
  uint32_t v[FINAL_MAX]={CPL_ANO,CPL_MARCA};
  unsigned k=2;
  if (!ed && !listas[1].pids) {
    memcpy(v+k,pids,n*sizeof *pids);k+=n;
  } else {
    v[0]=CPL_ANO+1;v[1]=CPL_MARCA_DUPLA;
    for (unsigned i=0;i<CPL_EDICOES;i++) {
      cpl_estado l=i==ed?(cpl_estado){pids,n}:listas[i];
      v[k++]=l.pids?l.n:CPL_AUSENTE;
      if (l.pids) { memcpy(v+k,l.pids,l.n*sizeof *v);k+=l.n; }
    }
  }
  chsc_reter((uint16_t)(SR_COPA_PAIS_ESTADO+pos),v,k);
}

static int cpl_apurar_dinamico(void* bloco,int ano,int dia)
{
  uint64_t atletas[SR_COPA_PAIS_TIMES][SR_LISTA];
  unsigned char* regionais[SR_COPA_PAIS_TIMES];
  uint8_t restaurado[SR_COPA_PAIS_TIMES],vistos[262144/8]={0};
  unsigned novos=0;
  for (unsigned pos=0;pos<SR_COPA_PAIS_TIMES;pos++) {
    const cpl_lista* l=cpl_listas[CPL_EDICOES-1]+pos;
    uint32_t h;
    regionais[pos]=sr_ler_time(bloco,CPL_TID+pos,&h);
    const unsigned char* t=regionais[pos];
    if (!l->n || !t || (t[0x41c]&0x7f)!=123 || (t[0x426]&0x7f)>91) return 0;
    final_t* salvo=final_of((uint16_t)(SR_COPA_PAIS_ESTADO+pos));
    restaurado[pos]=salvo && sr_recuperar((unsigned)ano,salvo->club,salvo->n,atletas[pos]);
    if (!restaurado[pos]) {
      if (dia!=CPL_CORTE) return 0;
      sr_time doadores={.id=CPL_TID+pos,.n=l->n};
      memcpy(doadores.clubes,l->clubes,sizeof doadores.clubes);
      if (!sr_convocar(bloco,&doadores,NULL,atletas[pos],vistos)) return 0;
      novos+=salvo==NULL;
    }
    for (unsigned j=0;j<SR_LISTA;j++) {
      unsigned pid=(unsigned)(atletas[pos][j]>>32);
      if (pid>=262144 || !sr_ler_atleta(bloco,atletas[pos][j]) || (vistos[pid/8]&(1u<<(pid%8)))) return 0;
      vistos[pid/8]|=(uint8_t)(1u<<(pid%8));
    }
  }
  if (novos+g_nfinal>FINAL_N) return 0;
  uint32_t dados[1+2*SR_LISTA];
  unsigned convocados=0;
  for (unsigned pos=0;pos<SR_COPA_PAIS_TIMES;pos++) {
    if (!restaurado[pos]) {
      chsc_reter((uint16_t)(SR_COPA_PAIS_ESTADO+pos),dados,sr_guardar((unsigned)ano,atletas[pos],dados));
      convocados++;
    }
    sr_gravar_elenco(regionais[pos],atletas[pos],SR_LISTA);
  }
  if (convocados) logf("fl26swiss: Copa Pais %d -- sem lista do ano: %u selecoes convocadas dos clubes doadores de %d (HOM-02-19b)",
                       ano,convocados,CPL_ANO+(int)CPL_EDICOES-1);
  return SR_COPA_PAIS_TIMES;
}

static int cpl_apurar(void* bloco,int ano,int dia)
{
  if (!bloco || dia<CPL_CORTE) return 0;
  if (!cpl_edicao((unsigned)ano)) return ano>=CPL_ANO+(int)CPL_EDICOES?cpl_apurar_dinamico(bloco,ano,dia):0;
  unsigned ed=(unsigned)ano-CPL_ANO;
  cpl_estado retidos[SR_COPA_PAIS_TIMES][CPL_EDICOES]={0};
  unsigned char* regionais[SR_COPA_PAIS_TIMES];
  uint64_t elencos[SR_COPA_PAIS_TIMES][SR_LISTA]={{0}};
  unsigned tamanhos[SR_COPA_PAIS_TIMES],alterado[SR_COPA_PAIS_TIMES],novos=0;
  for (unsigned pos=0;pos<SR_COPA_PAIS_TIMES;pos++) {
    const cpl_lista* l=cpl_listas[ed]+pos;
    uint16_t r=SR_COPA_PAIS_ESTADO+pos;
    uint32_t h;
    regionais[pos]=sr_ler_time(bloco,CPL_TID+pos,&h);
    const unsigned char* t=regionais[pos];
    if (!l->n || !t || (t[0x41c]&0x7f)!=123 || (t[0x426]&0x7f)>91) return 0;
    final_t* salvo=final_of(r);
    unsigned n=SR_LISTA;
    const uint32_t* pids=l->pids;
    if (!cpl_ler_estado(salvo,retidos[pos])) return 0;
    cpl_estado* atual=retidos[pos]+ed;
    if (atual->pids) {
      n=atual->n;pids=atual->pids;
      unsigned j=0;
      for (unsigned k=0;k<n;k++) {
        while (j<SR_LISTA && pids[k]!=l->pids[j]) j++;
        if (j==SR_LISTA) return 0;
        j++;
      }
    } else {
      if (dia!=CPL_CORTE) return 0;
      novos+=salvo==NULL;
    }
    uint64_t* v=elencos[pos];
    if (!cpl_vinculos(bloco,l,pids,n,v)) return 0;
    unsigned m=0;
    for (unsigned k=0;k<n;k++) if (v[k]) v[m++]=v[k];
    tamanhos[pos]=m;alterado[pos]=!atual->pids || m!=n;
  }
  if (novos+g_nfinal>FINAL_N) return 0;
  for (unsigned pos=0;pos<SR_COPA_PAIS_TIMES;pos++) {
    unsigned n=tamanhos[pos];
    if (alterado[pos]) cpl_reter_estado(pos,ed,retidos[pos],elencos[pos],n);
    sr_gravar_elenco_variavel(regionais[pos],elencos[pos],n);
  }
  return SR_COPA_PAIS_TIMES;
}

__declspec(dllexport) int fl26_swiss_pais_elencos(void)
{
  return cpl_apurar(orc_blk(),orc_cal_year(),today());
}
