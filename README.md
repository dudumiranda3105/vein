<img src=".github/readme/title.png" alt="VEIN: its name is stamped on a torn red tag, next to a pixel-art droplet of blood. A stupidly fast media downloader. yt-dlp + ffmpeg in a native window. Written in blood, one .exe, no electron." width="100%">

**The Windows media downloader that bleeds**, written in [Blood](https://github.com/anomalyco/blood). Paste a link, hit return, and watch the blood run. It is a native D3D12 window around [`yt-dlp`](https://github.com/yt-dlp/yt-dlp) and [`FFmpeg`](https://ffmpeg.org/): one `.exe`, no Electron, no browser engine.

### <img src=".github/readme/install.png" alt="Install" height="48">

Download [`vein.exe`](../../releases/latest/download/vein.exe) directly from [Releases](../../releases), or download `vein-<version>-windows-x64.zip` and unzip it. VEIN needs `yt-dlp` and `FFmpeg` on your `PATH`:

```powershell
winget install yt-dlp.yt-dlp Gyan.FFmpeg
```

`vein.exe` is not code-signed, so Windows SmartScreen may warn on the first launch. Choose **More info > Run anyway**. Every release has a `SHA256SUMS.txt` and a build attestation: `gh attestation verify <zip> -R <owner>/vein`.

For multi-connection downloads, install [`aria2`](https://aria2.github.io/) as well (`winget install aria2.aria2`). VEIN finds it on its own and the badge in the header turns from `TURBO -N8` to `ARIA2C 16X`.

### <img src=".github/readme/features.png" alt="Features" height="48">

- **One window, one flow.** Paste (or press `Enter`), pick `BEST MP4`, `1080P`, `720P`, `MP3` or `M4A`, and go. Subtitles, thumbnail and playlist are one click each.
- **Fast by default.** `--concurrent-fragments 8`, `--http-chunk-size 10M`, a persistent player cache, and `aria2c` when it is installed. M4A takes the AAC stream as it is, so FFmpeg has nothing to re-encode.
- **Honest numbers.** Live title, speed, ETA and bytes, and how long each download took once it is done (`18.2 MiB in 4.3s`).
- **1 to 3 downloads at once**, on a fixed worker pool that never blocks the window.
- **History that stays.** Every finished or failed download is kept in a local SQLite file (`%LOCALAPPDATA%\vein\history.db`), with its time. Re-queue or delete from the list.
- **Looks like Blood.** The Blood site's own fonts, [Anton](https://fonts.google.com/specimen/Anton) and [OpenMono](https://github.com/anomalyco/openmono), are packed inside the `.exe`. The tabs glide on springs, the numbers roll, and the droplet is a ray-marched 3D model drawn as dithered pixel art, all in Blood.

### <img src=".github/readme/build.png" alt="Build" height="48">

You need [Blood](https://github.com/anomalyco/blood) `0.0.24`, LLVM and the Windows SDK (see the Blood install guide).

```powershell
blood check
blood test
blood test --fuzz 5s --engine vm
blood build --release vein.main -o vein.exe
python scripts/embed_icon.py vein.exe packaging/vein.ico
```

`scripts/release.ps1` does all of it and writes the zip to `dist/`. The art in this README comes from `scripts/art.py`, the icon from `scripts/icon.py`, and `src/fonts.blood` from `scripts/fonts.py` (they need `pip install pillow fonttools brotli`).

`vein.exe --version`, `--headless-render check --frames 8 --screenshot out.png` and `--selftest-history` are there for CI. `--frameless` opens a borderless panel.

### <img src=".github/readme/license.png" alt="License" height="48">

[MIT](LICENSE). Anton and OpenMono are under [OFL 1.1](packaging/fonts/OFL.txt). VEIN calls `yt-dlp` and `FFmpeg` as separate programs and does not ship them.
