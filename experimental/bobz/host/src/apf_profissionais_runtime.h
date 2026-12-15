#include "apf_profissionais_historico.h"

#define APF_HI_RET 65506u
static const unsigned apf_prof_hist[]={65500,65503};

static void apf_prof_anterior(unsigned grupo,int ano,uint32_t clube,unsigned* pontos,unsigned* jogos)
{
  const final_t* f=final_of(apf_prof_hist[grupo]+ano%3u);
  if (f && f->n && f->club[0]==(uint32_t)ano) {
    for (unsigned i=1;i+1<f->n;i+=2) if (f->club[i]==clube) {
      *pontos=f->club[i+1]>>8;*jogos=f->club[i+1]&255u;return;
    }
    return;
  }
  if (ano>=2024 && ano<=2026) {
    unsigned col=2u*(ano-2024)+1;
    for (unsigned i=0;i<(grupo?16:12);i++) if (apf_prof_oficial[grupo][i][0]==clube) {
      *pontos=apf_prof_oficial[grupo][i][col];*jogos=apf_prof_oficial[grupo][i][col+1];return;
    }
  }
}

static int apf_prof_quedas(unsigned grupo,int ano,const uint32_t* ids,const unsigned* pontos,unsigned n,uint32_t* out)
{
  unsigned q=grupo?3:2,jogos=grupo?30:44;
  uint32_t memoria[33]={(uint32_t)ano};unsigned pts[16],j[16],ordem[16];
  for (unsigned i=0;i<n;i++) {
    memoria[2*i+1]=ids[i];memoria[2*i+2]=(pontos[i]<<8)|jogos;
    pts[i]=pontos[i];j[i]=jogos;ordem[i]=i;
    for (int y=ano-1;y>=ano-2;y--) {
      unsigned a=0,b=0;apf_prof_anterior(grupo,y,ids[i],&a,&b);
      if (!b) break;
      pts[i]+=a;j[i]+=b;
    }
    for (unsigned k=i;k && (pts[ordem[k]]*j[ordem[k-1]]<pts[ordem[k-1]]*j[ordem[k]] ||
         (pts[ordem[k]]*j[ordem[k-1]]==pts[ordem[k-1]]*j[ordem[k]] &&
          pe2_sorteio(ids[ordem[k]]<<14,ano)<pe2_sorteio(ids[ordem[k-1]]<<14,ano)));k--) {
      unsigned x=ordem[k];ordem[k]=ordem[k-1];ordem[k-1]=x;
    }
  }
  chsc_reter(apf_prof_hist[grupo]+ano%3u,memoria,1+n*2);

  static int dito[2];
  if (pts[ordem[q-1]]*j[ordem[q]]==pts[ordem[q]]*j[ordem[q-1]] && dito[grupo]!=ano) {
    dito[grupo]=ano;
    logf("fl26swiss: APF %s %d -- empate exato de promedio no corte (%u e %u): sorteio, jogo extra nao modelado (G-43)",
         grupo?"Intermedia":"Primera",ano,ids[ordem[q-1]],ids[ordem[q]]);
  }
  for (unsigned i=0;i<q;i++) out[i]=ids[ordem[i]];
  return q;
}

static void apf_prof_tick(int ano,int hoje)
{
  if (ano<2026 || hoje<285 || !apf_honor_ativa()) return;
  uint32_t fecho[7];
  if (fl26_swiss_kept_table(APF_HI_RET,70,fecho,7)==7) return;
  co_row_t elite[2][12];uint32_t em[16];unsigned pontos[16];
  unsigned char* i=get_rec(342);ch_row inter[16];
  int sobe=0,cai=0,inter_quedas=0;
  if (apf_honor_tabelas(ano,elite)) {
    for (unsigned t=0;t<12;t++) {
      em[t]=elite[0][t].club>>14;pontos[t]=elite[0][t].points+elite[1][t].points;
    }
    cai=apf_prof_quedas(0,ano,em,pontos,12,fecho+2);
  }
  if (i && rec_count(i)==16) {
    for (unsigned k=0;k<16;k++) em[k]=rec_clubs(i)[k]>>14;
    if (ch_table(342,ano,em,16,inter,2)) {
      for (unsigned k=0;k<16;k++) {em[k]=inter[k].club;pontos[k]=inter[k].pts;}
      inter_quedas=apf_prof_quedas(1,ano,em,pontos,16,fecho+4);

      static int dito;
      if (pontos[1]==pontos[2] && dito!=ano) {
        dito=ano;
        logf("fl26swiss: APF Intermedia %d -- 2o e 3o iguais em pontos (%u e %u): ordem da tabela e sorteio, jogo extra "
             "nao modelado (G-43)",ano,em[1],em[2]);
      }
      sobe=2;fecho[0]=em[0];fecho[1]=em[1];
    }
  }
  if (sobe==2 && cai==2) chsc_reter(APF_HI_RET,fecho,inter_quedas==3?7:4);
}

__declspec(dllexport) int fl26_swiss_apf_prof_fechamento(int ano,uint32_t* out,int cap)
{
  int a=orc_cal_year();
  if (!out || cap<4 || !apf_honor_ativa() || (a!=ano && a!=ano+1)) return 0;
  return fl26_swiss_kept_table(APF_HI_RET,70,out,cap>=7?7:4);
}
