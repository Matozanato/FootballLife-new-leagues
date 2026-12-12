#ifndef FL27_ACLE_DRAW_H
#define FL27_ACLE_DRAW_H

static const unsigned ACLE_GROUP_DAY[] = {256,284,298,305,326,340,38,45};
static const unsigned ACLE_CUP_DAY[] = {62,66,70,74,78,82,86,90};
static const unsigned ACLE_KO_DAY[] = {59,73,112,116,120};
static const unsigned ACLE_CUP_KO[] = {95,102,109,114,119};
static const uint8_t ACLE_KIND[] = {0x31,0x33,0x34,0x35};

static uint32_t acle_random(uint32_t* seed)
{
  *seed = *seed * 1664525u + 1013904223u;
  return *seed >> 8;
}

static void acle_draw(uint32_t* field, uint32_t seed)
{
  for (int region = 0; region < 2; region++) {
    uint32_t* zone = field + 16 * region;
    unsigned other = acle_random(&seed) % 3;
    if (other) {
      int start = other == 1 ? 8 : 13;
      for (int i = 0; i < 3; i++) {
        uint32_t tmp = zone[5+i];
        zone[5+i] = zone[start+i];
        zone[start+i] = tmp;
      }
    }
    for (int half = 0; half < 16; half += 8) {
      for (int i = 7; i > 0; i--) {
        int j = acle_random(&seed) % (i+1);
        uint32_t tmp = zone[half+i];
        zone[half+i] = zone[half+j];
        zone[half+j] = tmp;
      }
    }
  }
}

static void acle_date(int cup, int ko, unsigned i, uint32_t* record)
{
  const unsigned* days = ko ? (cup ? ACLE_CUP_KO : ACLE_KO_DAY) : (cup ? ACLE_CUP_DAY : ACLE_GROUP_DAY);
  record[0] = days[i];
  record[1] = ko ? ACLE_KIND[i ? i-1 : 0] : i;
  record[2] = ko && i < 2 ? i : 2;
}

#endif