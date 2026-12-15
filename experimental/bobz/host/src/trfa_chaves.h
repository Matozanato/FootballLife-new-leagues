#include "trfa_chave_2026.h"

static const uint8_t trfa_duelos[8][5]={
  {8,4,2,1,0},{8,4,2,1,0},{8,4,2,1,0},{4,8,4,2,1},
  {4,4,2,1,0},{4,8,4,2,1},{4,4,2,1,0},{6,8,4,2,1}
};
static const uint8_t trfa_kinds[]={50,51,52,53,54,55};
static const uint16_t trfa_datas[]={283,297,311,325,339,353};

static int trfa_chave_reg(uint16_t rid)
{
  unsigned char* rec=get_rec(rid);
  return rec && *(const uint32_t*)(rec+0x80)==TRFA_CID;
}

#include "trfa_2027_runtime.h"

static int trfa_resultado(int ano,unsigned regiao,unsigned fase,uint32_t* vencedores,uint32_t* perdedores)
{
  unsigned n=trfa_duelos[regiao][fase];
  if (!n) return 0;
  brreg_t config={.league=trfa_regs[regiao],.cup=trfa_regs[regiao]+1024,.year=ano};
  brreg_phase_t etapa={.count=n,.second=1};
  return brreg_kind_results(&config,trfa_kinds[fase],&etapa,vencedores,perdedores)?(int)n:0;
}

static unsigned trfa_classificados(unsigned regiao,unsigned fase,int ano,uint32_t* campo)
{
  unsigned total=0;
  if (!fase) {
    int n=fl26_swiss_trfa_classify(ano,regiao,2,campo,16);
    return n>0?(unsigned)n:0;
  }
  int n=trfa_resultado(ano,regiao,fase-1,campo,NULL);
  if (!n) return 0;
  total=(unsigned)n;
  for (unsigned i=0;i<total;i++) campo[i]>>=14;
  if (fase==1) {
    n=fl26_swiss_trfa_classify(ano,regiao,3,campo+total,16-(int)total);
    if (n<0) return 0;
    total+=(unsigned)n;
  }
  return total;
}

static void trfa_ordem(unsigned regiao,unsigned fase,int ano,const uint32_t* ids,uint32_t* campo,unsigned n)
{
  if (fase==4) {

    unsigned primeiro=regiao==5?1:0;
    campo[0]=canon_club(ids[primeiro]<<14);
    campo[1]=canon_club(ids[1-primeiro]<<14);
    return;
  }
  const uint32_t* desenho=trfa_chave_2026[fase][regiao];
  unsigned i=0;
  if (ano==2026) for (;i<n;i++) {
    unsigned j=0;
    while (j<n && desenho[i]!=ids[j]) j++;
    if (j==n) break;
    campo[i]=canon_club(ids[j]<<14);
  }
  if (i==n) return;

  uint32_t sorteio=(uint32_t)ano*257u+(regiao+1)*79u+fase;
  for (i=0;i<n;i++) campo[i]=ids[i];
  for (i=1;i<n;i++) for (unsigned j=i;j && campo[j]<campo[j-1];j--) {
    uint32_t t=campo[j]; campo[j]=campo[j-1]; campo[j-1]=t;
  }
  for (i=n;i>1;i--) {
    sorteio=sorteio*1664525u+1013904223u;
    unsigned j=sorteio%i;
    uint32_t t=campo[i-1]; campo[i-1]=campo[j]; campo[j]=t;
  }
  for (i=0;i<n;i++) campo[i]=canon_club(campo[i]<<14);
}

static int trfa_finalistas(int ano,uint32_t* campeoes,uint32_t* vice)
{
  for (unsigned r=0;r<8;r++) {
    unsigned fase=trfa_duelos[r][4]?4:3;
    if (trfa_resultado(ano,r,fase,campeoes+r,vice+r)!=1) return 0;
  }
  return 1;
}

__declspec(dllexport) int fl26_swiss_trfa_access(int year,uint32_t* federal,uint32_t* interior)
{
  if (year!=2026 || !federal || !interior || !trfa_field(TRFA_CID)) return 0;
  uint32_t campeoes[8],vice[12],acesso[4];
  if (!trfa_finalistas(year,campeoes,vice)) return 0;
  brreg_t final={.cup=trfa_regs[0]+1024,.year=year};
  brreg_phase_t etapa={.count=4};
  if (!brreg_kind_results(&final,trfa_kinds[5],&etapa,acesso,vice+8)) return 0;
  for (unsigned i=0;i<4;i++) federal[i]=acesso[i]>>14;
  for (unsigned i=0;i<12;i++) interior[i]=vice[i]>>14;
  return 4;
}

#define TRFA_FECHO 65514u

static int trfa_arquivar(int ano)
{
  uint32_t v[17]={(uint32_t)ano};
  if (fl26_swiss_kept_table(TRFA_FECHO,100,v,17)==17 && v[0]==(uint32_t)ano) return 1;
  if (fl26_swiss_trfa_access(ano,v+1,v+5)!=4) return 0;
  v[0]=(uint32_t)ano;
  chsc_reter(TRFA_FECHO,v,17);
  return 1;
}

__declspec(dllexport) int fl26_swiss_trfa_abertura(int ano,uint32_t* out,int cap)
{
  uint32_t v[17];
  if (ano!=2026 || !out || cap<16 || orc_cal_year()!=ano+1 ||
      fl26_swiss_kept_table(TRFA_FECHO,100,v,17)!=17 || v[0]!=(uint32_t)ano) return 0;
  memcpy(out,v+1,16*sizeof *out);
  return 16;
}

static void trfa_tick(int ano,int dia)
{

  uint32_t plano[65];
  if (ano==2027 && ti_leitura(ano,plano)==2) {trfa27_tick(ano,dia);return;}
  if (ano<2026 || dia<(int)trfa_datas[0]-3 || dia>=365 || !trfa_field(TRFA_CID)) return;
  if (dia>=trfa_datas[5] && g_base && trfa_arquivar(ano)) return;
  for (unsigned r=0;r<8;r++) {
    uint16_t reg=trfa_regs[r]+1024;
    if (!trfa_chave_reg(reg)) continue;
    for (unsigned f=0;f<5;f++) {
      unsigned duelos=trfa_duelos[r][f];
      int ida=trfa_datas[f],volta=ida+7;
      if (!duelos || dia<ida-3 || dia>=volta) continue;
      uint8_t kind=trfa_kinds[f];
      uint32_t campo[16],inscritos[16],presentes[2];
      unsigned n=trfa_classificados(r,f,ano,inscritos);
      if (n!=2*duelos) {

        static int dito[8][5];
        if (dito[r][f]!=ano) {
          dito[r][f]=ano;
          logf("fl26swiss: TRFA %d, regiao %u fase %u -- %u classificado(s) para %u vagas: a fase espera (G-35)",
               ano,r,f+1,n,2*duelos);
        }
        continue;
      }
      br_new_edition(reg,&kind,1,ano,"Regional Federal Amateur");
      if (!br_round_legs(reg,kind,ano,duelos,presentes) ||
          (presentes[0]==(1u<<duelos)-1 && presentes[1]==presentes[0])) continue;
      trfa_ordem(r,f,ano,inscritos,campo,n);

      if (brreg_schedule(reg,kind,campo,duelos,ano,dia,ida,volta,trfa_datas[f+1]-1,
                         "Regional Federal Amateur")) br_list(reg,campo,n);
    }
  }
  int final=trfa_datas[5];
  if (dia<final-3 || dia>final+2) return;
  uint16_t reg=trfa_regs[0]+1024;
  uint8_t kind=trfa_kinds[5];
  uint32_t vencedores[8],vice[8],presentes[2];
  if (!trfa_chave_reg(reg) || !trfa_finalistas(ano,vencedores,vice)) return;
  br_new_edition(reg,&kind,1,ano,"Regional Federal Amateur: Etapa Final");
  if (!br_round_legs(reg,kind,ano,4,presentes) || presentes[0]==15) return;

  uint32_t campo[8]={vencedores[0],vencedores[3],vencedores[1],vencedores[2],
                    vencedores[4],vencedores[7],vencedores[5],vencedores[6]};
  if (brreg_schedule(reg,kind,campo,4,ano,dia,final,0,final+2,"Regional Federal Amateur: Etapa Final"))
    br_list(reg,campo,8);
}
