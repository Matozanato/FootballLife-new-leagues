#include <assert.h>
#include <stdio.h>
#include "fl26swiss.c"

int main(int argc, char** argv)
{
  assert(argc==2);
  HANDLE arq=CreateFileA(argv[1],GENERIC_READ,FILE_SHARE_READ,NULL,OPEN_EXISTING,0,NULL);
  assert(arq!=INVALID_HANDLE_VALUE);
  HANDLE imagem=CreateFileMappingA(arq,NULL,PAGE_READONLY|SEC_IMAGE,0,0,NULL);
  assert(imagem);
  unsigned char* pe=MapViewOfFile(imagem,FILE_MAP_READ,0,0,0);
  assert(pe);
  uint64_t base=(uint64_t)(uintptr_t)pe;
  assert(pe_lamb_assinaturas(base));
  assert(!pe_lamb_motor_ativo);
  pe_lamb_instalar(base);
  assert(!pe_lamb_motor_ativo && pe_lamb_assinaturas(base));
  brreg_count=1;
  brreg[0].league=PE_LAMB_LIGA;brreg[0].cup=PE_LAMB_CHAVE;brreg[0].year=2026;
  unsigned char* primeiro=pe+pe_lamb_ganchos[0].chamada;
  DWORD antigo;
  assert(VirtualProtect(primeiro,9,PAGE_EXECUTE_READWRITE,&antigo));
  primeiro[8]^=1;
  pe_lamb_instalar(base);
  assert(!pe_lamb_motor_ativo);
  assert(!memcmp(pe+pe_lamb_ganchos[1].chamada,pe_lamb_ganchos[1].contexto,9));
  primeiro[8]^=1;
  assert(VirtualProtect(primeiro,9,antigo,&antigo));
  pe_lamb_instalar(base);
  assert(pe_lamb_motor_ativo);
  for (unsigned i=0;i<sizeof pe_lamb_ganchos/sizeof *pe_lamb_ganchos;i++) {
    const unsigned char* chamada=pe+pe_lamb_ganchos[i].chamada;
    int32_t rel;
    memcpy(&rel,chamada+1,4);
    const unsigned char* stub=chamada+5+rel;
    uint64_t destino;
    memcpy(&destino,stub+2,8);
    assert(chamada[0]==0xe8 && !memcmp(chamada+5,pe_lamb_ganchos[i].contexto+5,4));
    assert(stub[0]==0x48 && stub[1]==0xb8 && stub[10]==0xff && stub[11]==0xe0);
    assert(destino==(uint64_t)(uintptr_t)pe_lamb_ganchos[i].funcao);
  }
  puts("Lambayeque: sete ganchos reais instalados em imagem mapeada offline, com desvio testado e veto sem escrita sob assinatura divergente.");
  UnmapViewOfFile(pe);CloseHandle(imagem);CloseHandle(arq);
  return 0;
}

