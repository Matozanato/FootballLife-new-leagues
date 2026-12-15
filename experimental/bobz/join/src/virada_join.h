#include "virada_campos.h"

static uint32_t ar_manifesto[AR_VETOR];
static int ar_tamanho;

__declspec(dllexport) int fl26_join_argentina_inscricoes(const uint32_t* v,int n)
{
  ar_corte a[AR_RIDS];
  if(!ar_ato(v,n,a)) return 0;
  memcpy(ar_manifesto,v,(size_t)n*sizeof *v);ar_tamanho=n;
  return n;
}

static int ar_direitos_atual(const ar_fecho* f,ar_direitos* d)
{
  const uint32_t* v=ar_manifesto;
  for(unsigned i=0;i<4;i++) {
    unsigned j=2;
    while(j<6 && f->na[j]!=v[2+i]) j++;
    if(j==6 || !v[2+i]) return 0;
    d->nacional_caem[i]=v[2+i];
  }
  memcpy(d->lpf,f->lpf,sizeof d->lpf);memcpy(d->nacional_up,f->na,sizeof d->nacional_up);
  memcpy(d->metro_up,f->pb,sizeof d->metro_up);memcpy(d->metro_down,f->pb+2,sizeof d->metro_down);
  memcpy(d->c_up,f->pc,sizeof d->c_up);memcpy(d->federal_up,f->fd,sizeof d->federal_up);
  memcpy(d->federal_down,f->fd+2,sizeof d->federal_down);
  memcpy(d->regional_federal,f->rg,sizeof d->regional_federal);
  memcpy(d->regional_interior,f->rg+4,sizeof d->regional_interior);
  memcpy(d->licencas,v+6,sizeof d->licencas);
  d->c_suspenso=f->pa[1];d->promocional_up=f->pa[0];
  return 1;
}

static void ar_exchange(void)
{
  if(ar_moved || !ar_tamanho || calendar_closing_year(game_date())!=(int)ar_manifesto[0]) return;
  HMODULE inner=GetModuleHandleA("fl26brasil.dll");
  typedef int (*leitor)(int,ar_fecho*,int);
  typedef int (*inscrever)(const uint32_t*,int);
  leitor ler=inner?(leitor)(void*)GetProcAddress(inner,"fl26_swiss_argentina_fechamento"):NULL;
  inscrever interior=inner?(inscrever)(void*)GetProcAddress(inner,"fl26_swiss_interior_inscritos"):NULL;
  ar_fecho f;ar_direitos d;
  if(!ler || !interior || ler((int)ar_manifesto[0]-1,&f,AR_FECHO)!=AR_FECHO || !ar_direitos_atual(&f,&d)) return;
  ar_corte plano[AR_RIDS],velhos[AR_RIDS],atuais[AR_RIDS];
  if(!ar_ato(ar_manifesto,ar_tamanho,plano)) return;
  unsigned iguais=0;
  for(unsigned i=0;i<AR_RIDS;i++) {
    int n=cal_list(ar_rids[i].rid,velhos[i].lista);
    if(n<0 || n>CAL_MAXCLUBS) return;
    atuais[i].n=velhos[i].n=(unsigned)n;
    for(int j=0;j<n;j++) atuais[i].lista[j]=velhos[i].lista[j]>>14;
    if(n!=(int)plano[i].n) continue;
    unsigned j=0;
    for(;j<plano[i].n;j++) if(club_find(velhos[i].lista,n,plano[i].lista[j]<<14)<0) break;
    iguais+=j==plano[i].n;
  }
  if(iguais!=AR_RIDS && !ar_confere(atuais,plano,&d,ar_manifesto[1],f.pa+2)) return;
  uint32_t interior_ids[65]={ar_manifesto[0]};unsigned p=1;
  for(unsigned i=0;i<AR_RIDS;i++) if(ar_rids[i].divisao==AR_INTERIOR) {
    memcpy(interior_ids+p,plano[i].lista,16*sizeof *interior_ids);p+=16;
  }
  if(p!=65) return;
  if(iguais==AR_RIDS) {
    ar_moved=interior(interior_ids,65)==64;
    return;
  }
  void** owner=*(void***)(uintptr_t)(g_base+OWNER_RVA);
  unsigned char* blk=owner?(unsigned char*)owner[0x48/8]:NULL;
  uint32_t mask=fl26_slot_mask((const unsigned char*)(uintptr_t)(g_base+CLUB_SLOT_READER_RVA));
  if(!blk || !mask) return;
  clubrec_fn club=(clubrec_fn)(uintptr_t)(g_base+CLUBREC_RVA);
  unsigned char* reg[AR_RIDS][CAL_MAXCLUBS];
  uint32_t h=club_handle(d.c_suspenso<<14,1);
  if(usuario_e(h)) {
    static int dito;
    if(dito!=(int)ar_manifesto[0]) {dito=(int)ar_manifesto[0];logf("USUARIO-SEM-LIGA: %u -- registros publicados de %d nao aplicados (desfiliavam o clube do jogador): a virada segue pelo pa_exchange",d.c_suspenso,dito);}
    return;
  }
  unsigned char* susp=h>>14==d.c_suspenso?club(blk,h):NULL;
  unsigned char* elite=club(blk,velhos[0].lista[0]);
  if(!susp || *(const uint32_t*)susp!=h || !elite || *(const uint32_t*)elite!=velhos[0].lista[0]) return;
  unsigned superior=fl26_club_slot(elite,mask);
  for(unsigned i=0;i<AR_RIDS;i++) for(unsigned j=0;j<plano[i].n;j++) {
    uint32_t id=plano[i].lista[j],t=club_handle(id<<14,1);
    if(t>>14!=id || !(reg[i][j]=club(blk,t)) || *(const uint32_t*)reg[i][j]!=t) return;
    plano[i].lista[j]=t;
  }
  if(!ar_gravar(plano,velhos)) return;
  for(unsigned i=0;i<AR_RIDS;i++) for(unsigned j=0;j<plano[i].n;j++)
    fl26_assign_slot(reg[i][j],mask,i==0?superior:i==1?195:i==2?196:197);
  fl26_assign_slot(susp,mask,0x7b);
  interior(interior_ids,65);
  ar_moved=1;
  logf("new year: Argentina -- %u registers published with named relegation routes",AR_RIDS);
}
