#define COBJMACROS
#include <windows.h>
#include <wchar.h>
#include <stdint.h>
#include <stdio.h>

static SRWLOCK lock = SRWLOCK_INIT;
static WCHAR names[32][80];
static int selected;
static LONG revision, rendered;
static ULONGLONG expires;

__declspec(dllexport) void acle_show(const uint32_t* teams, uint32_t user, const char* dir)
{
  WCHAR next[32][80];
  int chosen = -1;
  if (teams) {
    char path[MAX_PATH+32], line[384];
    snprintf(path, sizeof path, "%sfl27acleteams.txt", dir);
    for (int i=0; i<32; i++) {
      swprintf(next[i], 80, L"Club %u", teams[i] >> 14);
      if ((teams[i] >> 14) == (user >> 14)) chosen = i;
    }
    FILE* f = fopen(path, "rb");
    if (f) {
      while (fgets(line, sizeof line, f)) {
        char* end;
        unsigned id = strtoul(line, &end, 10);
        if (*end != '\t') continue;
        end++;
        end[strcspn(end, "\r\n")] = 0;
        for (int i=0; i<32; i++)
          if ((teams[i] >> 14) == id) MultiByteToWideChar(CP_UTF8, 0, end, -1, next[i], 80);
      }
      fclose(f);
    }
  }
  AcquireSRWLockExclusive(&lock);
  if (teams) {
    memcpy(names, next, sizeof names);
    selected = chosen;
    revision++;
  }
  expires = teams ? GetTickCount64()+18000 : 0;
  ReleaseSRWLockExclusive(&lock);
}

static int board_visible(void)
{
  AcquireSRWLockShared(&lock);
  int show = GetTickCount64() < expires;
  ReleaseSRWLockShared(&lock);
  if (show && ((GetAsyncKeyState(VK_F8) | GetAsyncKeyState(VK_ESCAPE)) & 0x8000)) {
    acle_show(NULL, 0, NULL);
    return 0;
  }
  return show;
}

static void block(HDC dc, int x, int y, int w, int h, COLORREF color)
{
  RECT r = {x,y,x+w,y+h};
  SetDCBrushColor(dc, color);
  FillRect(dc, &r, GetStockObject(DC_BRUSH));
}

static void label(HDC dc, int x, int y, int w, int h, COLORREF color, const WCHAR* str)
{
  RECT r = {x,y,x+w,y+h};
  SetTextColor(dc, color);
  DrawTextW(dc, str, -1, &r, DT_SINGLELINE|DT_VCENTER|DT_END_ELLIPSIS|DT_NOPREFIX);
}

static uint32_t* board_pixels(int w, int h)
{
  HDC dc = CreateCompatibleDC(NULL);
  if (!dc) return NULL;
  BITMAPINFO info = {0};
  info.bmiHeader = (BITMAPINFOHEADER){sizeof(BITMAPINFOHEADER),w,-h,1,32,BI_RGB};
  uint32_t *bits = NULL, *out = NULL;
  HBITMAP bm = CreateDIBSection(dc,&info,DIB_RGB_COLORS,(void**)&bits,NULL,0);
  int row = h/21, pad = w/50, col = (w-3*pad)/2;
  HFONT font = CreateFontW(-row*2/3,0,0,0,FW_SEMIBOLD,0,0,0,DEFAULT_CHARSET,0,0,ANTIALIASED_QUALITY,0,L"Segoe UI");
  if (bm && font && bits) {
    HGDIOBJ old = SelectObject(dc,bm), prev = SelectObject(dc,font);
    COLORREF white = RGB(245,249,255), muted = RGB(158,183,206);
    SetBkMode(dc,TRANSPARENT);
    block(dc,0,0,w,h,RGB(9,18,36));
    label(dc,pad,0,w-2*pad,2*row,white,L"AFC CHAMPIONS LEAGUE ELITE    /    SORTEO DE LA FASE LIGA");
    AcquireSRWLockShared(&lock);
    for (int z=0; z<2; z++) {
      int x = pad+z*(col+pad);
      COLORREF accent = z ? RGB(76,222,202) : RGB(255,189,85);
      block(dc,x,2*row,col,row,accent);
      label(dc,x+pad,2*row,col-pad,row,RGB(8,21,37),z ? L"TABLA 2     ESTE    /    E - H" : L"TABLA 1     OESTE    /    A - D");
      for (int j=0; j<16; j++) {
        int i = z*16+j, y = (3+j)*row;
        WCHAR number[12];
        swprintf(number,12,L"%c  %02d",'A'+i/4,j+1);
        block(dc,x,y,col,row,i==selected ? RGB(37,83,121) : j%2 ? RGB(17,32,54) : RGB(22,39,64));
        if (i==selected) block(dc,x,y,5,row,accent);
        label(dc,x+pad/2,y,col/5,row,accent,number);
        label(dc,x+col/5,y,col*4/5-pad/2,row,white,names[i]);
      }
    }
    rendered = revision;
    ReleaseSRWLockShared(&lock);
    label(dc,pad,19*row,w-2*pad,2*row,muted,L"8 partidos por club   /   4 en casa y 4 fuera   /   Pasan 8 por tabla                  F8   Cerrar");
    GdiFlush();
    out = malloc((size_t)w*h*4);
    if (out) for (int i=0; i<w*h; i++) {
      uint32_t p=bits[i];
      out[i]=0xff000000u | ((p&255)<<16) | (p&0xff00) | ((p>>16)&255);
    }
    SelectObject(dc,prev);
    SelectObject(dc,old);
  }
  if (bm) DeleteObject(bm);
  if (font) DeleteObject(font);
  DeleteDC(dc);
  return out;
}

#define ACLE_BOARD
#include "fl26wm.c"