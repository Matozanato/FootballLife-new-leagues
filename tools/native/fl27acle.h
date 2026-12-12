static int g_acle;
static const uint16_t ACLE_SOURCE[32] = {
  162,162,162,162,162,178,178,178,190,190,190,100,100,74,74,109,
  52,52,52,52,52,173,173,173,146,146,146,120,120,11,139,113
};
static const uint32_t ACLE_OPEN[32] = {
  1349,1489,2577,9012,1350,66871,76950,71635,69709,67024,76846,67112,68138,76959,66895,71598,
  146,149,156,158,157,65815,71448,71627,67029,70937,76927,4094,295,76602,70484,76980
};
static const unsigned ACLE_GROUP_DAY[] = {256,284,298,305,326,340,38,45};
static const unsigned ACLE_CUP_DAY[] = {62,66,70,74,78,82,86,90};
static const unsigned ACLE_KO_DAY[] = {59,73,112,116,120};
static const unsigned ACLE_CUP_KO[] = {95,102,109,114,119};
static const uint8_t ACLE_KIND[] = {0x31,0x33,0x34,0x35};

static void acle_pair(unsigned day, unsigned i, unsigned* h, unsigned* a)
{
  unsigned j = 8 + ((i + day) & 7);
  *h = day & 1 ? j : i;
  *a = day & 1 ? i : j;
}

static int acle_bracket(const unsigned char* west, const unsigned char* east, uint32_t* out)
{
  static const uint8_t ranks[] = {7,0, 6,1, 5,2, 4,3, 6,1, 7,0, 4,3, 5,2};
  if (!west || !east) return 0;
  uint32_t all[32];
  for (int i = 0; i < 32; i++) {
    const unsigned char* t = i < 16 ? west : east;
    if (*(const uint32_t*)(t + 0x3c0) != 16 || t[20*(i%16) + 15] != 8) return 0;
    all[i] = *(const uint32_t*)(t + 20*(i%16));
    if (!(all[i] >> 14) || (all[i] >> 14) == 0x3ffff) return 0;
    for (int j = 0; j < i; j++) if ((all[i] >> 14) == (all[j] >> 14)) return 0;
  }
  for (int i = 0; i < 16; i++) out[i] = all[((i/2)&1)*16 + ranks[i]];
  return 1;
}