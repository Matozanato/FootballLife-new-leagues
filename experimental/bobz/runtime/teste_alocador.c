/* HOM-01-27: o m_alloc do fl26match.dll (rva 0x2370) num bloco falso de 131.000 linhas.
 * uso: teste_alocador.exe <fl26match.dll> [original]  -- "original" espera o comportamento antigo
 * zig cc -target x86_64-windows-gnu -O1 -o teste_alocador.exe teste_alocador.c */
#include <windows.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <stdlib.h>

#define REC 0x254u
#define CAP 131000u
#define OFF 0x100u
typedef uint8_t* (*alloc_fn)(uint8_t*);
static uint8_t* g_base_dll;
static uint8_t* blk;
#define G(rva) (*(volatile uint32_t*)(g_base_dll + (rva)))
static uint8_t* row(uint32_t i) { return blk + OFF + (size_t)i * REC; }
static void livre(uint32_t i) { *(uint16_t*)row(i) = 0xffff; }
static void viva(uint32_t i) { *(uint32_t*)row(i) = i; }
static void tudo(int vivo) { for (uint32_t i = 0; i < CAP; i++) if (vivo && (i & 0xffff) != 0xffff) viva(i); else livre(i); }
static int falhas;
static void caso(alloc_fn f, const char* nome, int64_t esperado)
{
  uint32_t a0 = G(0x1190fc), w0 = G(0x11d34c), f0 = G(0x119100);
  uint8_t* r = f(blk);
  int64_t got = r ? (int64_t)((r - blk - OFF) / REC) : -1;
  int ok = got == esperado && (!r || *(uint32_t*)r == (uint32_t)got);
  printf("%-4s %-58s -> %7lld (esperado %7lld)  alloc+%u wrap+%u full+%u\n", ok ? "OK" : "FALHA", nome, (long long)got,
         (long long)esperado, G(0x1190fc) - a0, G(0x11d34c) - w0, G(0x119100) - f0);
  falhas += !ok;
}
int main(int argc, char** argv)
{
  int orig = argc > 2 && !strcmp(argv[2], "original");
  HMODULE h = LoadLibraryA(argv[1]);
  if (!h) { printf("LoadLibrary falhou %lu\n", GetLastError()); return 2; }
  g_base_dll = (uint8_t*)h;
  alloc_fn f = (alloc_fn)(g_base_dll + 0x2370);
  blk = VirtualAlloc(0, OFF + (size_t)CAP * REC + 0x1000, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
  DWORD old;
  VirtualProtect(g_base_dll + 0x1190c0, 0x100, PAGE_READWRITE, &old);
  G(0x1190c4) = OFF; G(0x1190c8) = CAP; G(0x1190e8) = 0x10000; G(0x1190f8) = 0;

  tudo(0);
  caso(f, "S1 tabela vazia: primeira alta", 0x10000);

  tudo(1); livre(0x10000 + 100); livre(0x10000 + 200); livre(200);
  caso(f, "S2 alta 65636 (baixa 100 viva) e 65736 (baixa 200 livre)", orig ? 0x10000 + 100 : 0x10000 + 200);

  tudo(1); livre(0x10000 + 100); livre(7); livre(300);
  caso(f, "S3 alta so 65636 (gemea viva); baixas 7 e 300 com gemea viva", orig ? 0x10000 + 100 : 7);

  tudo(1); livre(0x10000 + 100); livre(7); livre(65500);
  caso(f, "S4 baixas 7 e 65500 livres: a primeira baixa (wrap de antes)", orig ? 0x10000 + 100 : 7);

  tudo(1); livre(0x10000 + 100); livre(0x10000 + 5); livre(5); livre(9);
  caso(f, "S5 alta 65541 com baixa 5 livre: passo 1 a toma", 0x10000 + 5);

  tudo(1); livre(0x10000 + 9); livre(9); livre(3); viva(0x10000 + 9); livre(0x10000 + 3);
  caso(f, "S6 so altas sombreadas? alta 65539 e baixa 3 livres: alta", 0x10000 + 3);

  tudo(1); livre(0x10000 + 100);
  caso(f, "S7 baixa cheia, so alta 65636 com gemea viva: ultimo recurso", 0x10000 + 100);

  tudo(1);
  caso(f, "S8 tabela cheia", -1);

  tudo(1); livre(0x10000 + 50); livre(50); viva(50); livre(60); livre(0x10000 + 60);
  caso(f, "S9 baixa 60 com alta 65596 livre: passo 1 pula 65586 (baixa 50 viva)", orig ? 0x10000 + 50 : 0x10000 + 60);

  tudo(1); livre(40); livre(0x10000 + 41); viva(0x10000 + 41); livre(41); livre(0x10000 + 41);
  caso(f, "S10 baixa 40 (alta viva) e baixa 41 (alta livre) e alta 65577 (baixa livre)", 0x10000 + 41);

  tudo(1); livre(40); livre(41); livre(0x10000 + 41); viva(41);
  caso(f, "S11 baixa 40 (alta viva); alta 65577 com baixa 41 viva", orig ? 0x10000 + 41 : 40);

  printf(falhas ? "FALHOU %d\n" : "TODOS OK\n", falhas);
  return falhas != 0;
}
