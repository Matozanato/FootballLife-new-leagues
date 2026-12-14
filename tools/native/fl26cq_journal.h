/* Champions Cup transaction records use the existing state_rec_t wire size.
 * The per-edition staging file contains the exact draw and qualification rows
 * and is retained for recovery. Only the matching pair in the main journal
 * commits an edition. */
#ifndef _WIN32
#include <errno.h>
#endif
#include <wchar.h>
enum { CQ_CREATION=28, CQ_EDITION, CQ_FAMILY, CQ_MODE, CQ_BINDING };
typedef struct { state_rec_t draw, qualification; } cq_draw_transaction;
static cq_draw_transaction g_cq_pending;
static wchar_t g_cq_pending_path[MAX_PATH*2];

static uint32_t cq_family(void) { return (uint32_t)g_cq.pre<<16 | g_cq.ko; }

static int cq_bound_row(const state_rec_t* row, uint16_t key, uint8_t kind,
                        uint32_t user, int creation, int edition, int gd)
{
  for (int i=CQ_BINDING+1;i<FINAL_MAX;i++) if (row->club[i]) return 0;
  return user && creation>=0 && creation<=edition && row->user==user &&
         row->kind==kind && row->reg==key && row->n==CQ_PLACES &&
         row->club[CQ_DRAW_TAG]==CQ_DRAW_SCHEMA && row->club[CQ_CREATION]==(uint32_t)creation &&
         row->club[CQ_EDITION]==(uint32_t)edition && row->club[CQ_FAMILY]==cq_family() &&
         row->club[CQ_MODE]<=1 && row->check==state_check(row) &&
         row->gdate>=creation && cq_qualification_open(row->gdate,edition,g_cq.days[0]) &&
         row->gdate<=gd && gd-row->gdate<=STATE_AGE;
}

static uint32_t cq_draw_binding(const state_rec_t* draw)
{
  state_rec_t copy=*draw;
  copy.club[CQ_BINDING]=0;
  return state_check(&copy);
}

static int cq_transaction_plan(const cq_draw_transaction* tx, uint32_t user, int creation,
                               int edition, int gd, cq_draw_plan* plan)
{
  const state_rec_t* q=&tx->qualification, *d=&tx->draw;
  if (!cq_bound_row(q,CQ_SNAPSHOT,0,user,creation,edition,gd) ||
      !cq_bound_row(d,CQ_DRAW_KEY,STATE_CQ_DRAW,user,creation,edition,gd) ||
      q->gdate!=d->gdate || q->club[CQ_MODE]!=d->club[CQ_MODE] ||
      q->club[CQ_BINDING]!=cq_draw_binding(d) || d->club[CQ_BINDING]!=q->check ||
      !cq_unique(q->club,CQ_PLACES) || !state_clubs_known(q)) return 0;
  for (int i=0;i<CQ_PLACES;i++) if (q->club[i]==UINT32_MAX) return 0;
  memcpy(plan->direct,d->club,sizeof plan->direct);
  memcpy(plan->round_one,d->club+5,sizeof plan->round_one);
  plan->seeded=(int)d->club[CQ_MODE];
  return cq_draw_matches_field(q->club,plan);
}

static void cq_encode_draw(cq_draw_transaction* tx, const uint32_t* field, const cq_draw_plan* plan,
                           uint32_t user, int creation, int edition, int gd)
{
  memset(tx,0,sizeof *tx);
  state_rec_t* q=&tx->qualification, *d=&tx->draw;
  q->user=user; q->gdate=gd; q->reg=CQ_SNAPSHOT; q->n=CQ_PLACES;
  q->club[CQ_DRAW_TAG]=CQ_DRAW_SCHEMA;
  q->club[CQ_CREATION]=(uint32_t)creation; q->club[CQ_EDITION]=(uint32_t)edition;
  q->club[CQ_FAMILY]=cq_family(); q->club[CQ_MODE]=(uint32_t)plan->seeded;
  *d=*q;
  d->kind=STATE_CQ_DRAW; d->reg=CQ_DRAW_KEY;
  memcpy(q->club,field,CQ_PLACES*sizeof *field);
  memcpy(d->club,plan->direct,sizeof plan->direct);
  memcpy(d->club+5,plan->round_one,sizeof plan->round_one);
  q->club[CQ_BINDING]=cq_draw_binding(d); q->check=state_check(q);
  d->club[CQ_BINDING]=q->check; d->check=state_check(d);
}

static int cq_stage_path(const char* path, uint32_t user, int creation, int edition, wchar_t* out)
{
  char staged[1200];
  int n=snprintf(staged,sizeof staged,"%s.cq-%08x-%d-%d-%08x.pending",
                 path,user,creation,edition,cq_family());
  return n>0 && n<(int)sizeof staged && fl26_u2w(staged,out,MAX_PATH*2);
}

static int cq_file_missing(void)
{
#ifdef _WIN32
  DWORD err=GetLastError();
  return err==ERROR_FILE_NOT_FOUND || err==ERROR_PATH_NOT_FOUND;
#else
  return errno==ENOENT;
#endif
}

/* Some tests interrupt individual writes or their flush before any native call. */
#ifdef FL26_CQ_JOURNAL_TEST
static int g_cq_test_stop, g_cq_test_partial, g_cq_test_flush_failure, g_cq_test_no_flush;
#endif
static int cq_flush(HANDLE h)
{
#ifdef FL26_CQ_JOURNAL_TEST
  if (g_cq_test_no_flush) return 0;
#endif
#ifdef _WIN32
  return FlushFileBuffers(h)!=0;
#else
  return fsync(FD_OF(h))==0;
#endif
}

static int cq_write_durable(HANDLE h, const void* bytes, DWORD size, int boundary)
{
  DWORD put=0;
#ifdef FL26_CQ_JOURNAL_TEST
  if (boundary==g_cq_test_stop) {
    if (g_cq_test_partial) WriteFile(h,bytes,size/2,&put,0);
    else if (g_cq_test_flush_failure) WriteFile(h,bytes,size,&put,0);
    return 0;
  }
#else
  (void)boundary;
#endif
  return WriteFile(h,bytes,size,&put,0) && put==size && cq_flush(h);
}

/* Only the same in-memory candidate can repair a partial staged write. A cold
 * process with an incomplete candidate leaves the edition blocked. */
static int cq_stage_draw(const wchar_t* path, cq_draw_transaction* tx, int write)
{
  HANDLE h=CreateFileW(path,write ? GENERIC_READ|GENERIC_WRITE : GENERIC_READ,
                       write ? 0 : FILE_SHARE_READ,0,write ? OPEN_ALWAYS : OPEN_EXISTING,
                       FILE_ATTRIBUTE_NORMAL,0);
  if (h==INVALID_HANDLE_VALUE) return !write && cq_file_missing() ? 0 : -1;
  cq_draw_transaction staged;
  DWORD got=0;
  LARGE_INTEGER size, zero={0};
  int ok=GetFileSizeEx(h,&size) && size.QuadPart<=(int64_t)sizeof staged &&
         ReadFile(h,&staged,sizeof staged,&got,0) && got==size.QuadPart;
  if (ok && write) {
    ok=!memcmp(&staged,tx,got) && (got==sizeof staged ? cq_flush(h) :
       SetFilePointerEx(h,zero,0,FILE_BEGIN) && cq_write_durable(h,tx,sizeof *tx,1));
  } else if (ok && got==sizeof staged) {
    *tx=staged;
  } else ok=0;
  CloseHandle(h);
  return ok ? 1 : -1;
}

typedef struct {
  cq_draw_transaction tx;
  LARGE_INTEGER end;
  unsigned char tail[sizeof(state_rec_t)];
  DWORD tail_size;
} cq_journal_rows;

/* The dedicated kind is outside state_sync's final-table cache and capacity.
 * Accept identical repeats only. A current untagged snapshot remains legacy. */
static int cq_scan_draw(HANDLE h, uint32_t user, int creation, int edition, int gd, cq_journal_rows* rows)
{
  memset(rows,0,sizeof *rows);
  rows->end.QuadPart=8;
  state_rec_t r;
  DWORD got;
  for (;;) {
    if (!ReadFile(h,&r,sizeof r,&got,0)) return 0;
    if (got!=sizeof r) break;
    rows->end.QuadPart+=sizeof r;
    if (r.user!=user || r.gdate<edition || r.gdate>=edition+365) continue;
    int draw=r.kind==STATE_CQ_DRAW && r.reg==CQ_DRAW_KEY;
    if (!draw && (r.kind || r.reg!=CQ_SNAPSHOT)) continue;
    if (r.check!=state_check(&r)) {
      if (draw || r.club[CQ_DRAW_TAG]) return 0;
      continue; /* Legacy state_sync also ignores damaged untagged records. */
    }
    if (r.club[CQ_DRAW_TAG]) {
      if (r.club[CQ_DRAW_TAG]!=CQ_DRAW_SCHEMA) return 0;
      if (r.club[CQ_CREATION]!=(uint32_t)creation || r.club[CQ_FAMILY]!=cq_family()) continue;
    }
    if (r.gdate>gd || r.gdate<creation || !cq_qualification_open(r.gdate,edition,g_cq.days[0])) return 0;
    if ((draw || r.club[CQ_DRAW_TAG]) &&
        !cq_bound_row(&r,draw ? CQ_DRAW_KEY : CQ_SNAPSHOT,draw ? STATE_CQ_DRAW : 0,
                       user,creation,edition,gd)) return 0;
    state_rec_t* row=draw ? &rows->tx.draw : &rows->tx.qualification;
    if (r.n!=CQ_PLACES) return 0;
    if (row->n && memcmp(row,&r,sizeof r)) {
      if (draw || r.club[CQ_DRAW_TAG] || row->club[CQ_DRAW_TAG]) return 0;
      if (r.gdate<row->gdate) continue; /* Legacy uses newest, then last on the same day. */
    }
    *row=r;
  }
  memcpy(rows->tail,&r,got); rows->tail_size=got;
  return 1;
}

static enum cq_draw_state cq_load_draw(const final_t* qualification, int edition, int durable,
                                       cq_draw_plan* plan)
{
  if (g_cq.fill!=CQ_JANUARY_FILL && !qualification->club[CQ_DRAW_TAG]) return CQ_DRAW_LEGACY;
  const char* path=state_path();
  uint32_t user=state_user();
  int gd=game_date(), creation=concacaf_career_start(gd);
  if (!path || !user || creation<0) return CQ_DRAW_UNAVAILABLE;
  HANDLE h=state_open(path,durable && qualification->club[CQ_DRAW_TAG]);
  if (!h) return CQ_DRAW_UNAVAILABLE;
  cq_journal_rows rows;
  int ok=cq_scan_draw(h,user,creation,edition,gd,&rows);
  const state_rec_t* q=&rows.tx.qualification;
  int date=gd-(abs_day()-qualification->day);
  enum cq_draw_state state=CQ_DRAW_UNAVAILABLE;
  if (ok && q->n==CQ_PLACES && q->gdate==date &&
      !memcmp(q->club,qualification->club,sizeof q->club)) {
    if (qualification->club[CQ_DRAW_TAG]) {
      if (cq_transaction_plan(&rows.tx,user,creation,edition,gd,plan) && (!durable || cq_flush(h)))
        state=CQ_DRAW_COMMITTED;
    } else if (!rows.tx.draw.n) {
      wchar_t staged[MAX_PATH*2];
      cq_draw_transaction unused;
      if (cq_stage_path(path,user,creation,edition,staged) && !cq_stage_draw(staged,&unused,0))
        state=CQ_DRAW_LEGACY;
    }
  }
  CloseHandle(h);
  return state;
}

static int cq_publish_draw(HANDLE h, const cq_draw_transaction* tx, cq_journal_rows* rows,
                           final_t** snapshot, int gd)
{
  if ((!*snapshot && g_nfinal>=FINAL_N) ||
      (rows->tx.draw.n && memcmp(&rows->tx.draw,&tx->draw,sizeof tx->draw)) ||
      (rows->tx.qualification.n && (!rows->tx.draw.n ||
        memcmp(&rows->tx.qualification,&tx->qualification,sizeof tx->qualification)))) return 0;
  if (rows->tail_size) {
    const state_rec_t* next=rows->tx.draw.n ? &tx->qualification : &tx->draw;
    if (rows->tx.qualification.n || memcmp(rows->tail,next,rows->tail_size) ||
        !SetFilePointerEx(h,rows->end,0,FILE_BEGIN) || !SetEndOfFile(h)) return 0;
  }
  if (!rows->tx.draw.n) {
    if (!cq_write_durable(h,&tx->draw,sizeof tx->draw,2)) return 0;
  } else if (!cq_flush(h)) return 0;
  if (!rows->tx.qualification.n && !cq_write_durable(h,&tx->qualification,sizeof tx->qualification,3)) return 0;
  if (!cq_flush(h)) return 0;
  if (!*snapshot) *snapshot=final_new(CQ_SNAPSHOT);
  const state_rec_t* q=&tx->qualification;
  (*snapshot)->reg=CQ_SNAPSHOT; (*snapshot)->n=q->n;
  (*snapshot)->day=abs_day()-(gd-q->gdate);
  memcpy((*snapshot)->club,q->club,sizeof q->club);
  return 1;
}

static int cq_process_draw(int edition, const uint32_t* field, final_t** snapshot)
{
  const char* path=state_path();
  uint32_t user=state_user();
  int gd=game_date(), creation=concacaf_career_start(gd);
  wchar_t staged[MAX_PATH*2];
  if (!path || !user || creation<0 || (!*snapshot && g_nfinal>=FINAL_N) ||
      !cq_stage_path(path,user,creation,edition,staged)) return -1;
  HANDLE h=state_open(path,1);
  if (!h) return -1;
  cq_journal_rows rows;
  cq_draw_transaction tx;
  cq_draw_plan plan;
  int result=-1;
  if (!cq_scan_draw(h,user,creation,edition,gd,&rows)) goto done;
  int stage=cq_stage_draw(staged,&tx,0);
  int cached=!wcscmp(staged,g_cq_pending_path) &&
             cq_transaction_plan(&g_cq_pending,user,creation,edition,gd,&plan);
  if (stage==1) {
    if (!cq_transaction_plan(&tx,user,creation,edition,gd,&plan) ||
        (cached && memcmp(&tx,&g_cq_pending,sizeof tx)) ||
        cq_stage_draw(staged,&tx,1)!=1) goto done;
  } else if (cached) {
    tx=g_cq_pending;
    if (cq_stage_draw(staged,&tx,1)!=1) goto done;
  } else {
    if (stage<0 || rows.tx.draw.n || rows.tx.qualification.n || rows.tail_size) goto done;
    if (!field) { result=0; goto done; }
    if (!cq_prepare_new_draw(field,edition,gd,0,0,&plan)) goto done;
    cq_encode_draw(&g_cq_pending,field,&plan,user,creation,edition,gd);
    wcscpy(g_cq_pending_path,staged);
    tx=g_cq_pending;
    if (cq_stage_draw(staged,&tx,1)!=1) goto done;
  }
  if (cq_publish_draw(h,&tx,&rows,snapshot,gd)) {
    memset(&g_cq_pending,0,sizeof g_cq_pending);
    g_cq_pending_path[0]=0;
    logf("fl26swiss: CONCACAF edition %d draw committed (%s)",edition/365,
         tx.draw.club[CQ_MODE] ? "squad strength" : "qualification-order fallback");
    static const int bye_slots[]={1,2,4,5,8};
    for (int j=0;j<5;j++)
      logf("fl26swiss: CONCACAF draw %d direct %s %d TeamID %u",edition/365,
           tx.draw.club[CQ_MODE] ? "R16 tie" : "qualification index",
           tx.draw.club[CQ_MODE] ? bye_slots[j] : j+1,tx.draw.club[j]>>14);
    result=1;
  }
done:
  CloseHandle(h);
  return result;
}

static int cq_recover_draw(int edition, final_t** snapshot)
{
  return cq_process_draw(edition,0,snapshot);
}

static int cq_commit_new_draw(const uint32_t* field, int edition, final_t** snapshot)
{
  return cq_process_draw(edition,field,snapshot)==1;
}
