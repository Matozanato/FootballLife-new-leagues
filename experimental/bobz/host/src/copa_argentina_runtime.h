#include "copa_argentina_2026.h"

#define CA_CUP 59u
#define CA_A 1083u
#define CA_B 2107u
#define CA_ELITE 65524u
#define CA_CAMPO 65466u

static int ca_ativa(void)
{
  const unsigned char* r=get_rec(CA_B);
  return r && *(const uint32_t*)(r+0x80)==49;
}

static int ca_propria(uint16_t r)
{
  return (r==CA_A || r==CA_B || r==CA_CUP) && ca_ativa();
}

static int ca_porta_fechada(uint32_t reg)
{
  return reg==CA_CUP && ca_ativa();
}

static int ca_campo_guardado(int ano,uint32_t* t)
{
  for (unsigned h=0;h<2;h++) {
    uint32_t v[33];
    if (fl26_swiss_kept_table(CA_CAMPO+h,390,v,33)!=33 || v[0]!=(uint32_t)ano) return 0;
    for (unsigned i=0;i<32;i++) t[32*h+i]=canon_club(v[1+i]<<14);
  }
  return 1;
}

static int ca_campo_novo(int ano,uint32_t* t);
static int ca_campo(int ano,uint32_t* t)
{
  if (ca_campo_guardado(ano,t)) return 1;
  if (!ca_campo_novo(ano,t)) return 0;
  for (unsigned h=0;h<2;h++) {
    uint32_t v[33]={(uint32_t)ano};
    for (unsigned i=0;i<32;i++) v[1+i]=t[32*h+i]>>14;
    chsc_reter((uint16_t)(CA_CAMPO+h),v,33);
  }
  return 1;
}

static int ca_hoje=-1;
static int ca_campo_novo(int ano,uint32_t* t)
{
  if (ano==2026) {
    for (unsigned i=0;i<64;i++) t[i]=canon_club(ca_participantes[i]<<14);
    return 1;
  }
  uint32_t elite[30],na[21],met[9],fed[10],cabe[32],class[32];
  int qe=fl26_swiss_kept_table(CA_ELITE,120,elite,30),qn=fl26_swiss_nacional_fechamento(ano-1,na,21),
      qm=fl26_swiss_kept_table(METRO_REDUCIDO,120,met,5),qc=fl26_swiss_kept_table(PC_CHAVE,120,met+5,4),
      qf=fl26_swiss_kept_table(FA_REV,120,fed,10);
  int fechou=qe==30 && qn==21 && qm==5 && qc==4 && qf==10;
  if (!fechou && ano!=2027) {

    if (ca_hoje<ca_datas[0][0]-3) return 0;
    uint32_t v[2][33];
    int reserva=fl26_swiss_kept_table(CA_CAMPO,390,v[0],33)==33 && v[0][0]==(uint32_t)ano-1 &&
                fl26_swiss_kept_table(CA_CAMPO+1,390,v[1],33)==33 && v[1][0]==(uint32_t)ano-1;
    static int dito;
    if (dito!=ano) {
      dito=ano;
      logf("fl26swiss: Copa Argentina %d -- fechamentos de %d incompletos (elite %d/30, Primera Nacional %d/21, "
           "reducido %d/5, Primera C %d/4, Federal A %d/10): %s (E3)",ano,ano-1,qe,qn,qm,qc,qf,
           reserva?"campo do ano anterior, novo sorteio":"sem campo de reserva, edicao nao aberta");
    }
    if (!reserva) return 0;
    for (unsigned i=0;i<64;i++) (i&1?class:cabe)[i/2]=v[i/32][1+i%32];
  } else {
    if (!fechou) {
      memcpy(elite,ca_projetado,30*sizeof *elite);
      memcpy(na+6,ca_projetado+30,15*sizeof *na);
      memcpy(met,ca_projetado+45,9*sizeof *met);
      memcpy(fed,ca_projetado+54,10*sizeof *fed);
      na[0]=140192;na[1]=141259;
    }
    memcpy(cabe,elite,30*sizeof *cabe);
    unsigned sementes=30,n=0;
    for (unsigned i=6;i<21;i++) {
      if (na[i]==na[0] || na[i]==na[1]) cabe[sementes++]=na[i];
      else class[n++]=na[i];
    }

    while(sementes<32) cabe[sementes++]=class[--n];
    memcpy(class+13,met,9*sizeof *class);memcpy(class+22,fed,10*sizeof *class);
  }
  for(unsigned i=0;i<32;i++) {
    if(!cabe[i] || !class[i]) return 0;
    for(unsigned j=0;j<32;j++) if(cabe[i]==class[j] || (j<i && (cabe[i]==cabe[j] || class[i]==class[j]))) return 0;
  }
  unsigned seed=(unsigned)ano*17041u+59u;
  for(unsigned i=31;i;i--) {
    unsigned p=br_verde_sorteio(&seed)%(i+1),q=br_verde_sorteio(&seed)%(i+1);
    uint32_t a=cabe[i],b=class[i];cabe[i]=cabe[p];cabe[p]=a;class[i]=class[q];class[q]=b;
  }
  for(unsigned i=0;i<32;i++){t[2*i]=canon_club(cabe[i]<<14);t[2*i+1]=canon_club(class[i]<<14);}
  return 1;
}

static void ca_metropolitana(int ano)
{
  for(int i=0;i<brreg_count;i++) {
    brreg_t c=brreg[i];
    if (!brreg_in_year(&c,ano)) continue;
    c.year=ano;
    uint32_t segundo;
    br_row_t gr[BRREG_GROUPS][BRREG_GROUP_SIZE], geral[BRREG_GROUP_SIZE];
    int n;
    if (c.league==METRO_LIGA && c.cup==METRO_REDUCIDO && brreg_results(&c,2,&segundo,NULL) &&
        (n=brreg_tables(&c,ano,gr,geral))>=20) {
      uint32_t g[5]={geral[0].club>>14,segundo>>14};
      for(int j=1,k=2;j<n && k<5;j++)
        if(!same_club(geral[j].club,segundo)) g[k++]=geral[j].club>>14;
      chsc_reter(METRO_REDUCIDO,g,5);
    }
    if (pc_config(&c) && brreg_tables(&c,ano,gr,geral)>0) {
      uint32_t g[4]={0};
      if(fl26_swiss_pc_promovidos(ano,g,2)!=2)continue;
      for(unsigned z=0;z<2;z++) for(unsigned j=0;j<14;j++) {
        uint32_t id=gr[z][j].club>>14;
        if(id && id!=g[0] && id!=g[1]) {g[z+2]=id;break;}
      }
      if (g[2] && g[3]) chsc_reter(PC_CHAVE,g,4);
    }
  }
}

static uint32_t ca_campeao(int ano)
{
  uint32_t vence;
  return chcup_edicao(CA_CUP,54,ano,1,0,&vence,NULL)?vence:0;
}

static void ca_tick(int ano,int hoje)
{
  if (!ca_ativa() || ano<2026) return;
  if (hoje>=315) {
    unsigned char* r=get_rec(30);
    if(r && rec_count(r)==30) {
      uint32_t elite[30];
      for(unsigned i=0;i<30;i++) elite[i]=rec_clubs(r)[i]>>14;
      chsc_reter(CA_ELITE,elite,30);
    }
    ca_metropolitana(ano);
  }
  uint32_t campo[64],vencedores[32];
  ca_hoje=hoje;
  if (!ca_campo(ano,campo)) return;
  unsigned id[]={CA_A,CA_B,CA_CUP,CA_CUP,CA_CUP,CA_CUP,CA_CUP};
  uint8_t fase[]={50,50,50,51,52,53,54};
  unsigned duelos[]={16,16,16,8,4,2,1};
  unsigned offset[]={0,16,32,48,56,60,62};
  for(unsigned f=0,j=0;f<7;f++) {
    unsigned n=duelos[f],d=offset[f];
    uint32_t* t=campo+(f==1?32:0);
    chcup_agendar(id[f],fase[f],ano,hoje,t,n,ca_datas+d,ca_datas[d][0],ca_datas[d+n-1][0]+8);
    uint32_t* out=vencedores+(f==1?16:0);
    if (f==0) continue;
    if (f==1 && !chcup_edicao(CA_A,50,ano,16,0,vencedores,NULL)) return;
    if (!chcup_edicao(id[f],fase[f],ano,n,0,out,NULL)) return;
    if (f==6) break;
    unsigned q=f==1?32:n;
    for(unsigned i=0;i<q;i++) campo[i]=vencedores[ca_proximos[j++]];
  }
  uint32_t trofeus[2];
  if (chcup_edicao(CA_CUP,54,ano,1,0,trofeus,trofeus+1)) {
    trofeus[0]>>=14;trofeus[1]>>=14;chsc_reter(CA_CUP,trofeus,2);
  }
}

__declspec(dllexport) int fl26_swiss_copa_argentina_fechamento(int ano,uint32_t* out,int cap)
{
  if (!ca_ativa() || !out || cap<2 || orc_cal_year()!=ano+1) return 0;
  return fl26_swiss_kept_table(CA_CUP,120,out,2);
}
