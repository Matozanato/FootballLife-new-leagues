"""Admissões e retiradas administrativas da AUF, com vigência anual."""
from pathlib import Path
from urllib.parse import urlsplit

def aplicar_join(src):
    p=Path(src)/'fl26join.c'
    s=p.read_text('utf8')
    a='static int cal_exchanged(uint16_t id)'
    if s.count(a)!=1 or 'fl26_swiss_auf_d_acesso' not in s:raise ValueError('Monte a promoção D/C primeiro')
    s=s.replace(a,'''typedef struct { uint16_t year; uint32_t entrant, withdrawal; } auf_permit_t;
static auf_permit_t auf_permits[16];
static unsigned auf_permit_count;
__declspec(dllexport) int fl26_join_auf_licencas(const uint32_t* v,int n)
{
  if(!v || n!=3 || v[0]<2027 || v[0]>2999 || !(v[1] || v[2]) || v[1]==v[2] ||
     v[1]>=0x3ffff || v[2]>=0x3ffff)return 0;
  unsigned i=0;
  while(i<auf_permit_count && auf_permits[i].year!=v[0])i++;
  if(i==auf_permit_count){if(i==16)return 0;auf_permit_count++;}
  auf_permits[i]=(auf_permit_t){(uint16_t)v[0],v[1],v[2]};
  return 1;
}
static auf_permit_t auf_permit(int year)
{
  for(unsigned i=0;i<auf_permit_count;i++)if(auf_permits[i].year==year)return auf_permits[i];
  return (auf_permit_t){0};
}
'''+a)
    a='    if(nc>=28 && nc<32 && nd>8 && nd<=12 && nc+nd==40 && promotion &&'
    b='''    int edition=calendar_closing_year(game_date());
    auf_permit_t permit=auf_permit(edition);
    int next_c=nc+1-(permit.withdrawal!=0),next_d=nd-1+(permit.entrant!=0);
    if(nc>=28 && nc<=32 && nd>=8 && nd<=12 && next_c<=32 && next_d>=8 && promotion &&'''
    if s.count(a)!=1:raise ValueError('Contrato da D/C incompatível')
    s=s.replace(a,b)
    a='        field_c[nc++]=promoted;'
    b='''        int vacancy=-1;
        uint32_t entrant=0;
        if(permit.withdrawal){
          vacancy=club_find(field_c,nc,permit.withdrawal<<14);
          if(vacancy<0)goto auf_finish;
        }
        if(permit.entrant){
          uint32_t other[CAL_MAXCLUBS],h=permit.entrant<<14;
          int na=cal_list(227,other);
          if(na<=0 || club_find(other,na,h)>=0)goto auf_finish;
          na=cal_list(345,other);
          if(na<=0 || club_find(other,na,h)>=0 || club_find(field_c,nc,h)>=0 || club_find(field_d,nd,h)>=0)goto auf_finish;
          entrant=club_handle(h,1);
          if(!entrant || entrant>>14!=permit.entrant)goto auf_finish;
        }
        unsigned char* member=club(blk,promoted);
        unsigned char* incoming=entrant?club(blk,entrant):NULL;
        unsigned char* outgoing=vacancy>=0?club(blk,field_c[vacancy]):NULL;
        if(!member || (entrant && !incoming) || (vacancy>=0 && !outgoing))goto auf_finish;
        unsigned slot=fl26_club_slot(member,mask);
        if(incoming)fl26_assign_slot(incoming,mask,slot);
        if(outgoing && fl26_club_slot(outgoing,mask)==slot)fl26_assign_slot(outgoing,mask,0x7b);
        if(vacancy>=0)field_c[vacancy]=promoted;
        else field_c[nc++]=promoted;'''
    if s.count(a)!=1:raise ValueError('Lista da C incompatível')
    s=s.replace(a,b)
    a='        vec32_t vc={field_c,field_c+nc,field_c+CAL_MAXCLUBS}'
    if s.count(a)!=1:raise ValueError('Lista da D incompatível')
    s=s.replace(a,'        if(entrant)field_d[nd++]=entrant;\n'+a)
    a='  regional_exchange(closed, nclosed, blk, mask, 0, 0);'
    if s.count(a)!=1:raise ValueError('Saída do movimento incompatível')
    s=s.replace(a,'auf_finish:\n'+a)
    p.write_text(s,'utf8')

def loader(raw):
    s=raw.decode('utf8')
    if 'fl26_join_auf_licencas = true' in s:return raw
    a='local join_exports = {'
    key='            if symbol == "fl26_swiss_brregional" then key ='
    nl='\r\n' if b'\r\n' in raw else '\n'
    if s.count(a)!=1 or s.count(key)!=1:raise ValueError('Leitor do join incompatível')
    return s.replace(a,a+nl+'    fl26_join_auf_licencas = true,').replace(key,
        '            if symbol == "fl26_join_auf_licencas" then key = symbol .. ":" .. data[1] end'+nl+key).encode('utf8')

def receita(raw,ano,fonte,admitido_d=0,retirada_c=0):
    host=urlsplit(fonte)
    if host.scheme!='https' or host.hostname not in ('www.auf.org.uy','auf.org.uy') or not host.path.strip('/'):
        raise ValueError('Informe o ato da AUF que ampara a recomposição')
    if (type(ano)!=int or not 2027<=ano<=2999 or admitido_d==retirada_c or
            any(type(t)!=int or not 0<=t<0x3ffff for t in (admitido_d,retirada_c))):
        raise ValueError('Ano ou clubes incompatíveis')
    linhas=raw.decode('utf8').splitlines()
    pref=f'jline fl26_join_auf_licencas {ano} '
    entry=pref+f'{admitido_d} {retirada_c}'
    ref=f'# AUF admisiones {ano} '
    linhas=[l for l in linhas if not l.startswith((pref,ref))]
    linhas.extend((ref+fonte,entry))
    nl='\r\n' if b'\r\n' in raw else '\n'
    return (nl.join(linhas)+nl).encode('utf8')
