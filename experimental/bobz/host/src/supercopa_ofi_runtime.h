#define OFI_SUPER 64127u
#define OFI_SUPER_ORIGEM 65517u

static int ofi_super_ativa(void)
{
  const unsigned char* r=get_rec(OFI_SUPER);
  return r && *(const uint32_t*)(r+0x80)==843;
}

static void ofi_super_guardar(int ano)
{
  uint32_t v[3];
  if (fl26_swiss_kept_table(OFI_SUPER_ORIGEM,365,v,3)==3 && v[0]==(uint32_t)ano) return;
  uint32_t a=0,b=0;
  for (int i=0;i<brreg_count;i++) {
    brreg_t* c=brreg+i;
    if(c->league==OFI_A && c->cup==OFI_A_CUP && brreg_in_year(c,ano) && c->nphases==4) {
      brreg_t ed=*c;ed.year=ano;
      if (!brreg_results(&ed,3,&a,NULL)) return;
      break;
    }
  }
  if (!a || !ofib_resultado(ano,54,1,1,&b,NULL) || !b || same_club(a,b)) return;
  const uint32_t campeoes[]={(uint32_t)ano,a>>14,b>>14};
  chsc_reter(OFI_SUPER_ORIGEM,campeoes,3);
}

static int ofi_super_campo(int ano,uint32_t* t)
{
  uint32_t v[3];
  if (ano==2026) {v[1]=150029;v[2]=150021;}
  else if (fl26_swiss_kept_table(OFI_SUPER_ORIGEM,365,v,3)!=3 || v[0]!=(uint32_t)(ano-1)) {
    if (ano!=2027) return 0;
    v[1]=150017;v[2]=150050;
  }
  if (!v[1] || !v[2] || v[1]==v[2]) return 0;
  t[0]=canon_club(v[1]<<14);t[1]=canon_club(v[2]<<14);return 1;
}

static void ofi_super_tick(int ano,int dia)
{
  if (ano<2026 || !ofi_super_ativa()) return;
  if (dia>=200) {ofi_super_guardar(ano);return;}
  int final=ano==2026?121:113,limite=ano==2026?121:114;
  if (dia<final || dia>limite) return;
  uint32_t t[2];const uint16_t d[][2]={{final,0}};
  if (ofi_super_campo(ano,t)) chcup_agendar(OFI_SUPER,54,ano,dia,t,1,d,final,limite);
}

static uint32_t ofi_super_campeao(int ano)
{
  uint32_t id;
  return chcup_edicao(OFI_SUPER,54,ano,1,0,&id,NULL)?id:0;
}
