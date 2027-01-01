**English** · [Français](README.fr.md)

# Lasso

**Lasso Video Downloader** (formerly YTDL Interface): a full-featured graphical interface for [yt-dlp](https://github.com/yt-dlp/yt-dlp), the actively maintained successor to youtube-dl. Works with YouTube and 1000+ other sites.

## Supported sites

Lasso downloads from every site yt-dlp supports, more than 1,700: YouTube, Twitch, Vimeo, Dailymotion, X (Twitter), Reddit, TikTok, Instagram, Facebook, SoundCloud, Bandcamp, Bilibili, Kick, Arte, France TV… ([full list](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md)). What differs from site to site are the features around the download:

- **YouTube:** everything works.
  - Videos, playlists and channels, SponsorBlock.
  - The clip editor shows thumbnails along the timeline, chapters and "most replayed" moments.
  - A clip only downloads the parts of the video it needs.
- **Twitch:** VODs, highlights and clips. The clip editor works, without thumbnails or "most replayed" moments, and a clip only downloads its passage.
- **Other sites:** downloading works the same way.
  - The clip editor plays the video directly when the site provides a playable stream. Otherwise, it offers to download a 720p preview first.
  - Chapters appear when the site provides them.
- **Live streams:** they cannot be cut while they are live.
- **Content behind an account** (private or age-restricted videos, often Instagram and Facebook): use the [browser extension](#browser-extension), or your browser's cookies in the *Network & accounts* settings page.
- **Not supported:** DRM-protected services (Netflix, Disney+, Prime Video, Spotify, Deezer…).

## Getting started

**Ready-to-run build (recommended):** from the [Releases](../../releases) page, download the archive for your system, extract it anywhere, and run the executable inside the extracted folder. No install, no prerequisites.

- **Windows:** `Lasso-windows.zip`, then run `Lasso.exe`.
- **Linux (x86_64):** `Lasso-linux.tar.gz`, then:
  ```bash
  tar -xzf Lasso-linux.tar.gz
  ./Lasso/Lasso
  ```
  Works on distributions with glibc 2.35 or newer (Ubuntu 22.04+, Debian 12+, Fedora 36+, Linux Mint 21+...).

> **Windows SmartScreen:** on first launch, Windows may show "Windows protected your PC". This just means the exe is new and unsigned, not yet flagged as trustworthy by SmartScreen's reputation system — it's not a malware detection. Click **More info**, then **Run anyway**.

**From source:** requires Python 3.9+ and the dependencies in `requirements.txt` ([pywebview](https://pywebview.flowrl.com/), which shows the interface in a native window).
```bash
pip install -r requirements.txt
```
- **Windows:** double-click `main.pyw`. The interface relies on WebView2, already present on Windows 10 and 11.
- **Linux:** `python3 main.pyw`. pip installs the Qt WebEngine backend; the GTK backend from system packages (`python3-gi` and `gir1.2-webkit2-4.1` on Debian/Ubuntu) works too.

Either way, if yt-dlp and/or ffmpeg are missing on the machine, the app detects it on startup and offers an install window with a per-component progress bar; installation runs in the background without closing the app. Also reachable any time from the Advanced section ("Download yt-dlp" / "Install ffmpeg" / "Update yt-dlp"), or by clicking the yt-dlp / ffmpeg status at the bottom of the menu. [Deno](https://deno.com), optional but recommended for YouTube (yt-dlp uses it to get every format), is suggested at startup when it's missing ("Don't suggest again" if you don't want it), and can also be installed from Advanced ("Install Deno"). Settings and binaries are stored inside that same folder (`settings.json`, `bin/`), next to the executable, not in a system directory — keep the whole folder together.

## Updates

At startup, at most once a day, the app checks whether a new version is published on GitHub. If so, it offers it with the release notes: **Update**, **Later** or **Skip this version**. Nothing is installed without your approval.

The update downloads the new version's archive, checks its SHA-256 checksum, then restarts the app to replace its files. Your settings, `bin/` (yt-dlp, ffmpeg, Deno), `archive.txt` and anything else you keep in the folder are preserved. The folder must be writable: in a protected folder (such as Program Files) or when run from source, the app just opens the new version's page.

Settings in Advanced > Application: startup check (can be turned off) and a "Check for updates" button.

## Language and theme

At the bottom of the side menu:
- **Theme**: light, dark or "Auto". Six colour palettes, picked with the swatches in the sidebar: Clay (cream and terracotta, the default), Cosmic (violet), Arcade (midnight blue and yellow), Control room (blue), Sage (green) and Rainbow. "Auto" (screen icon) follows the system theme: the Windows theme (title bar included, in the interface's colors on Windows 11), or on Linux the light/dark setting of GNOME and compatible desktops.
- **Language**: 9 languages available (French, English, Spanish, German, Italian, Portuguese, Dutch, Polish, Russian), applied without restarting. "Auto" follows the system language (Windows UI language, or the `LANGUAGE` / `LANG` variables on Linux).

## Quick start

1. Paste one or more links (one per line) in the **Download** section: Paste button, Ctrl+V anywhere on the page, or drag and drop a link from your browser. Each link shows up under the field with its thumbnail, title and duration (for a playlist: its title, number of videos and their total duration), and its own Analyze, Cut and Remove buttons.
2. Pick a preset in one click (Best, 1080p, 720p, MP3, M4A) or fine-tune in the settings. The summary under the links shows what will be applied (format, subtitles, playlist, simulation...); clicking a tag opens the matching setting.
3. Click **Download** (or Ctrl+Enter). The queue shows thumbnail (YouTube), progress, speed, time remaining and size.

In the queue: click to select (Ctrl/Shift + click for several), right-click to retry, cancel, copy the link or reorder, Delete to remove the selection, double-click to open the folder.

A link's **Analyze** button shows title, duration, thumbnail and the full list of available formats (filterable video / audio); you can manually pick a specific video format + audio format from there. On a playlist, it lists its videos with their duration.

## Cut before downloading

To keep only one part of a video (or several), click the link's scissors under the field (greyed out for a playlist or a live stream in progress): the option is optional, normal downloads don't depend on it. The same editor opens from the analysis window ("Preview and cut") and from a queue row that hasn't started yet (scissors icon).

- The editor prepares a preview, up to 720p, played right in the app. If direct playback isn't possible, it creates a local 720p preview (automatically for videos under 30 minutes).
- The timeline shows the video's thumbnails, its chapters and, on YouTube, the most replayed moments. Drag the part handles, or set start and end at the playhead with **I** and **O**; **N** adds a part, **Space** plays or pauses, **,** and **.** step frame by frame (all shortcuts: keyboard button in the editor).
- Times can also be typed (`1:30`, `01:02:03.250`...).
- Your choice: one file per part, or a single file with the parts joined. "Precise cuts" cuts exactly at the chosen times by re-encoding (slower); otherwise the cut snaps to the nearest keyframe.
- Only the parts are downloaded, with the usual format settings (ffmpeg is required). On YouTube, the app reads the video's HLS variants, split into segments, to download only what's needed.

## The sections

- **Download**: links, destination, presets, download queue.
- **Format and quality**: video/audio-only, max resolution, container (mp4/mkv/webm), codec, audio format (mp3, m4a, opus, flac...), quality, custom `-f` selector.
- **Subtitles**: official or auto-generated, languages, srt conversion, embedding.
- **Playlist and filters**: whole playlist or single video, item selection, date/size filters, duplicate-skip archive, error tolerance.
- **Files and metadata**: filename template (with subfolders), thumbnail, metadata, chapters, description, split by chapters, SponsorBlock (mark or remove embedded ads).
- **Network and accounts**: rate limit, parallel fragments (speed-up), proxy, IPv4, browser cookies (private or age-restricted videos), credentials.
- **Advanced**: partial download by time sections, concurrent downloads, binary paths, yt-dlp update, simulate mode, free-form arguments, and a live preview of the generated yt-dlp command (copyable).
- **Log**: full yt-dlp output, color-coded (errors, warnings, key steps) and filterable, for troubleshooting.

Every option is explained right under its name.

## Browser extension

The **Send to Lasso** extension adds a button to your browser: on a video's page, it sends the link to Lasso, which downloads it. It is optional.

![The extension: sending a video, then the code to check on first use](docs/extension/en.png)

**What is it for?** Some videos require you to be signed in to an account. Lasso then needs the site's cookies, which prove that you are signed in. But on Windows, Chrome, Opera, Edge, Brave and Vivaldi lock them while they are open, and recent versions of Chrome encrypt them even once closed. The extension passes them to Lasso, with your consent and without closing the browser. Firefox does not need it: Lasso reads its cookies directly (*Network & accounts* › *Use browser cookies*).

### Install

The extension is not on the Chrome Web Store: it comes with each version of Lasso and is installed by hand, only once.

1. In Lasso, open *Network & accounts* › *Install the extension...* and click *Download the extension*, then *Copy path*.
2. In the browser, open the extensions page: `chrome://extensions`, `opera://extensions`, `edge://extensions`, `brave://extensions` or `vivaldi://extensions`.
3. Turn on **developer mode**, click **Load unpacked** and choose the folder you copied (`extension`, next to the executable). Do not delete or move that folder afterwards: the browser uses it.
4. Click the Lasso icon in the browser (it may be inside the extensions menu, where you can pin it), then *Connect to Lasso*.
5. Lasso shows a code: if it matches the one in the extension, click *Allow*.

Without going through Lasso, `Lasso-extension.zip` can also be downloaded from the [Releases](../../releases) page: extract the archive, then continue from step 2. You then need to turn on *Receive videos from the extension* yourself, in *Network & accounts*.

### Use

Lasso must be open. On the video's page, click the icon, then *Download* or *Add to queue*.

- **Public video:** leave the cookies box unticked. Only the link is sent.
- **Video that requires signing in:** sign in to the site in the browser, then tick *Send the cookies from...*. The browser asks for your consent for that site. The choice is remembered for each site.

> **Cookies give access to your account.** The extension only sends them to Lasso, on your computer, and never unless the box is ticked. Only install the extension from Lasso or from this repository.

*Remove access to...*, in the extension, withdraws the consent given for a site. In Lasso, *Network & accounts* › *Forget all* removes every allowed browser.

### Update or remove

- **Update:** after updating Lasso, open *Install the extension...* again, click *Download the extension*, then the extension's reload button on the browser's extensions page.
- **Remove:** remove it from the browser's extensions page, then turn off *Receive videos from the extension* in Lasso.

### Troubleshooting

- **"Lasso is not responding":** open Lasso and check that *Receive videos from the extension* is turned on in *Network & accounts*.
- **The site still asks you to sign in:** check that the video plays in the browser, then send it again with the cookies box ticked.
- **The browser warns about a developer mode extension:** this is normal for an extension installed by hand.
- **Private browsing:** first allow the extension in private windows, on its details page.
- **"Site not supported":** the extension does not add sites. Lasso downloads from those that [yt-dlp supports](#supported-sites).

## Uninstall

Lasso installs nothing on the system: its settings, its tools (`bin` folder) and its history are kept in its own folder. To uninstall it, delete that folder.

On first launch, Lasso offers to add a shortcut to the Start menu (and so to Windows search) or, on Linux, to the applications menu, with an optional desktop shortcut. These shortcuts are managed in Settings › Advanced › Application. Before deleting the folder, turn them off, or delete them by hand.

## Code signing policy

Free code signing provided by [SignPath.io](https://about.signpath.io/), certificate by [SignPath Foundation](https://signpath.org/).

- Committers and reviewers: [Gautier Mekhelian](https://github.com/Kronys256)
- Approvers: [Gautier Mekhelian](https://github.com/Kronys256)

The Windows version is built by GitHub Actions from this repository, and each signed version is approved by hand. Only `Lasso.exe` is signed by this project: the third-party libraries bundled in the archive (Python, pywebview, WebView2) and the tools downloaded on first launch (yt-dlp, FFmpeg, Deno) are not signed by this project.

### Privacy

Lasso sends no personal data and contains no analytics or telemetry. It only connects to:

- **the sites of the videos** you ask it to analyze or download, including to show their thumbnails;
- **GitHub**, to check at most once a day whether new versions of Lasso, yt-dlp, FFmpeg and Deno exist (can be turned off: *Check for updates at startup*, *Advanced* settings page, *Application* section), to read the release notes once after an update and when you open the version history, and to download yt-dlp, FFmpeg and Deno when you ask for them or turn on their automatic updates ([GitHub's privacy statement](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement));
- **SponsorBlock** (sponsor.ajay.app), through yt-dlp, only if you turn that option on in the *Files & metadata* settings page.

Your browser's cookies are read, on your computer, only if you turn on *Use browser cookies* (*Network & accounts* page), and are only sent to the site of the video being downloaded.

**Browser extension.** When you click *Download* or *Add to queue*, and only then, the extension sends the Lasso app on your computer the page's address and, if the box is ticked, the cookies of its site. The box is unticked at first, and the browser asks for your consent for each site before its cookies are sent for the first time. Nothing is sent to Lasso's author or to any other server. Lasso keeps these cookies in memory, writes them to a temporary file for the duration of the download, then deletes that file. The extension only stores its authorization and the list of sites whose cookies you send. Lasso receives nothing while *Receive videos from the extension* is turned off.

Lasso keeps a log in `lasso.log`, next to the executable (about 4 MB at most, with `lasso.log.1`), to help understand an error afterwards. It stays on your computer: Lasso never sends it anywhere. It lists the addresses and titles of what you download, but neither your password nor your cookies, so read it before sharing it. You can delete it at any time.

## Notes

- Settings are saved in `settings.json`, next to the executable (the password is never saved).
- On a YouTube "Sign in to confirm you're not a bot" error: Network and accounts section, pick your browser under "Use browser cookies", or send the video with the browser extension.
- Any yt-dlp option not covered by the interface can be passed via "Extra arguments" (Advanced section).

## Disclaimer

This tool downloads content from third-party sites. Use it in accordance with those sites' terms of service and rights holders' rights (personal use, royalty-free content, or content you own the rights to).

## License and credits

Lasso is distributed under the MIT license (see [LICENSE](LICENSE)).

On first launch, the app downloads for its own operation:
- [yt-dlp](https://github.com/yt-dlp/yt-dlp) (Unlicense / public domain)
- [ffmpeg](https://github.com/BtbN/FFmpeg-Builds) (GPL build by BtbN)
- [Deno](https://github.com/denoland/deno) (MIT license), optional, on demand

The interface uses [pywebview](https://github.com/r0x0r/pywebview) (BSD license), the [Young Serif](https://fonts.google.com/specimen/Young+Serif) and [JetBrains Mono](https://www.jetbrains.com/lp/mono/) fonts (SIL Open Font License, bundled in `ytdlgui/web/fonts/`) [Lucide](https://lucide.dev) icon paths (ISC license) and [hls.js](https://github.com/video-dev/hls.js) (Apache 2.0 license, bundled in `ytdlgui/web/vendor/`) for the clip editor preview. Its colours come from Open Design systems: Clay, Cosmic and Lingo, Pacman and Miro, Mission Control, Radix Themes.
