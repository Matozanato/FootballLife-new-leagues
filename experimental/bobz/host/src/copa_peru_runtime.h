#include "copa_peru_2026.h"

#define CPERU_CID 833u
#define CPERU_REG 62984u
#define CPERU_CHAVE 64008u
static uint16_t cperu_registrando;
static const uint16_t cperu_regs[]={62984,62985,62986,62987,62988,62989};
static const uint8_t cperu_kind[]={50,51,52,53,54};
static void cperu_listar(uint16_t,const uint32_t*,unsigned);
#include "copa_peru_locais_runtime.h"
#include "copa_peru_tacna_runtime.h"

static int cperu_ativo(void)
{
  unsigned char* r=get_rec(cperu_regs[5]);
  return r && *(const uint32_t*)(r+0x80)==CPERU_CID;
}

static int cperu_proprio(uint16_t r)
{
  return (r==CPERU_CHAVE || (r>=CPERU_REG && r<=cperu_regs[5])) && cperu_ativo();
}

typedef struct {uint32_t i;uint16_t id,ano;uint32_t casa,fora;uint8_t mes,dia;} cperu_velha_t;

static unsigned cperu_velhas(uint16_t r,int ano,cperu_velha_t* v,unsigned max)
{
  uint32_t cap=0;unsigned char* mt=br_matches(&cap);unsigned n=0;
  for (uint32_t i=0;mt && i<cap && n<max;i++) {
    const unsigned char* m=mt+(size_t)i*MATCH_STRIDE;
    if (*(const uint16_t*)m==0xffff || *(const uint16_t*)(m+4)!=r || *(const uint16_t*)(m+8)==(uint16_t)ano ||
        !(m[7]&0x40)) continue;
    v[n++]=(cperu_velha_t){i,*(const uint16_t*)m,*(const uint16_t*)(m+8),*(const uint32_t*)(m+0x14),
                            *(const uint32_t*)(m+0x18),m[10],m[11]};
  }
  return n;
}

static void cperu_listar(uint16_t r,const uint32_t* campo,unsigned n)
{
  static cperu_velha_t velhas[256];
  int ano=orc_cal_year();
  unsigned nv=ano>0?cperu_velhas(r,ano,velhas,256):0;

  unsigned esvaziadas=0;
  for (uint32_t k=0;ano>0 && k<64;k++) {
    unsigned char* rodada=ko_round(r,k);
    int s=ko_slots(rodada);
    if (s<1 || orc_fresh(r,rodada,ano)) continue;
    for (int i=0;i<s && i<16;i++) memset(ko_slot(rodada,i),0xff,32);
    *(uint32_t*)(rodada+0x204)&=~0x3ffffffu;
    esvaziadas++;
  }
  cperu_registrando=r;
  orc_list(r,campo,n);
  start_stage(0,r);
  struct {uint16_t *b,*e,*c;} args={&r,&r+1,&r+1};
  ((regall_fn)(uintptr_t)(g_base+REGALL_RVA))(0,&args);
  run_flush();
  cperu_registrando=0;
  uint32_t cap=0;unsigned char* mt=nv?br_matches(&cap):NULL;unsigned voltaram=0;
  for (unsigned k=0;mt && k<nv;k++) {
    if (velhas[k].i>=cap) continue;
    unsigned char* m=mt+(size_t)velhas[k].i*MATCH_STRIDE;
    if (*(const uint16_t*)m!=velhas[k].id || *(const uint16_t*)(m+4)!=r || *(const uint16_t*)(m+8)!=(uint16_t)ano ||
        !(m[7]&0x40) || *(const uint32_t*)(m+0x14)!=velhas[k].casa || *(const uint32_t*)(m+0x18)!=velhas[k].fora)
      continue;
    *(uint16_t*)(m+8)=velhas[k].ano;voltaram++;
  }
  if (nv || esvaziadas)
    logf("fl26swiss: Copa Peru -- reg %u registered for %d: %u match(es) of an earlier edition, %u put back in their year,"
         " %u round(s) of it emptied first",r,ano,nv,voltaram,esvaziadas);
}

static int cperu_montar(unsigned grupo,int ano,int abrir)
{
  unsigned n=grupo%2?12:13;
  uint16_t rid=cperu_regs[grupo];
  uint32_t grade[4+26*3]={rid,2*n|BRGRID_RETURN,2,2*n},campo[26];
  unsigned j=0;
  for (unsigned i=0;i<n;i++) {
    uint32_t a=pe_local_time(ano,cperu_pares[grupo][i][0]),b=pe_local_time(ano,cperu_pares[grupo][i][1]);
    campo[2*i]=canon_club(a<<14);campo[2*i+1]=canon_club(b<<14);
    grade[4+3*j]=1;grade[5+3*j]=a;grade[6+3*j]=b;j++;
    grade[4+3*j]=2;grade[5+3*j]=b;grade[6+3*j]=a;j++;
  }
  if (fl26_swiss_brgrid(grade,4+3*j)!=(int)j) return 0;
  if (abrir && !br_reg_matches(rid,ano,NULL)) cperu_listar(rid,campo,2*n);
  return 1;
}

typedef struct {br_row_t row;int relativo,fora[4];} cperu_linha;
static int cperu_ordem(const void* a,const void* b)
{
  const cperu_linha *x=a,*y=b;
  if (x->row.pts!=y->row.pts) return y->row.pts-x->row.pts;
  if (x->relativo!=y->relativo) return y->relativo-x->relativo;
  if (x->row.gd!=y->row.gd) return y->row.gd-x->row.gd;
  if (x->row.gf!=y->row.gf) return y->row.gf-x->row.gf;
  for (unsigned i=0;i<4;i++) if (x->fora[i]!=y->fora[i]) return y->fora[i]-x->fora[i];
  return 0;
}

static int cperu_tabela(int ano,cperu_linha tabela[50],int completo)
{
  br_row_t t[50];
  for (unsigned i=0;i<50;i++) t[i]=(br_row_t){.club=canon_club(pe_local_time(ano,i)<<14)};
  br_count(t,50,cperu_regs,6,ano,0,NULL,0,1);
  for (unsigned i=0;i<50;i++) {
    if (completo && t[i].played!=6) return 0;
    tabela[i]=(cperu_linha){.row=t[i]};
  }
  uint32_t cap=0;const unsigned char* mt=br_matches(&cap);
  for (uint32_t i=0;mt && i<cap;i++) {
    const unsigned char* m=mt+(size_t)i*MATCH_STRIDE;
    if (*(const uint16_t*)m==UINT16_MAX || !(m[7]&0x40) || *(const uint16_t*)(m+8)!=ano) continue;
    uint16_t rid=*(const uint16_t*)(m+4);
    if (rid<CPERU_REG || rid>cperu_regs[5]) continue;
    unsigned a=0,b=0;
    while(a<50 && !same_club(t[a].club,*(const uint32_t*)(m+0x14))) a++;
    while(b<50 && !same_club(t[b].club,*(const uint32_t*)(m+0x18))) b++;
    if (a==50 || b==50 || a==b) return 0;
    int x=m[0x1c],y=m[0x1f],p=x>y?3:x==y,q=y>x?3:x==y;
    tabela[a].relativo+=p*t[b].pts;tabela[b].relativo+=q*t[a].pts;
    tabela[b].fora[0]+=q;tabela[b].fora[1]+=q*t[a].pts;tabela[b].fora[2]+=y-x;tabela[b].fora[3]+=y;
  }
  qsort(tabela,50,sizeof *tabela,cperu_ordem);

  if (completo) desempate_sorteio(tabela,50,sizeof *tabela,cperu_ordem,ano);
  return 1;
}

static int cperu_resultado(int ano,unsigned fase,uint32_t* vence,uint32_t* perde)
{
  brreg_t c={.cup=CPERU_CHAVE,.year=ano};
  brreg_phase_t p={.count=16>>fase,.second=fase<2};
  return brreg_kind_results(&c,cperu_kind[fase],&p,vence,perde);
}

static void cperu_mandos(const cperu_linha* tabela,uint32_t* campo,unsigned n)
{
  for (unsigned i=0;i<n;i++) {
    uint32_t* a=campo+2*i;unsigned p=0;
    while (p<50 && !same_club(a[0],tabela[p].row.club) && !same_club(a[1],tabela[p].row.club)) p++;
    if (p==50) continue;
    int primeiro=0;
    for (unsigned q=0;q<sizeof cperu_preferiu_ida/sizeof *cperu_preferiu_ida;q++)
      primeiro|=(tabela[p].row.club>>14)==cperu_preferiu_ida[q];
    if (primeiro!=same_club(a[0],tabela[p].row.club)) {
      uint32_t c=a[0];a[0]=a[1];a[1]=c;
    }
  }
}

__declspec(dllexport) int fl26_swiss_copa_peru_acessos(int ano,uint32_t* out,int cap)
{
  if (!out || cap<2 || !cperu_ativo()) return 0;
  uint32_t a,b;
  if (!cperu_resultado(ano,4,&a,&b)) return 0;
  out[0]=a>>14;out[1]=b>>14;
  return 2;
}

static void cperu_tick(int ano,int hoje)
{
  if (ano<2026 || hoje<251 || hoje>337 || !cperu_ativo() || !pe_local_abrir_nacional(ano)) return;
  for (unsigned g=0;g<6;g++) {
    int inicio=cperu_abertura[g];
    if (hoje>=inicio-3 && !cperu_montar(g,ano,hoje<=inicio)) return;
  }
  for (unsigned f=0;f<5;f++) {
    unsigned n=16>>f;
    int ida=cperu_cal[f][0],volta=cperu_cal[f][1],ate=cperu_cal[f][2];
    if (hoje<ida-3 || hoje>ate) continue;
    uint8_t kind=cperu_kind[f];
    uint32_t flags[2],campo[32],w[16];
    br_new_edition(CPERU_CHAVE,&kind,1,ano,"Copa Perú");
    if (!br_round_legs(CPERU_CHAVE,kind,ano,n,flags) || br_all_legs(flags,n,volta!=0)) continue;
    cperu_linha t[50];
    if (f<2 && !cperu_tabela(ano,t,1)) continue;
    if (f==0) {
      for (unsigned i=0;i<n;i++) {
        campo[2*i]=t[31-i].row.club;campo[2*i+1]=t[i].row.club;
      }
    } else {
      if (!cperu_resultado(ano,f-1,w,NULL)) continue;
      for (unsigned i=0;i<n;i++) {
        unsigned a=f<=2?i:2*i,b=f<=2?2*n-1-i:2*i+1;
        campo[2*i]=w[a];campo[2*i+1]=w[b];
      }
    }
    if (f<2) cperu_mandos(t,campo,n);
    orc_list(CPERU_CHAVE,campo,2*n);
    brreg_schedule_dates(CPERU_CHAVE,kind,campo,n,ano,hoje,ida,volta,ate,"Copa Perú",cperu_datas[f]);
  }
}
