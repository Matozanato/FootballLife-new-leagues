#include <assert.h>
#include <stdio.h>
#include "regulamentos.h"

int main(void) {
    unsigned seen[FL27_REG_SLOTS] = {0}, leagues = 0, cups = 0;
    for (unsigned r = 0; r < 65536; ++r) {
        unsigned slot = fl27_reg_slot(r);
        if (r < 1024) assert(slot == r);
        else if (r % 1024 || r >= 63 * 1024) assert(slot == FL27_REG_SLOTS);
        else assert(slot < FL27_REG_SLOTS && slot >= 1024);
        if (slot < FL27_REG_SLOTS) assert(!seen[slot]++);
        leagues += fl27_new_league(r);
        cups += fl27_new_cup(r);
        assert(!(fl27_new_league(r) && fl27_new_cup(r)));
    }
    assert(leagues == 31 && cups == 31);
    puts("65536 keys checked, 31 pairs");
}
