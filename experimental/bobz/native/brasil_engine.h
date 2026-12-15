typedef struct { uint32_t club; int pts, w, gd, gf, pos, played; } br_row_t;
static int br_better(const br_row_t* a, const br_row_t* b)
{
  if (a->pts != b->pts) return a->pts > b->pts;
  if (a->w != b->w) return a->w > b->w;
  if (a->gd != b->gd) return a->gd > b->gd;
  if (a->gf != b->gf) return a->gf > b->gf;
  return a->pos < b->pos;
}
static void br_sort(br_row_t* r, int n)
{
  for (int a = 1; a < n; a++)
    for (int b = a; b > 0 && br_better(&r[b], &r[b - 1]); b--) { br_row_t t = r[b]; r[b] = r[b - 1]; r[b - 1] = t; }
}
