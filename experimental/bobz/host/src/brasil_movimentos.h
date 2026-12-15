#ifndef BRASIL_MOVIMENTOS_H
#define BRASIL_MOVIMENTOS_H

#include <stdint.h>

typedef struct {
  uint32_t season;
  uint32_t count[3][2];
  uint32_t clubs[3][2][6];
} br_movements;

#endif
