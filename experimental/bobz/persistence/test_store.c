/* Disposable Windows test host. Run from a writable scratch directory. */
#include <windows.h>
#include <stdio.h>
#include <stdint.h>
#include <assert.h>
#include <wchar.h>
#include <string.h>
#ifdef NDEBUG
#error Keep assertions enabled
#endif
#define CUP_UPPER_RID 801
#define CUP_LOWER_RID 802
#define BR_ROUNDS 7
#define logf(...) ((void)0)
static int g_timeline=1, played;
static struct {int on,ng; uint16_t g[16]; int made[BR_ROUNDS], champ_year;} g_sd;
static struct {int made,fmade;} g_cq;
static int abs_day(void){ return 100; }
typedef struct {unsigned count; uint32_t club[20];} record;
static record records[18];
static unsigned char *get_rec(unsigned r){
    return r>=801 && r<=818 ? (unsigned char*)&records[r-801] : NULL;
}
#define rec_count(r) (((record*)(r))->count)
#define rec_clubs(r) (((record*)(r))->club)
static char folder_name[64];
static int fl26_save_dir(char *s,size_t n){return strcpy_s(s,n,folder_name)==0;}
static int fl26_u2w(const char *s,wchar_t *out,int n){
    return MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,s,-1,out,n)>0;
}
static int brcup_saved_opening(uint32_t *ids){
    for(unsigned i=0;i<36;i++)ids[i]=1001+i;
    return played;
}
#include "cup_store.h"
static void path_for(wchar_t *s,const brcup_edition_t *e){
    assert(swprintf(s,256,L"%hs\\fl27-copa-%u-%016llx-%016llx.bin", folder_name,
                    e->year,e->pyramid,brcup_digest(e))>0);
}
static void backdate(const wchar_t *s){
    HANDLE h=CreateFileW(s,FILE_WRITE_ATTRIBUTES,0,NULL,OPEN_EXISTING,0,NULL);
    FILETIME ft={1,20000000};
    assert(h!=INVALID_HANDLE_VALUE && SetFileTime(h,NULL,NULL,&ft));
    CloseHandle(h);
}
int main(void){
    snprintf(folder_name,sizeof folder_name,"cup-test-%lu-%llu",GetCurrentProcessId(),GetTickCount64());
    assert(CreateDirectoryA(folder_name,NULL));
    brcup_begin_season(2042,100);
    assert(brcup_restore_edition(2042)==-1);
    g_sd.on=1; g_sd.ng=16;
    for(unsigned r=0;r<18;r++){
        if(r>=2)g_sd.g[r-2]=(uint16_t)(801+r);
        records[r].count=r<2?20:6;
        for(unsigned j=0;j<records[r].count;j++)
            records[r].club[j]=(1000+r*20+j)<<14;
    }
    assert(!brcup_restore_edition(2042));
    brcup_edition_t a={1,2042}, b, disk;
    a.pyramid=brcup_pyramid();
    for(unsigned i=0;i<128;i++){a.ids[i]=1001+i;a.ranks[i]=i+1;}
    wchar_t pa[256],pb[256];
    path_for(pa,&a);
    assert(brcup_save_edition(&a) && brcup_read_file(pa,&disk));
    assert(!memcmp(&disk,&a,sizeof a) && brcup_restore_edition(2042)==1);
    sd_check_timeline();cq_check_timeline();
    g_sd.made[0]=g_cq.made=g_cq.fmade=2042;
    brcup.opened=1;
    brcup_begin_season(2042,101);
    assert(brcup.opened && brcup_earned.year==2042);
    ++g_timeline;
    brcup_begin_season(2042,101); sd_check_timeline();cq_check_timeline();
    assert(!brcup.opened && !brcup_earned.year);
    assert(g_sd.made[0]==-1000 && g_cq.made==-1000 && g_cq.fmade==-1000);
    assert(brcup_restore_edition(2042)==1);
    b=a; b.ids[0]=2001;
    path_for(pb,&b);
    backdate(pa);
    assert(brcup_save_edition(&b));
    assert(brcup_restore_edition(2042)==1 && brcup_earned.ids[0]==2001);
    played=1;
    assert(brcup_restore_edition(2042)==1 && brcup_earned.ids[0]==1001);
    played=0;
    backdate(pb); assert(brcup_save_edition(&a));
    assert(brcup_restore_edition(2042)==1 && brcup_earned.ids[0]==1001);
    assert(DeleteFileW(pb));
    FILE *f=NULL;
    assert(!_wfopen_s(&f,pa,L"r+b"));
    assert(!fseek(f,-1,SEEK_END));
    int c=fgetc(f);
    assert(c!=EOF && !fseek(f,-1,SEEK_END));
    assert(fputc(c^1,f)!=EOF && !fclose(f));
    assert(!brcup_read_file(pa,&disk) && !brcup_restore_edition(2042));
    assert(DeleteFileW(pa));
    brcup_handoff=a; brcup_handoff_timeline=g_timeline;
    assert(brcup_restore_edition(2042)==1 && brcup_handoff_timeline==-1);
    assert(!brcup_restore_edition(2042));
    assert(RemoveDirectoryA(folder_name));
    puts("PASS: round trip, timeline, duplicate editions, opening, corruption, handoff");
}
