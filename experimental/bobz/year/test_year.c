#include <assert.h>
#include "fl27anotela.c"

int main(void) {
    int enabled;
    assert(fl27_anotela_ano(2026) == 2026);
    FILE *f = fopen("synthetic.txt", "wb");
    assert(f);
    fputs("ativo=1\ndeslocamento=1\nfaixa=2020-2100\n", f);
    fclose(f);
    g_tab = load_table("synthetic.txt", &enabled);
    assert(g_tab && enabled && !g_tab->n);
    assert(fl27_anotela_ano(2019) == 2019);
    assert(fl27_anotela_ano(2020) == 2021);
    assert(fl27_anotela_ano(2026) == 2027);
    assert(fl27_anotela_ano(2100) == 2101);
    assert(fl27_anotela_ano(2101) == 2101);
    free(g_tab);
    g_tab = NULL;
    f = fopen("synthetic.txt", "wb");
    assert(f);
    fputs("ativo=0\ndeslocamento=1\n", f);
    fclose(f);
    g_tab = load_table("synthetic.txt", &enabled);
    assert(g_tab && !enabled && !fl27_anotela_deslocamento());
    assert(fl27_anotela_ano(2026) == 2026);
    free(g_tab);
    puts("Year presentation checks passed");
    return 0;
}
