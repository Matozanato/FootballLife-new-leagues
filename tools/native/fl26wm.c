/* fl26wm.dll -- the FL 2027 watermark on its own (mato 24.11.2026): "Powered by FL ModStudio",
 * a small half-transparent line in the bottom-right corner of every FL 2027 screen that is not a
 * match. It only draws. Nothing else of the game or of the world depends on it, and it switches
 * nothing off: when it cannot draw, the game and the world go on as they are and sider.log says
 * "display check" and a number. Never in FL26 (the exe's name is not FL_2027.exe).
 *
 * The drawing is fl26swiss's watermark of 0.4.0 (08.11.2026), taken out of that DLL without its
 * checks: no deadline, no render heartbeat, no self-check, no audit from fl26chain, no world off.
 *
 * How it draws: IDXGISwapChain::Present, slot 8 of the swap chains' vtable in dxgi.dll, read from a
 * swap chain of our own on a hidden window. The loader runs before the game makes its device, and
 * on Windows that first try comes back with 0x887a0001, so a thread of ours tries again once a
 * second (B461: never on the loader's thread) and stops once the slot is ours. We take the slot
 * once and call on whatever was there; a hook that takes it after us (sider's overlay) calls on us.
 * The thread never takes the slot back from anyone. The text is drawn once per back-buffer size with
 * GDI into a texture (premultiplied alpha, a soft shadow) and put on the back buffer as one quad;
 * every piece of D3D11 state we touch is read first and put back after.
 * Match or menu: the game's match::Match object (g_match, set by its constructor, cleared by its
 * destructor) is alive and the match listener's state byte is 0xe (the walk-out demo) or past it --
 * no watermark then. Both are plain reads, found by pattern with the class's RTTI name checked.
 * Nothing of the game's code is patched. When they are not found, nothing is drawn at all. */
#define WIN32_LEAN_AND_MEAN
#ifndef COBJMACROS
#define COBJMACROS
#endif
#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>
#include <d3d11.h>
#include "fl26wm_data.h"

#ifdef ACLE_BOARD
#define WM_OPACITY 1.0f
#else
#define WM_OPACITY     0.62f
#endif

/* ---- the log, read by the loader (fl26_wm_log) ---- */
static char          g_log[4096];
static volatile LONG g_loglen;
static void logf(const char* fmt, ...)
{
  char line[256];
  va_list ap; va_start(ap, fmt);
  int n = vsnprintf(line, sizeof line - 1, fmt, ap);
  va_end(ap);
  if (n < 0) return;
  if (n > (int)sizeof line - 2) n = (int)sizeof line - 2;
  line[n++] = '\n';
  LONG at = InterlockedExchangeAdd(&g_loglen, n);
  if (at + n < (LONG)sizeof g_log) memcpy(g_log + at, line, n);
  else InterlockedExchangeAdd(&g_loglen, -n);
}
__declspec(dllexport) int fl26_wm_log(char* out, int cap)
{
  LONG n = InterlockedExchange(&g_loglen, 0);
  if (n > cap - 1) n = cap - 1;
  if (n < 0) n = 0;
  memcpy(out, g_log, n); out[n] = 0;
  return n;
}

static const GUID WM_IID_DEVICE = { 0xdb6f6ddb, 0xac77, 0x4e88, { 0x82,0x53,0x81,0x9d,0xf9,0xbb,0xf1,0x40 } };
static const GUID WM_IID_TEX2D  = { 0x6f15aaf2, 0xd208, 0x4e89, { 0x9a,0xb4,0x48,0x95,0x35,0xd3,0x4f,0x9c } };

typedef HRESULT (STDMETHODCALLTYPE *wm_present_fn)(IDXGISwapChain*, UINT, UINT);
static void* volatile*        g_wm_slot;           /* &vtable[8] in dxgi.dll */
static wm_present_fn          g_wm_real;           /* dxgi's own Present */
static volatile wm_present_fn g_wm_next;           /* what we call on: what was on the slot when we took it */
static volatile LONG          g_wm_say;
static volatile uint32_t      g_wm_seen, g_wm_drawn;
static volatile DWORD         g_wm_tid;
static int                    g_wm_api;
static uint32_t               g_wm_hr;

/* the decoded text (WM_TEXT_OBF ^ the keystream): built once, never a plain string in the binary */
static wchar_t g_wm_text[WM_TEXT_N + 1];
static int     g_wm_text_ok;
static const wchar_t* wm_textstr(void)
{
  if (!g_wm_text_ok) {
    unsigned char b[WM_TEXT_N * 2];
    for (int i = 0; i < WM_TEXT_N * 2; i++) b[i] = (unsigned char)(WM_TEXT_OBF[i] ^ (WM_TEXT_KEY[i % 8] ^ ((i * WM_OBF_STEP) & 0xff)));
    memcpy(g_wm_text, b, sizeof b); g_wm_text[WM_TEXT_N] = 0;
    g_wm_text_ok = 1;
  }
  return g_wm_text;
}

/* user32 / gdi32 / d3d11 by name */
static __typeof__(&RegisterClassExW)         p_RegisterClassExW;
static __typeof__(&UnregisterClassW)         p_UnregisterClassW;
static __typeof__(&CreateWindowExW)          p_CreateWindowExW;
static __typeof__(&DestroyWindow)            p_DestroyWindow;
static __typeof__(&DefWindowProcW)           p_DefWindowProcW;
static __typeof__(&CreateCompatibleDC)       p_CreateCompatibleDC;
static __typeof__(&CreateDIBSection)         p_CreateDIBSection;
static __typeof__(&CreateFontW)              p_CreateFontW;
static __typeof__(&SelectObject)             p_SelectObject;
static __typeof__(&DeleteObject)             p_DeleteObject;
static __typeof__(&DeleteDC)                 p_DeleteDC;
static __typeof__(&SetBkMode)                p_SetBkMode;
static __typeof__(&SetTextColor)             p_SetTextColor;
static __typeof__(&TextOutW)                 p_TextOutW;
static __typeof__(&GetTextExtentPoint32W)    p_GetTextExtentPoint32W;
static __typeof__(&GdiFlush)                 p_GdiFlush;
static PFN_D3D11_CREATE_DEVICE_AND_SWAP_CHAIN p_D3D11CreateDeviceAndSwapChain;

static int wm_api(void)
{
  HMODULE u = LoadLibraryA("user32.dll"), g = LoadLibraryA("gdi32.dll"), d = LoadLibraryA("d3d11.dll");
  if (!u || !g || !d) return 0;
#define WM_GET(m, f) if (!(p_##f = (__typeof__(p_##f))(void*)GetProcAddress(m, #f))) return 0
  WM_GET(u, RegisterClassExW); WM_GET(u, UnregisterClassW); WM_GET(u, CreateWindowExW); WM_GET(u, DestroyWindow);
  WM_GET(u, DefWindowProcW);
  WM_GET(g, CreateCompatibleDC); WM_GET(g, CreateDIBSection); WM_GET(g, CreateFontW); WM_GET(g, SelectObject);
  WM_GET(g, DeleteObject); WM_GET(g, DeleteDC); WM_GET(g, SetBkMode); WM_GET(g, SetTextColor); WM_GET(g, TextOutW);
  WM_GET(g, GetTextExtentPoint32W); WM_GET(g, GdiFlush);
  WM_GET(d, D3D11CreateDeviceAndSwapChain);
#undef WM_GET
  return 1;
}

/* ---- the text: GDI once per back-buffer size, into premultiplied RGBA ---- */
/* the font's pixel height for a back buffer h tall: 18 at 1080, 12 at 720, never under 10 */
static int wm_font_px(unsigned h) { int px = (int)(h * 0.0167f + 0.5f); return px < 10 ? 10 : px > 48 ? 48 : px; }
/* inside the FL theme's thin red frame (mato 08.11.): at 1080 lines its right edge is 34 px in and its
   bottom 24 px up, so 48 and 36 keep the text clear of the line and the rounded corner */
static int wm_margin_x(unsigned h) { int m = (int)(h * 0.0444f + 0.5f); return m < 4 ? 4 : m; }
static int wm_margin_y(unsigned h) { int m = (int)(h * 0.0333f + 0.5f); return m < 4 ? 4 : m; }

/* coverage of a GDI pixel: white text on black, so its brightest channel */
static int wm_cov(const unsigned char* src, int w, int x, int y)
{
  if (x < 0 || y < 0) return 0;
  const unsigned char* q = src + ((size_t)y * w + x) * 4;
  int c = q[0] > q[1] ? q[0] : q[1];
  return c > q[2] ? c : q[2];
}
/* the text at px into a new buffer (free it); 0 when GDI fails */
static uint32_t* wm_raster(int px, int* ow, int* oh)
{
  const wchar_t* txt = wm_textstr();
  int n = WM_TEXT_N, sh = px >= 16 ? 2 : 1;
  HDC dc = p_CreateCompatibleDC(0);
  if (!dc) return 0;
  HFONT f = p_CreateFontW(-px, 0, 0, 0, FW_SEMIBOLD, 0, 0, 0, DEFAULT_CHARSET, OUT_DEFAULT_PRECIS, CLIP_DEFAULT_PRECIS,
                          ANTIALIASED_QUALITY, DEFAULT_PITCH | FF_SWISS, L"Segoe UI");
  HGDIOBJ of = f ? p_SelectObject(dc, f) : 0;
  SIZE s = { 0, 0 };
  uint32_t* out = 0;
  if (f && p_GetTextExtentPoint32W(dc, txt, n, &s) && s.cx > 0 && s.cy > 0) {
    int w = s.cx + sh + 2, h = s.cy + sh + 2;
    BITMAPINFO bi; memset(&bi, 0, sizeof bi);
    bi.bmiHeader.biSize = sizeof bi.bmiHeader; bi.bmiHeader.biWidth = w; bi.bmiHeader.biHeight = -h;
    bi.bmiHeader.biPlanes = 1; bi.bmiHeader.biBitCount = 32; bi.bmiHeader.biCompression = BI_RGB;
    void* bits = 0;
    HBITMAP bm = p_CreateDIBSection(dc, &bi, DIB_RGB_COLORS, &bits, 0, 0);
    if (bm && bits) {
      HGDIOBJ ob = p_SelectObject(dc, bm);
      memset(bits, 0, (size_t)w * h * 4);
      p_SetBkMode(dc, TRANSPARENT); p_SetTextColor(dc, RGB(255, 255, 255));
      p_TextOutW(dc, 1, 1, txt, n);
      p_GdiFlush();
      const unsigned char* src = (const unsigned char*)bits;
      out = (uint32_t*)malloc((size_t)w * h * 4);
      if (out) {
        for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
          int t = wm_cov(src, w, x, y), d = wm_cov(src, w, x - sh, y - sh) * 3 / 4;   /* the text, its shadow down-right */
          int a = t + d * (255 - t) / 255;                                            /* white over black, premultiplied */
          out[y * w + x] = (uint32_t)t | (uint32_t)t << 8 | (uint32_t)t << 16 | (uint32_t)a << 24;
        }
        *ow = w; *oh = h;
      }
      p_SelectObject(dc, ob);
    }
    if (bm) p_DeleteObject(bm);
  }
  if (of) p_SelectObject(dc, of);
  if (f) p_DeleteObject(f);
  p_DeleteDC(dc);
  return out;
}

/* ---- the D3D11 side: objects on the game's device, made at its first frame ---- */
static ID3D11Device*             g_wd;
static ID3D11VertexShader*       g_wvs;
static ID3D11PixelShader*        g_wps;
static ID3D11Buffer*             g_wcb;
static ID3D11BlendState*         g_wbs;
static ID3D11RasterizerState*    g_wrs;
static ID3D11DepthStencilState*  g_wdss;
static ID3D11ShaderResourceView* g_wsrv;
static UINT g_ww, g_wh;          /* the back buffer the text was made for */
static int  g_wfail;             /* this device took none of our objects: nothing drawn */

#define WM_REL(p) do { if (p) { (p)->lpVtbl->Release(p); (p) = 0; } } while (0)
static void wm_free(void)
{
  WM_REL(g_wsrv); WM_REL(g_wdss); WM_REL(g_wrs); WM_REL(g_wbs); WM_REL(g_wcb); WM_REL(g_wps); WM_REL(g_wvs); WM_REL(g_wd);
  g_ww = g_wh = 0; g_wfail = 0;
}
static int wm_make(ID3D11Device* dev)
{
  if (FAILED(ID3D11Device_CreateVertexShader(dev, WM_VS, sizeof WM_VS, 0, &g_wvs))) return 0;
  if (FAILED(ID3D11Device_CreatePixelShader(dev, WM_PS, sizeof WM_PS, 0, &g_wps))) return 0;
  D3D11_BUFFER_DESC bd; memset(&bd, 0, sizeof bd);
  bd.ByteWidth = 32; bd.Usage = D3D11_USAGE_DEFAULT; bd.BindFlags = D3D11_BIND_CONSTANT_BUFFER;
  if (FAILED(ID3D11Device_CreateBuffer(dev, &bd, 0, &g_wcb))) return 0;
  D3D11_BLEND_DESC bl; memset(&bl, 0, sizeof bl);
  bl.RenderTarget[0].BlendEnable = TRUE;
  bl.RenderTarget[0].SrcBlend = D3D11_BLEND_ONE;       bl.RenderTarget[0].DestBlend = D3D11_BLEND_INV_SRC_ALPHA;
  bl.RenderTarget[0].BlendOp = D3D11_BLEND_OP_ADD;
  bl.RenderTarget[0].SrcBlendAlpha = D3D11_BLEND_ONE;  bl.RenderTarget[0].DestBlendAlpha = D3D11_BLEND_INV_SRC_ALPHA;
  bl.RenderTarget[0].BlendOpAlpha = D3D11_BLEND_OP_ADD;
  bl.RenderTarget[0].RenderTargetWriteMask = D3D11_COLOR_WRITE_ENABLE_ALL;
  if (FAILED(ID3D11Device_CreateBlendState(dev, &bl, &g_wbs))) return 0;
  D3D11_RASTERIZER_DESC rs; memset(&rs, 0, sizeof rs);
  rs.FillMode = D3D11_FILL_SOLID; rs.CullMode = D3D11_CULL_NONE; rs.DepthClipEnable = TRUE;
  if (FAILED(ID3D11Device_CreateRasterizerState(dev, &rs, &g_wrs))) return 0;
  D3D11_DEPTH_STENCIL_DESC ds; memset(&ds, 0, sizeof ds);
  ds.DepthEnable = FALSE; ds.DepthWriteMask = D3D11_DEPTH_WRITE_MASK_ZERO; ds.DepthFunc = D3D11_COMPARISON_ALWAYS;
  if (FAILED(ID3D11Device_CreateDepthStencilState(dev, &ds, &g_wdss))) return 0;
  return 1;
}
/* the text for a back buffer w x h: its texture, and where it goes (the constant buffer) */
static int wm_text(ID3D11Device* dev, ID3D11DeviceContext* cx, UINT w, UINT h)
{
  WM_REL(g_wsrv);
#ifdef ACLE_BOARD
  int th = h*4/5, tw = th*8/5;
  if (tw > (int)w*9/10) { tw=w*9/10; th=tw*5/8; }
  if (th < 210) return 0;
  int mx = (w-tw)/2, my = (h-th)/2;
  uint32_t* pix = board_pixels(tw,th);
  if (!pix) return 0;
#else
  int px = wm_font_px(h), mx = wm_margin_x(h), my = wm_margin_y(h), tw = 0, th = 0;
  uint32_t* pix = 0;
  for (;;) {                                         /* a narrow window: smaller text, never off the edge */
    pix = wm_raster(px, &tw, &th);
    if (!pix) return 0;
    if (tw + 2 * mx <= (int)w || px <= 8) break;
    free(pix); pix = 0; px--;
  }
#endif
  D3D11_TEXTURE2D_DESC td; memset(&td, 0, sizeof td);
  td.Width = tw; td.Height = th; td.MipLevels = 1; td.ArraySize = 1; td.Format = DXGI_FORMAT_R8G8B8A8_UNORM;
  td.SampleDesc.Count = 1; td.Usage = D3D11_USAGE_IMMUTABLE; td.BindFlags = D3D11_BIND_SHADER_RESOURCE;
  D3D11_SUBRESOURCE_DATA sd; memset(&sd, 0, sizeof sd);
  sd.pSysMem = pix; sd.SysMemPitch = (UINT)tw * 4;
  ID3D11Texture2D* tex = 0;
  HRESULT hr = ID3D11Device_CreateTexture2D(dev, &td, &sd, &tex);
  free(pix);
  if (FAILED(hr) || !tex) return 0;
  hr = ID3D11Device_CreateShaderResourceView(dev, (ID3D11Resource*)tex, 0, &g_wsrv);
  ID3D11Texture2D_Release(tex);
  if (FAILED(hr)) return 0;
  int x = (int)w - mx - tw, y = (int)h - my - th;
  if (x < 0) x = 0;
  if (y < 0) y = 0;
  float cb[8] = { 2.0f * x / w - 1.0f, 1.0f - 2.0f * y / h, 2.0f * (x + tw) / w - 1.0f, 1.0f - 2.0f * (y + th) / h,
                  WM_OPACITY, (float)x, (float)y, 0.0f };
  ID3D11DeviceContext_UpdateSubresource(cx, (ID3D11Resource*)g_wcb, 0, 0, cb, 0, 0);
  g_ww = w; g_wh = h;
  InterlockedOr(&g_wm_say, 8);
  return 1;
}

/* one frame: the quad over the back buffer, the context's state as it was before and after */
static void wm_draw(IDXGISwapChain* sc)
{
  ID3D11Device* dev = 0;
  if (FAILED(IDXGISwapChain_GetDevice(sc, &WM_IID_DEVICE, (void**)&dev)) || !dev) return;
  if (dev != g_wd) { wm_free(); g_wd = dev; ID3D11Device_AddRef(dev); }
  ID3D11Device_Release(dev);
  if (g_wfail) return;
  if (!g_wvs && !wm_make(dev)) { g_wfail = 1; InterlockedOr(&g_wm_say, 16); return; }
  ID3D11Texture2D* bb = 0;
  if (FAILED(IDXGISwapChain_GetBuffer(sc, 0, &WM_IID_TEX2D, (void**)&bb)) || !bb) return;
  D3D11_TEXTURE2D_DESC bd; ID3D11Texture2D_GetDesc(bb, &bd);
  ID3D11RenderTargetView* rtv = 0;
  if (FAILED(ID3D11Device_CreateRenderTargetView(dev, (ID3D11Resource*)bb, 0, &rtv)) || !rtv) { ID3D11Texture2D_Release(bb); return; }
  ID3D11DeviceContext* cx = 0;
  ID3D11Device_GetImmediateContext(dev, &cx);
  if (!cx) { WM_REL(rtv); ID3D11Texture2D_Release(bb); return; }
  if ((bd.Width != g_ww || bd.Height != g_wh || !g_wsrv) && !wm_text(dev, cx, bd.Width, bd.Height)) {
    g_ww = g_wh = 0; WM_REL(rtv); ID3D11Texture2D_Release(bb); ID3D11DeviceContext_Release(cx); return;
  }
  /* what is there now */
  ID3D11RenderTargetView* o_rtv[D3D11_SIMULTANEOUS_RENDER_TARGET_COUNT]; ID3D11DepthStencilView* o_dsv = 0;
  ID3D11BlendState* o_bs = 0; FLOAT o_bf[4]; UINT o_sm = 0;
  ID3D11DepthStencilState* o_dss = 0; UINT o_sref = 0;
  D3D11_VIEWPORT o_vp[D3D11_VIEWPORT_AND_SCISSORRECT_OBJECT_COUNT_PER_PIPELINE];
  UINT o_nvp = D3D11_VIEWPORT_AND_SCISSORRECT_OBJECT_COUNT_PER_PIPELINE;
  ID3D11RasterizerState* o_rs = 0; ID3D11InputLayout* o_il = 0; D3D11_PRIMITIVE_TOPOLOGY o_tp;
  ID3D11VertexShader* o_vs = 0; ID3D11PixelShader* o_ps = 0; ID3D11GeometryShader* o_gs = 0;
  ID3D11HullShader* o_hs = 0; ID3D11DomainShader* o_ds = 0;
  ID3D11ClassInstance* o_ci[5][256]; UINT o_nci[5] = { 256, 256, 256, 256, 256 };
  ID3D11Buffer* o_vcb = 0; ID3D11Buffer* o_pcb = 0; ID3D11ShaderResourceView* o_srv = 0;
  ID3D11DeviceContext_OMGetRenderTargets(cx, D3D11_SIMULTANEOUS_RENDER_TARGET_COUNT, o_rtv, &o_dsv);
  ID3D11DeviceContext_OMGetBlendState(cx, &o_bs, o_bf, &o_sm);
  ID3D11DeviceContext_OMGetDepthStencilState(cx, &o_dss, &o_sref);
  ID3D11DeviceContext_RSGetViewports(cx, &o_nvp, o_vp);
  ID3D11DeviceContext_RSGetState(cx, &o_rs);
  ID3D11DeviceContext_IAGetInputLayout(cx, &o_il);
  ID3D11DeviceContext_IAGetPrimitiveTopology(cx, &o_tp);
  ID3D11DeviceContext_VSGetShader(cx, &o_vs, o_ci[0], &o_nci[0]);
  ID3D11DeviceContext_PSGetShader(cx, &o_ps, o_ci[1], &o_nci[1]);
  ID3D11DeviceContext_GSGetShader(cx, &o_gs, o_ci[2], &o_nci[2]);
  ID3D11DeviceContext_HSGetShader(cx, &o_hs, o_ci[3], &o_nci[3]);
  ID3D11DeviceContext_DSGetShader(cx, &o_ds, o_ci[4], &o_nci[4]);
  ID3D11DeviceContext_VSGetConstantBuffers(cx, 0, 1, &o_vcb);
  ID3D11DeviceContext_PSGetConstantBuffers(cx, 0, 1, &o_pcb);
  ID3D11DeviceContext_PSGetShaderResources(cx, 0, 1, &o_srv);
  /* ours */
  static const FLOAT zero[4] = { 0, 0, 0, 0 };
  D3D11_VIEWPORT vp = { 0.0f, 0.0f, (FLOAT)bd.Width, (FLOAT)bd.Height, 0.0f, 1.0f };
  ID3D11DeviceContext_OMSetRenderTargets(cx, 1, &rtv, 0);
  ID3D11DeviceContext_OMSetBlendState(cx, g_wbs, zero, 0xffffffffu);
  ID3D11DeviceContext_OMSetDepthStencilState(cx, g_wdss, 0);
  ID3D11DeviceContext_RSSetViewports(cx, 1, &vp);
  ID3D11DeviceContext_RSSetState(cx, g_wrs);
  ID3D11DeviceContext_IASetInputLayout(cx, 0);
  ID3D11DeviceContext_IASetPrimitiveTopology(cx, D3D11_PRIMITIVE_TOPOLOGY_TRIANGLESTRIP);
  ID3D11DeviceContext_VSSetShader(cx, g_wvs, 0, 0);
  ID3D11DeviceContext_PSSetShader(cx, g_wps, 0, 0);
  ID3D11DeviceContext_GSSetShader(cx, 0, 0, 0);
  ID3D11DeviceContext_HSSetShader(cx, 0, 0, 0);
  ID3D11DeviceContext_DSSetShader(cx, 0, 0, 0);
  ID3D11DeviceContext_VSSetConstantBuffers(cx, 0, 1, &g_wcb);
  ID3D11DeviceContext_PSSetConstantBuffers(cx, 0, 1, &g_wcb);
  ID3D11DeviceContext_PSSetShaderResources(cx, 0, 1, &g_wsrv);
  ID3D11DeviceContext_Draw(cx, 4, 0);
  /* back as it was */
  ID3D11DeviceContext_PSSetShaderResources(cx, 0, 1, &o_srv);
  ID3D11DeviceContext_PSSetConstantBuffers(cx, 0, 1, &o_pcb);
  ID3D11DeviceContext_VSSetConstantBuffers(cx, 0, 1, &o_vcb);
  ID3D11DeviceContext_DSSetShader(cx, o_ds, o_ci[4], o_nci[4]);
  ID3D11DeviceContext_HSSetShader(cx, o_hs, o_ci[3], o_nci[3]);
  ID3D11DeviceContext_GSSetShader(cx, o_gs, o_ci[2], o_nci[2]);
  ID3D11DeviceContext_PSSetShader(cx, o_ps, o_ci[1], o_nci[1]);
  ID3D11DeviceContext_VSSetShader(cx, o_vs, o_ci[0], o_nci[0]);
  ID3D11DeviceContext_IASetPrimitiveTopology(cx, o_tp);
  ID3D11DeviceContext_IASetInputLayout(cx, o_il);
  ID3D11DeviceContext_RSSetState(cx, o_rs);
  ID3D11DeviceContext_RSSetViewports(cx, o_nvp, o_vp);
  ID3D11DeviceContext_OMSetDepthStencilState(cx, o_dss, o_sref);
  ID3D11DeviceContext_OMSetBlendState(cx, o_bs, o_bf, o_sm);
  ID3D11DeviceContext_OMSetRenderTargets(cx, D3D11_SIMULTANEOUS_RENDER_TARGET_COUNT, o_rtv, o_dsv);
  /* the references the Get calls took */
  for (int i = 0; i < D3D11_SIMULTANEOUS_RENDER_TARGET_COUNT; i++) WM_REL(o_rtv[i]);
  WM_REL(o_dsv); WM_REL(o_bs); WM_REL(o_dss); WM_REL(o_rs); WM_REL(o_il);
  WM_REL(o_vs); WM_REL(o_ps); WM_REL(o_gs); WM_REL(o_hs); WM_REL(o_ds);
  for (int s = 0; s < 5; s++) for (UINT i = 0; i < o_nci[s] && i < 256; i++) WM_REL(o_ci[s][i]);
  WM_REL(o_vcb); WM_REL(o_pcb); WM_REL(o_srv);
  WM_REL(rtv); ID3D11Texture2D_Release(bb); ID3D11DeviceContext_Release(cx);
  if (!g_wm_drawn++) InterlockedOr(&g_wm_say, 4);
}

/* in a match: the game's own match object is alive and the match listener is in its demo
   (walk-out, line-ups) or past it -- from the 3D scene of the intro to the exit teardown */
static volatile uint64_t*      g_wm_gmatch;          /* match::Match* the game keeps while a match exists */
static volatile unsigned char* g_wm_mlstate;         /* the match listener's state, copied every frame */
static int wm_in_match(void) { return *g_wm_gmatch != 0 && *g_wm_mlstate >= 0x0e; }

static HRESULT STDMETHODCALLTYPE wm_present(IDXGISwapChain* sc, UINT sync, UINT flags)
{
  DWORD tid = GetCurrentThreadId();
  if (g_wm_tid == tid) return g_wm_real(sc, sync, flags);   /* back to us through a hook we called: on to dxgi */
  g_wm_tid = tid;
  g_wm_seen++;
#ifdef ACLE_BOARD
  if (!(flags & DXGI_PRESENT_TEST) && board_visible()) {
    AcquireSRWLockShared(&lock);
    if (rendered != revision) g_ww = 0;
    ReleaseSRWLockShared(&lock);
    wm_draw(sc);
  }
#else
  if (!(flags & DXGI_PRESENT_TEST) && !wm_in_match()) wm_draw(sc);
#endif
  HRESULT hr = g_wm_next(sc, sync, flags);
  g_wm_tid = 0;
  return hr;
}

/* a pattern ("48 8d 05 ?? ...") in the exe's executable sections: its address, or 0 when it is
   not there exactly once */
static unsigned char* wm_find(uint64_t base, const char* pat)
{
  unsigned char b[64], m[64];
  int n = 0;
  for (const char* p = pat; *p && n < 64; ) {
    if (*p == ' ') { p++; continue; }
    if (p[0] == '?') { b[n] = 0; m[n++] = 0; p += 2; continue; }
    unsigned v = 0;
    for (int i = 0; i < 2; i++, p++) v = v * 16 + (unsigned)(*p <= '9' ? *p - '0' : (*p | 0x20) - 'a' + 10);
    b[n] = (unsigned char)v; m[n++] = 1;
  }
  HMODULE mod = 0;                         /* a loaded image, its headers there to read */
  if (!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                          (LPCWSTR)(uintptr_t)base, &mod) || (uint64_t)(uintptr_t)mod != base) return 0;
  IMAGE_DOS_HEADER* dos = (IMAGE_DOS_HEADER*)(uintptr_t)base;
  IMAGE_NT_HEADERS64* nt = (IMAGE_NT_HEADERS64*)(uintptr_t)(base + dos->e_lfanew);
  if (dos->e_magic != IMAGE_DOS_SIGNATURE || nt->Signature != IMAGE_NT_SIGNATURE) return 0;
  IMAGE_SECTION_HEADER* sec = IMAGE_FIRST_SECTION(nt);
  unsigned char* hit = 0;
  for (int i = 0; i < nt->FileHeader.NumberOfSections; i++) {
    if (!(sec[i].Characteristics & IMAGE_SCN_MEM_EXECUTE)) continue;
    unsigned char* s = (unsigned char*)(uintptr_t)(base + sec[i].VirtualAddress);
    size_t len = sec[i].SizeOfRawData < sec[i].Misc.VirtualSize ? sec[i].SizeOfRawData : sec[i].Misc.VirtualSize;
    for (size_t k = 0; k + (size_t)n <= len; k++) {
      if (s[k] != b[0]) continue;
      int j = 1;
      while (j < n && (!m[j] || s[k + j] == b[j])) j++;
      if (j < n) continue;
      if (hit) return 0;
      hit = s + k;
    }
  }
  return hit;
}
static unsigned char* wm_rel(unsigned char* p, int at, int end) { return p + end + *(int32_t*)(p + at); }

/* the match flag: g_match, the Match the game makes at the start of the loading into a match and
   clears in its destructor, and g_mlstate, the match listener's state byte (0xe demo, 0xf main,
   0x10..0x14 end / replay / result, 0x15 teardown). Found by pattern, the destructor's vtable
   checked by its RTTI name, the constructor's store cross-checked. 0 ok, 1 not found */
static int wm_flag_install(uint64_t base)
{
  unsigned char* d = wm_find(base, "48 8D 05 ?? ?? ?? ?? 48 89 01 45 33 E4 4C 89 25 ?? ?? ?? ?? 4C 89 25 ?? ?? ?? ?? 48 8D 79 10");
  unsigned char* c = wm_find(base, "4C 89 35 ?? ?? ?? ?? E8 ?? ?? ?? ?? 48 89 05 ?? ?? ?? ?? 48 8D 15");
  unsigned char* s = wm_find(base, "0F B6 43 28 88 05 ?? ?? ?? ?? 44 0F B6 7B 28 44 0F B6 63 29 41 83 FF 15");
  if (!d || !c || !s) return 1;
  unsigned char* vt = wm_rel(d, 3, 7);
  unsigned char* gm = wm_rel(d, 16, 20);
  if (wm_rel(c, 3, 7) != gm) return 1;                 /* the constructor's last store: g_match = this */
  uint64_t col = *(uint64_t*)(vt - 8);
  if (col < base || col >= base + 0x40000000ull) return 1;
  const char* td = (const char*)(uintptr_t)(base + *(uint32_t*)(uintptr_t)(col + 12));
  if (strcmp(td + 0x10, ".?AVMatch@match@@")) return 1;
  g_wm_mlstate = wm_rel(s, 6, 10);
  g_wm_gmatch = (volatile uint64_t*)gm;
  return 0;
}

static LRESULT CALLBACK wm_wndproc(HWND w, UINT m, WPARAM a, LPARAM b) { return p_DefWindowProcW(w, m, a, b); }

/* dxgi's Present slot, read from a swap chain of our own on a hidden window. 0 ok; 1 no
   user32/gdi32/d3d11; 2 no window; 3 no device and swap chain. */
static int wm_slot_find(void)
{
  if (!g_wm_api && !(g_wm_api = wm_api())) return 1;
  HINSTANCE hi = GetModuleHandleA(0);
  WNDCLASSEXW wc; memset(&wc, 0, sizeof wc);
  wc.cbSize = sizeof wc; wc.lpfnWndProc = wm_wndproc; wc.hInstance = hi; wc.lpszClassName = L"fl26wm";
  p_RegisterClassExW(&wc);
  HWND w = p_CreateWindowExW(0, L"fl26wm", L"", WS_OVERLAPPEDWINDOW, 0, 0, 64, 64, 0, 0, hi, 0);
  if (!w) { p_UnregisterClassW(L"fl26wm", hi); return 2; }
  DXGI_SWAP_CHAIN_DESC sd; memset(&sd, 0, sizeof sd);
  sd.BufferCount = 1; sd.BufferDesc.Width = 64; sd.BufferDesc.Height = 64; sd.BufferDesc.Format = DXGI_FORMAT_R8G8B8A8_UNORM;
  sd.BufferUsage = DXGI_USAGE_RENDER_TARGET_OUTPUT; sd.OutputWindow = w; sd.SampleDesc.Count = 1; sd.Windowed = TRUE;
  sd.SwapEffect = DXGI_SWAP_EFFECT_DISCARD;
  IDXGISwapChain* sc = 0; ID3D11Device* dev = 0; ID3D11DeviceContext* cx = 0;
  HRESULT hr = p_D3D11CreateDeviceAndSwapChain(0, D3D_DRIVER_TYPE_HARDWARE, 0, 0, 0, 0, D3D11_SDK_VERSION, &sd, &sc, &dev, 0, &cx);
  if (FAILED(hr)) hr = p_D3D11CreateDeviceAndSwapChain(0, D3D_DRIVER_TYPE_WARP, 0, 0, 0, 0, D3D11_SDK_VERSION, &sd, &sc, &dev, 0, &cx);
  int st = 0;
  if (FAILED(hr) || !sc) { st = 3; g_wm_hr = (uint32_t)hr; }
  else {
    void** vt = *(void***)sc;
    g_wm_real = (wm_present_fn)vt[8];
    g_wm_slot = (void* volatile*)&vt[8];
  }
  if (sc) IDXGISwapChain_Release(sc);
  if (cx) ID3D11DeviceContext_Release(cx);
  if (dev) ID3D11Device_Release(dev);
  p_DestroyWindow(w);
  p_UnregisterClassW(L"fl26wm", hi);
  return st;
}

/* the slot to us, once; the one there now becomes the one we call on. 0 ok */
static int wm_slot_take(void)
{
  DWORD old;
  void* cur = *g_wm_slot;
  if (cur == (void*)(uintptr_t)wm_present) return 0;
  if (!VirtualProtect((void*)g_wm_slot, sizeof(void*), PAGE_READWRITE, &old)) return 4;
  g_wm_next = (wm_present_fn)cur;
  InterlockedCompareExchangePointer((PVOID volatile*)g_wm_slot, (PVOID)(uintptr_t)wm_present, cur);
  VirtualProtect((void*)g_wm_slot, sizeof(void*), old, &old);
  return *g_wm_slot == (void*)(uintptr_t)wm_present ? 0 : 4;
}

/* once a second until the slot is ours (at most ten minutes), then the thread ends */
static DWORD WINAPI wm_watch(LPVOID unused)
{
  (void)unused;
  for (int i = 0; i < 600; i++) {
    Sleep(1000);
    int st = wm_slot_find();
    if (!st) st = wm_slot_take();
    if (!st) { InterlockedOr(&g_wm_say, 2); return 0; }
  }
  InterlockedOr(&g_wm_say, 1);
  return 0;
}

/* what the thread and Present have for sider.log, said on the loader's thread (fl26_wm_tick) */
__declspec(dllexport) void fl26_wm_tick(void)
{
  LONG say = InterlockedExchange(&g_wm_say, 0);
  if (say & 1) logf("fl26wm: display check 3 (0x%08x) -- not drawn", (unsigned)g_wm_hr);
  if (say & 2) logf("fl26wm: display on (%p %p)", (void*)g_wm_slot, (void*)g_wm_real);
  if (say & 4) logf("fl26wm: display first frame (%u seen)", (unsigned)g_wm_seen);
  if (say & 8) logf("fl26wm: display %ux%u", (unsigned)g_ww, (unsigned)g_wh);
  if (say & 16) logf("fl26wm: display check 7 -- not drawn");
}

/* 0 the thread is on its way; 1 not FL 2027 (nothing done); 2 no match flag (nothing drawn); 5 the thread */
__declspec(dllexport) int fl26_wm_install(uint64_t exe_base)
{
  static int done;
  if (done) return 0;
  char exe[MAX_PATH]; DWORD en = GetModuleFileNameA(0, exe, sizeof exe);
  const char* nm = exe + en; while (nm > exe && nm[-1] != '\\' && nm[-1] != '/') nm--;
  if (!(en > 0 && en < sizeof exe && !_stricmp(nm, "FL_2027.exe"))) return 1;
#ifndef ACLE_BOARD
  if (wm_flag_install(exe_base)) { logf("fl26wm: display check 2 -- not drawn"); return 2; }
#endif
  HANDLE th = CreateThread(0, 0, wm_watch, 0, 0, 0);
  if (!th) return 5;
  CloseHandle(th);
  done = 1;
  logf("fl26wm: display check 8 -- later");
  return 0;
}

BOOL WINAPI DllMain(HINSTANCE h, DWORD reason, LPVOID r) { (void)h; (void)reason; (void)r; return TRUE; }
