<img src="./xmp.png" width="50%">

# Maimai BPSR Profile & Avatar Customizer

Profile card and avatar customization tool for **Blue Protocol: Star Resonance** (BPSR).

[中文](README.md) | **English** | [日本語](README_JA.md)

> ⚠ This tool is completely free and source-available (MITNC-1.0). Please do not pay for it. Modifying local game files may result in account suspension. Use at your own risk.

## Features

- **Auto-search** — Scans game packages (.pkg) to locate profile card and avatar textures; works with CN, TW, HK/Macau, JP, and international servers
- **Image editor** — Crop, pan, zoom, brightness/contrast/saturation/color temperature, arrow-key 1px/10px nudging
- **In-game tone matching** — Pre-compensates the image (including Bloom inversion) before writing to reduce color shift, shadow lift, and highlight compression
- **Result preview** — Offline three-column preview of the predicted in-game result, without consuming photo items
- **Presets** — Save the cropped result and color settings; load immediately when selected
- **Safe writing** — Automatic backup before modification, auto-rollback on failure, auto-restore on exit
- **Interactive workflow** — Automatically adjusts the game window resolution and guides you through the photo steps
- **Manual window capture** — Manually select the game window if auto-detection fails

## Quick Start

1. Download the latest exe from [Releases](https://github.com/OatmeaILL/StarResonance-ProfileCustomizer/releases) and run it; accept the User Agreement on first launch.
2. **Select folder & search**: choose the game installation folder (must contain `Star_Data/StreamingAssets/container`), click "Scan Packages" → "Start Search"; card and avatar resources are assigned automatically.
3. **Edit image**: choose a card or avatar image and adjust the crop box; optionally adjust colors, enable "Match tone" or "Preview", then click "Confirm Crop".
4. **Apply changes**: make sure the game is running in windowed mode; once the tool shows green "Connected", click "Replace Profile Card / Replace Avatar" and follow the on-screen steps.

> **Notes**
> - Enter the guild (association) scene before starting, otherwise later steps may stall.
> - During the profile card workflow, drag the orange camera frame as prompted, or the photo will turn out gray.
> - See the in-app "Tutorial" button for full instructions.

## Backup & Restore

- Original files are backed up automatically before modification; failures roll back automatically; backups are restored when the program exits.
- You can also click "Restore" in the main window at any time.
- User data (config, backups, logs) lives in `%LOCALAPPDATA%\SRProfileCustomizer`; the crop cache lives in `%TEMP%\SRProfileCustomizer`.

## FAQ

**Q. The card photo is gray?**  
A. In step 4 of the card workflow, drag the orange camera frame up and down again as prompted.

**Q. Window resolution does not change / game not detected?**  
A. Switch the game to windowed mode first; if it still fails, click "Manually Capture Game Window" or run the tool as administrator.

**Q. Progress bar stuck at 45%?**  
A. Do not restart the game or switch scenes after replacing files. Enter the guild scene first.

**Q. Writing failed?**  
A. The tool automatically tries to roll back from backup. Check the log and try the following:
- Permission denied / file in use: fully exit the game and run the tool as administrator
- Not enough disk space: free space on the game drive and the system drive
- Package parse failed / texture not found: run "Scan Packages" and "Start Search" again; if it still fails, repair the game in WeGame
- Texture write/pack failed: make sure you use the latest version (1.1.2 fixed the packaged build write failure); add the tool to your antivirus whitelist
- Rollback failed: backups remain in `%LOCALAPPDATA%\SRProfileCustomizer\bak`; click "Restore", copy them back manually, or repair the game in WeGame

**Q. The new version does not work; can I go back to an older version?**  
A. Click "Restore" first to revert game files, then download a previously working version from Releases or the mirror.

**Q. Can I use this on international, TW, HK/Macau, or JP servers?**  
A. Yes. The tool auto-detects StarTW.exe / StarHK.exe / StarJP.exe / BPSRJP.exe / BPSR.exe; if not detected, use "Manually Capture Game Window".

## Debug & Feedback

Enable "Debug Mode" in Settings and restart; logs are written to `%LOCALAPPDATA%\SRProfileCustomizer\logs`. When opening an [Issue](https://github.com/OatmeaILL/StarResonance-ProfileCustomizer/issues), attach the most recent log file.

## Run & Build from Source

The source lives in `srcmain/` and contains no update check, announcements, usage reporting, or other network features. Requires Python 3.8+ on Windows.

```bash
cd srcmain
pip install -r requirements.txt
python main.py
```

Build a standalone exe:

```bash
cd srcmain
pip install pyinstaller
pyinstaller build_spec.spec
```

## Changelog

### 1.1.2
- Fixed package writing failing with a texture write error in the packaged build: bundled the missing audio component runtime file and preloaded the texture writing module
- Added common failure causes, fixes, and rollback instructions to the FAQ

### 1.1.1
- UI and interaction improvements: light theme, custom title bar, unified dialogs, redesigned settings page, rewritten tutorial
- Presets load immediately when selected; importing a new image clears the old crop cache
- Fixed controls staying active while writing packages, duplicate manual package assignment, and blank first paint of message dialogs

### 1.1.0
- Config, backups, and logs moved to `%LOCALAPPDATA%\SRProfileCustomizer`; crop cache moved to the system temp folder
- Rewrote package writing: keeps original compression, atomic replacement, and syncs the external index
- Much faster cropping and color adjustment for large images
- Fixed crop box drift after resizing, search results not applied after stopping midway, and occasional freezes when resizing the game window

> Older release notes: see [GitHub Releases](https://github.com/OatmeaILL/StarResonance-ProfileCustomizer/releases).

## Disclaimer

This tool is **completely free and source-available under MITNC-1.0** (see [LICENSE](LICENSE)). Please do not pay for it.  
It modifies local game files, which may cause game corruption, data anomalies, and **account suspension risk**. Use at your own risk; the author assumes no responsibility for any consequences.

## License

Released under the **MIT + NO CLAUDE License (MITNC-1.0)**. See [LICENSE](LICENSE) for the full text.

## Author

- OatmeaILL & GLM5.2
- GitHub: [OatmeaILL](https://github.com/OatmeaILL)
- Level 8 active guild【瑝珑】, ID: 40384
