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
#include <dwmapi.h>
#include <stdint.h>

#ifndef DWMWA_USE_IMMERSIVE_DARK_MODE
#define DWMWA_USE_IMMERSIVE_DARK_MODE 20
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

uint64_t vein_win_apply_chrome(void) {
    FindCtx ctx = { .pid = GetCurrentProcessId(), .found = NULL };
    EnumWindows(enum_find_vein, (LPARAM)&ctx);
    HWND hwnd = ctx.found;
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

    // Match blood-lang.org exact obsidian #090909 caption & bone #e3e1dd title text
    BOOL dark = TRUE;
    COLORREF caption = RGB(9, 9, 9);
    COLORREF border  = RGB(38, 34, 36);
    COLORREF text    = RGB(227, 225, 221);
    (void)DwmSetWindowAttribute(hwnd, DWMWA_USE_IMMERSIVE_DARK_MODE, &dark, sizeof(dark));
    (void)DwmSetWindowAttribute(hwnd, DWMWA_CAPTION_COLOR, &caption, sizeof(caption));
    (void)DwmSetWindowAttribute(hwnd, DWMWA_BORDER_COLOR, &border, sizeof(border));
    (void)DwmSetWindowAttribute(hwnd, DWMWA_TEXT_COLOR, &text, sizeof(text));

    SetWindowPos(hwnd, NULL, 0, 0, 0, 0,
        SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE | SWP_FRAMECHANGED);
    return 1uLL;
}
