#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#ifndef UNICODE
#define UNICODE
#endif
#ifndef _UNICODE
#define _UNICODE
#endif

#include <windows.h>
#include <windowsx.h>
#include <commctrl.h>
#include <dwmapi.h>
#include <stdint.h>

#ifndef DWMWA_USE_IMMERSIVE_DARK_MODE
#define DWMWA_USE_IMMERSIVE_DARK_MODE 20
#endif
#ifndef DWMWA_WINDOW_CORNER_PREFERENCE
#define DWMWA_WINDOW_CORNER_PREFERENCE 33
#endif
#ifndef DWMWCP_ROUND
#define DWMWCP_ROUND 2
#endif
#ifndef DWMWA_BORDER_COLOR
#define DWMWA_BORDER_COLOR 34
#endif
#ifndef DWMWA_CAPTION_COLOR
#define DWMWA_CAPTION_COLOR 35
#endif
#ifndef DWMWA_TEXT_COLOR
#define DWMWA_TEXT_COLOR 36
#endif

static const UINT_PTR VEIN_SUBCLASS_ID = 0x5645494Eu;
static const int VEIN_TITLEBAR_H_DP = 36;
static const int VEIN_CAPTION_BTNS_W_DP = 132;
static const int VEIN_RESIZE_BORDER_DP = 6;

static HWND g_vein_hwnd = NULL;

typedef struct {
    DWORD pid;
    HWND  found;
} FindCtx;

static BOOL CALLBACK enum_find_vein(HWND hwnd, LPARAM lp) {
    FindCtx *ctx = (FindCtx *)lp;
    DWORD wpid = 0;
    GetWindowThreadProcessId(hwnd, &wpid);
    if (wpid != ctx->pid) return TRUE;
    if (GetWindow(hwnd, GW_OWNER) != NULL) return TRUE;
    if (!IsWindowVisible(hwnd)) return TRUE;
    WCHAR title[128] = {0};
    GetWindowTextW(hwnd, title, 127);
    if (title[0] == L'V' && title[1] == L'E' && title[2] == L'I' && title[3] == L'N') {
        ctx->found = hwnd;
        return FALSE;
    }
    if (!ctx->found) ctx->found = hwnd;
    return TRUE;
}

static UINT vein_dpi(HWND hwnd) {
    UINT d = GetDpiForWindow(hwnd);
    return (d >= 48u) ? d : 96u;
}

static int vein_dp(int dp, UINT dpi) {
    return MulDiv(dp, (int)dpi, 96);
}

static LRESULT CALLBACK vein_frameless_proc(
    HWND hwnd, UINT msg, WPARAM wp, LPARAM lp,
    UINT_PTR id_subclass, DWORD_PTR ref_data
) {
    (void)id_subclass;
    (void)ref_data;

    switch (msg) {
        case WM_NCCALCSIZE: {
            if (wp == TRUE) {
                NCCALCSIZE_PARAMS *ncp = (NCCALCSIZE_PARAMS *)lp;
                if (ncp && IsZoomed(hwnd) &&
                    (GetWindowLongPtrW(hwnd, GWL_STYLE) & WS_THICKFRAME) != 0) {
                    UINT dpi = vein_dpi(hwnd);
                    int pad = GetSystemMetricsForDpi(SM_CXPADDEDBORDER, dpi);
                    int bx = GetSystemMetricsForDpi(SM_CXFRAME, dpi) + pad;
                    int by = GetSystemMetricsForDpi(SM_CYFRAME, dpi) + pad;
                    ncp->rgrc[0].left   += bx;
                    ncp->rgrc[0].right  -= bx;
                    ncp->rgrc[0].top    += by;
                    ncp->rgrc[0].bottom -= by;
                }
                return 0;
            }
            return 0;
        }
        case WM_NCPAINT:
            return 0;
        case WM_NCACTIVATE:
            return DefSubclassProc(hwnd, msg, wp, (LPARAM)-1);
        case WM_NCHITTEST: {
            LONG_PTR style = GetWindowLongPtrW(hwnd, GWL_STYLE);
            if ((style & WS_THICKFRAME) == 0) {
                return DefSubclassProc(hwnd, msg, wp, lp);
            }
            POINT pt = { GET_X_LPARAM(lp), GET_Y_LPARAM(lp) };
            RECT wr;
            if (!GetWindowRect(hwnd, &wr)) {
                return DefSubclassProc(hwnd, msg, wp, lp);
            }
            UINT dpi = vein_dpi(hwnd);
            int b = vein_dp(VEIN_RESIZE_BORDER_DP, dpi);
            int top_h = vein_dp(VEIN_TITLEBAR_H_DP, dpi);
            int btn_w = vein_dp(VEIN_CAPTION_BTNS_W_DP, dpi);
            if (!IsZoomed(hwnd)) {
                int on_left   = pt.x < wr.left + b;
                int on_right  = pt.x >= wr.right - b;
                int on_top    = pt.y < wr.top + b;
                int on_bottom = pt.y >= wr.bottom - b;
                if (on_top && on_left)     return HTTOPLEFT;
                if (on_top && on_right)    return HTTOPRIGHT;
                if (on_bottom && on_left)  return HTBOTTOMLEFT;
                if (on_bottom && on_right) return HTBOTTOMRIGHT;
                if (on_left)   return HTLEFT;
                if (on_right)  return HTRIGHT;
                if (on_top)    return HTTOP;
                if (on_bottom) return HTBOTTOM;
            }
            POINT cpt = pt;
            RECT cr;
            if (ScreenToClient(hwnd, &cpt) && GetClientRect(hwnd, &cr)) {
                if (cpt.y >= 0 && cpt.y < top_h) {
                    if (cpt.x >= cr.right - btn_w) return HTCLIENT;
                    return HTCAPTION;
                }
                return HTCLIENT;
            }
            if (pt.y < wr.top + top_h) {
                if (pt.x >= wr.right - btn_w) return HTCLIENT;
                return HTCAPTION;
            }
            return HTCLIENT;
        }
        case WM_NCDESTROY:
            RemoveWindowSubclass(hwnd, vein_frameless_proc, VEIN_SUBCLASS_ID);
            if (g_vein_hwnd == hwnd) g_vein_hwnd = NULL;
            break;
        default:
            break;
    }
    return DefSubclassProc(hwnd, msg, wp, lp);
}

static HWND vein_ensure_hwnd(void) {
    if (g_vein_hwnd && IsWindow(g_vein_hwnd)) return g_vein_hwnd;
    FindCtx ctx = { .pid = GetCurrentProcessId(), .found = NULL };
    EnumWindows(enum_find_vein, (LPARAM)&ctx);
    g_vein_hwnd = ctx.found;
    return g_vein_hwnd;
}

uint64_t vein_win_apply_chrome(void) {
    HWND hwnd = vein_ensure_hwnd();
    if (!hwnd) return 0uLL;

    HINSTANCE hinst = GetModuleHandleW(NULL);
    HICON h_sm = (HICON)LoadImageW(hinst, MAKEINTRESOURCEW(1), IMAGE_ICON,
        GetSystemMetrics(SM_CXSMICON), GetSystemMetrics(SM_CYSMICON), LR_DEFAULTCOLOR);
    HICON h_big = (HICON)LoadImageW(hinst, MAKEINTRESOURCEW(1), IMAGE_ICON,
        GetSystemMetrics(SM_CXICON), GetSystemMetrics(SM_CYICON), LR_DEFAULTCOLOR);

    if (h_sm) {
        SendMessageW(hwnd, WM_SETICON, ICON_SMALL, (LPARAM)h_sm);
        SetClassLongPtrW(hwnd, GCLP_HICONSM, (LONG_PTR)h_sm);
    }
    if (h_big) {
        SendMessageW(hwnd, WM_SETICON, ICON_BIG, (LPARAM)h_big);
        SetClassLongPtrW(hwnd, GCLP_HICON, (LONG_PTR)h_big);
    }

    // Remove the OS caption bar visually while preserving WS_THICKFRAME, Aero Snap,
    // Taskbar minimize/restore, Alt+Tab, and drop shadow via DWM frame extension.
    LONG_PTR style = GetWindowLongPtrW(hwnd, GWL_STYLE);
    style |= (WS_THICKFRAME | WS_MINIMIZEBOX | WS_MAXIMIZEBOX | WS_SYSMENU);
    (void)SetWindowLongPtrW(hwnd, GWL_STYLE, style);

    (void)SetWindowSubclass(hwnd, vein_frameless_proc, VEIN_SUBCLASS_ID, 0u);

    BOOL dark = TRUE;
    DWORD corner = DWMWCP_ROUND;
    COLORREF caption = RGB(9, 9, 9);
    COLORREF border  = RGB(52, 42, 46);
    COLORREF text    = RGB(227, 225, 221);
    (void)DwmSetWindowAttribute(hwnd, DWMWA_USE_IMMERSIVE_DARK_MODE, &dark, sizeof(dark));
    (void)DwmSetWindowAttribute(hwnd, DWMWA_WINDOW_CORNER_PREFERENCE, &corner, sizeof(corner));
    (void)DwmSetWindowAttribute(hwnd, DWMWA_CAPTION_COLOR, &caption, sizeof(caption));
    (void)DwmSetWindowAttribute(hwnd, DWMWA_BORDER_COLOR, &border, sizeof(border));
    (void)DwmSetWindowAttribute(hwnd, DWMWA_TEXT_COLOR, &text, sizeof(text));

    MARGINS m = { 0, 0, 1, 0 };
    (void)DwmExtendFrameIntoClientArea(hwnd, &m);

    SetWindowPos(hwnd, NULL, 0, 0, 0, 0,
        SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE | SWP_FRAMECHANGED);
    return 1uLL;
}

uint64_t vein_win_minimize(void) {
    HWND hwnd = vein_ensure_hwnd();
    if (!hwnd) return 0uLL;
    ShowWindow(hwnd, SW_MINIMIZE);
    return 1uLL;
}

uint64_t vein_win_toggle_maximize(void) {
    HWND hwnd = vein_ensure_hwnd();
    if (!hwnd) return 0uLL;
    ShowWindow(hwnd, IsZoomed(hwnd) ? SW_RESTORE : SW_MAXIMIZE);
    return IsZoomed(hwnd) ? 1uLL : 0uLL;
}

uint64_t vein_win_is_maximized(void) {
    HWND hwnd = vein_ensure_hwnd();
    if (!hwnd) return 0uLL;
    return IsZoomed(hwnd) ? 1uLL : 0uLL;
}
