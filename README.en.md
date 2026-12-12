# muse-gadget-sdk-waveshare-206-ja (English)

> **This repository only accompanies a Zenn article. It is not maintained; issues and pull requests will not be handled.**
> 日本語版は [README.md](README.md) です。

The set of changes I made to run the Muse Gadget SDK on a home-made smartwatch built around the Waveshare ESP32-S3-Touch-AMOLED-2.06.
It holds only a diff to apply to the original SDK, plus the files and tools to add, not the whole SDK.

- Article (Japanese): [ESP32-S3-Touch-AMOLED-2.06 に Meta の Muse Gadget SDK を入れ、日本語と動くアバターを出した](https://zenn.dev/maruhana/articles/smartwatch-muse-gadget-sdk) (Zenn)

- Original SDK: commit `be0773a` of [facebookincubator/muse-gadget-sdk](https://github.com/facebookincubator/muse-gadget-sdk) (Apache License 2.0)
- A personal modification, not affiliated with Meta
- The files I changed keep their original copyright and license notices. Changed lines are marked `local:` / `local patch`
- No token, Wi-Fi name or password is in the source (they go to the watch over serial and are stored in NVS)
- Development environment: ESP-IDF v6.0.3 on Windows 11 (the SDK officially targets macOS and Linux; I replaced its build script `tools/muse/board.sh` with PowerShell)

The steps below are the ones I actually ran. Anything I did not try is marked "not tried". Replace `COM4` in the commands with your watch's port.

**About the font:** this build keeps only the characters used in Japanese (kana, full-width forms and the kanji in cp932) to save PSRAM. Korean (Hangul) and kanji outside cp932 cannot be displayed. If you need them, skip the last two lines (the font step) of "2. Applying the changes" and keep the SDK's full font. The app then grows by about 0.9MB (an estimate; the app partition is 4MB). I have not tried the full font together with the avatar features; PSRAM may run short.

## What you need

- Board: Waveshare ESP32-S3-Touch-AMOLED-2.06 (32MB flash, checked with `esptool flash-id`)
- A USB-C cable that carries data
- microSD (for the screen that lets you read back earlier replies; chat works without it). I used a card that was already formatted as FAT. The firmware never formats the card. I did not test a size limit
- A Muse account and the Muse app on your phone. In the app, turn on **Allow community devices** under **Settings > Devices > Developer mode** (from the SDK's `esp32/README.md`)
- **SDK token**: issue one at [gadgets.muse.ai](https://gadgets.muse.ai/settings/sdk-tokens) under **Account > SDK tokens** (it worked from a Japanese account). Do not publish the token. Read the [Gadget SDK Terms](https://gadgets.muse.ai/sdk-terms) before you use it
- PC: Windows 11
  - [ESP-IDF v6.0.3](https://docs.espressif.com/projects/esp-idf/en/v6.0.3/esp32s3/get-started/windows-setup.html). I got v6.0.3 and ran `idf_tools.py install --targets=esp32s3` and `idf_tools.py install-python-env` in PowerShell (from Git Bash they stop at the MSys check)
  - Python 3.12 (I used 3.12.10) and `pip install numpy scipy pyserial` (my versions: numpy 2.3.5, scipy 1.17.1, pyserial 3.5)
  - ffmpeg (I used 8.1.1; put it on PATH)

## 1. Back up the original firmware (before flashing)

Flashing erases the original firmware, so back up the whole 32MB first. Run the first two lines of "2. Applying the changes" (the two `git clone`s), then run this in their parent folder:

```
powershell -ExecutionPolicy Bypass -File muse-gadget-sdk-waveshare-206-ja\tools\backup32.ps1 -Idf <esp-idf-v6.0.3 folder> -Tools <IDF_TOOLS_PATH> -Port COM4 -OutDir <backup folder>
```

- It reads 1MB at a time, 32 times, joins them into `full_32MB.bin` and prints its SHA256.
- The lower 16MB is read with `--no-stub` (more stable over USB-Serial/JTAG); the upper 16MB with the stub. `--no-stub` (the ROM loader) cannot address above 16MB and failed there.
- Each 1MB takes about 5 seconds. If it stops, run the same command again and it resumes.

## 2. Applying the changes

Clone the original SDK and this repository side by side, then apply on the SDK side (Windows Command Prompt):

```
git clone https://github.com/facebookincubator/muse-gadget-sdk.git
git clone https://github.com/TakeMaruSun/muse-gadget-sdk-waveshare-206-ja.git
cd muse-gadget-sdk
git checkout be0773a
git apply ..\muse-gadget-sdk-waveshare-206-ja\sdk\muse-sdk-local.diff
copy ..\muse-gadget-sdk-waveshare-206-ja\sdk\muse_sd_history.c esp32\components\muse\
copy ..\muse-gadget-sdk-waveshare-206-ja\sdk\muse_sd_history.h esp32\components\muse\
python -I -X utf8 ..\muse-gadget-sdk-waveshare-206-ja\tools\subset_cjk.py esp32\components\muse\fonts\muse_font_cjk_16.c muse_font_cjk_16_ja.c
copy /Y muse_font_cjk_16_ja.c esp32\components\muse\fonts\muse_font_cjk_16.c
```

## 3. Build

Run in PowerShell, with ESP-IDF v6.0.3 installed:

```
powershell -ExecutionPolicy Bypass -File ..\muse-gadget-sdk-waveshare-206-ja\tools\muse_build206.ps1 -Idf <esp-idf-v6.0.3 folder> -Tools <IDF_TOOLS_PATH> -Sdk <full path of muse-gadget-sdk\esp32> -Overlay <full path of ..\muse-gadget-sdk-waveshare-206-ja\tools\sdkconfig.muse-cjk>
```

- The output goes to `esp32\build-muse-waveshare-s3-206-cjk\`.
- During the build it downloads components from the ESP-IDF component registry and libwebp from GitHub (stay online).
- **Keep the SDK in a shallow folder.** In a deep folder (a path of about 150 characters) the build stopped while preparing libwebp with `manifest 'build.ninja' still dirty after 100 tries`. It worked after I moved it under `C:\Users\<name>\deps\`.
- The token is not built into the firmware.

## 4. Flash

In a PowerShell with the ESP-IDF environment loaded, from the SDK's `esp32` folder (same addresses as `flasher_args.json`):

```
$env:IDF_TOOLS_PATH = "<IDF_TOOLS_PATH>"; . <esp-idf-v6.0.3 folder>\export.ps1
$B = "build-muse-waveshare-s3-206-cjk"
python -m esptool --chip esp32s3 -p COM4 -b 460800 --before default-reset --after no-reset write-flash --flash-mode dio --flash-freq 80m --flash-size keep 0x0 $B\bootloader\bootloader.bin 0x10000 $B\partition_table\partition-table.bin 0x1d000 $B\ota_data_initial.bin 0x20000 $B\muse-gadget.bin
```

- All four should report `Hash of data verified.` In my case the watch restarted by itself after flashing and the Muse firmware came up.
- After the first time, rewriting just the app is enough: `python -m esptool --chip esp32s3 -p COM4 -b 460800 write-flash 0x20000 $B\muse-gadget.bin`
- I did not erase the flash (no erase-flash).
- If it cannot be flashed (for example the port does not appear), use the usual ESP32-S3 way: hold BOOT and press RESET. My watch did not need this (not tried).

## 5. Set the token

With USB still connected, send the line `>sdk_token=mgst_…` to the watch's serial console. The watch stores the token in NVS, answers `@sdk_token ok` and restarts (from the SDK's `esp32/README.md`).

I used a script that sends the token without showing it on screen:

```
python -I -X utf8 ..\muse-gadget-sdk-waveshare-206-ja\tools\set_token.py COM4
```

(Run from the SDK folder `muse-gadget-sdk`.)

- Paste the token and press Enter. It is not shown and not saved to any file.
- Only the watch's reply (the `@sdk_token …` line) is printed. The prompt is in Japanese; it asks you to paste the token that starts with `mgst_`.

## 6. Pairing and Wi-Fi

1. In the Muse app, add the watch (`MuseGadget-XXXXXX`) under **Settings > Devices > Add Device** (the **+** at the top right). Follow the watch's on-screen prompt and press BOOT when it asks you to confirm (the procedure in the SDK's `esp32/README.md`; it worked for me).
2. The watch showed "Set up Muse first" and no reply came back. The watch's log said `setup=advertising wifi=down`.
3. After I set up Wi-Fi and chose the Wi-Fi again from the Muse app, replies started to come back. The log then said `setup=done wifi=up ws=up`. I have no record of which screen I entered the Wi-Fi on. The SDK's documentation puts it under **Settings → Wi-Fi** on the watch.
4. To talk, hold BOOT while you speak, then release (at least 0.25 seconds).

Pairing and Wi-Fi survived rewriting the app.

## 7. Use your own avatar

- Create your avatar in the Muse app first.
- In the watch's Settings, set the avatar source to **My Muse**; your avatar's still image (WebP) arrives and is shown (from the SDK's `esp32/docs/avatar-sources.md`; I have no record of the exact screens). With this firmware, once a still has been shown it is not fetched again.
- Before you choose, the default character is the pixel-art one the SDK draws.

## 8. Add the moving avatar (video)

With the watch connected over USB and paired, run from the SDK folder (`muse-gadget-sdk`).
First set the environment variable `MUSE_SDK_ESP32` to the SDK's `esp32` folder (`pack_black.py` and `install_pack.py` use the SDK's `avatar_clips.py`). In Command Prompt:

```
set MUSE_SDK_ESP32=<full path of muse-gadget-sdk's esp32>
```

I used the crystal-ball clip (`making_something`) for idle, and the PC-work clip (`working`) for after you speak. The SDK plays only three kinds, `idle`, `waking` and `working`, so the crystal ball goes in under the name `idle`.

```
python -X utf8 esp32\tools\muse\avatar_clips.py export --port COM4 --directory clips --clips idle working
python -X utf8 esp32\tools\muse\avatar_clips.py export --port COM4 --directory clips_ball --clips making_something
mkdir clips\black
python -I -X utf8 ..\muse-gadget-sdk-waveshare-206-ja\tools\blackbg.py clips_ball\making_something.mp4 clips\black\idle.mp4 232
python -I -X utf8 ..\muse-gadget-sdk-waveshare-206-ja\tools\blackbg.py clips\working.mp4 clips\black\working.mp4 232
python -X utf8 ..\muse-gadget-sdk-waveshare-206-ja\tools\pack_black.py clips pack.mav 192 12
python -X utf8 ..\muse-gadget-sdk-waveshare-206-ja\tools\install_pack.py COM4 pack.mav
```

- `export` writes out your current avatar's clips through the watch. The SDK's default is `idle`, `waking` and `working`. My Muse had no `waking`.
- `pack_black.py` takes, for each kind listed in `clips\manifest.json` (here `idle` and `working`), `clips\black\<kind>.mp4` and builds a pack.
- The `232` for `blackbg.py` is the brightness threshold for "white" (232 is also the default).
- While idle, the firmware switches randomly between the crystal ball and the PC work (the `muse_avatar_motion.c` part of the diff).
- I actually exported into two folders (`idle working`, and `making_something`) and built the crystal-ball pack afterwards by copying `manifest.json`. The commands above combine those steps into one sequence; I have not run them end to end in this exact order.

> **Two SDK checks are relaxed.** (1) An installed motion pack is checked against its own source, not against the current avatar's source (so the installed clips keep playing after the avatar changes; the length, CRC and paired-VM checks remain). (2) Once the character's still image has been shown, it is not fetched again from Muse. Please accept these two points before you use this as is.

## Notes on the detailed avatar (your own Muse avatar on the watch)

These notes are for anyone who wants their own detailed Muse avatar on the watch instead of the default character. Everything here is either from the SDK's documentation (`esp32/docs/avatar-sources.md`, `avatar-validation-s3-206.md`, the Kconfig help) or measured on my watch.

**Two avatar sources.** The firmware has two:

- **Built-in** (the default): the pixel-art character the firmware draws itself.
- **My Muse** (experimental): your own avatar from the paired Muse. Build option `CONFIG_MUSE_AVATAR_SYNC`. The watch fetches your avatar's still image over Wi-Fi (it asks for the 512px WebP copy and decodes it to 466px). Needs PSRAM. libwebp v1.6.0 is downloaded at build time (pinned by SHA-256). You switch sources in the watch's Settings, without a restart.

**Moving clips are a separate option.** `CONFIG_MUSE_AVATAR_ANIMATIONS` (experimental, off by default, needs `CONFIG_MUSE_AVATAR_SYNC`, ESP32-S3 / S31 / P4). The watch does **not** download the clips by itself:

1. The PC exports your avatar's MP4 clips **through the watch over USB** (`avatar_clips.py export`).
2. The PC converts them into an H.264 "pack" (`avatar_clips.py convert`, or `pack_black.py` here).
3. The PC installs the pack on the watch over USB (`avatar_clips.py install`, or `install_pack.py` here).

Limits from the SDK: at most 240px, 6 clips, 240 frames per clip, 1MiB per pack. The watch plays only `idle`, `waking` (at boot) and `working` (during a voice call). Other clips on the phone side, such as `making_something` (the crystal ball), are played only if you put them in under one of those names, as in step 8. It is a video loop, not a face or mouth rig: no lip sync.

**The settings I used** (`tools/sdkconfig.muse-cjk`):

```
CONFIG_MUSE_CJK_FONT=y
CONFIG_MUSE_LATEST_REPLY=y
CONFIG_MUSE_AVATAR_SYNC=y
# CONFIG_MUSE_AVATAR_WHITE_MATTE is not set
CONFIG_MUSE_AVATAR_ANIMATIONS=y
CONFIG_LV_USE_SNAPSHOT=y
```

**Memory is the hard part on this board.** The board has 8MB of PSRAM, and the app itself runs from PSRAM (code and constants, about 2.87MB). What I measured (`psram=` in the heartbeat log):

| State | Free PSRAM |
|---|---:|
| Full CJK font + read-back screen, no avatar features | 1,963KB |
| Japanese-only font, no avatar features | 2,885KB |
| + avatar still (`AVATAR_SYNC`) with the white matte | 2,731KB |
| + clips (`AVATAR_ANIMATIONS`), 240px / 16fps pack installed | 1,456KB |
| White matte off + audio buffer 128KB, 192px / 12fps clips playing | 1,964KB |

(Values while connected to Wi-Fi and Muse. The last row is while a clip is playing, so the decoder's memory is already taken.)

- Every time playback (re)starts, the SDK checks that at least **1MB + 768KB** of PSRAM is free; if not, the clip silently stops. With 1,456KB free, my clips played once and stopped after the first exchange.
- The cause was `CONFIG_MUSE_AVATAR_WHITE_MATTE`, which cuts the white background out of the still and keeps the matted copy (about 1.09MB, per the SDK's documentation). Turning it off made the clips start again after each exchange.
- With the matte off, the clips' white background shows as a square. `tools/blackbg.py` turns it black on the PC before packing.
- Two more savings: the Japanese-only font (about 0.9MB more free PSRAM, done before the avatar work) and the incoming audio buffer 512KB → 128KB (`muse_chat_session.cpp`; Muse replies to gadgets as text).
- Decoding speed: at 240px and 16fps one frame took about 40–100ms, so frames were skipped. I switched to 192px and 12fps for smoother playback (I did not record timings at 192px).

**The daily avatar change.** Muse changes the avatar every day. The SDK binds a pack to the still it was made for, so the next day the installed pack reports as stale and the watch falls back to the new still. The diff relaxes this: the pack is checked against its own source, and a still, once shown, is not fetched again (see the note in step 8). Without this change you would have to export, convert and install again every day.

**The order I did it in:** Built-in character worked as is → `CONFIG_MUSE_AVATAR_SYNC` (+ white matte): the still showed → `CONFIG_MUSE_AVATAR_ANIMATIONS` with 240px clips: played once, then stopped → white matte off: kept playing (white square) → `blackbg.py` → audio buffer 512KB → 128KB → 192px / 12fps → kept the pack and the still across daily changes.

On another board the numbers will differ. Check the free PSRAM in the heartbeat log (`psram=`) before and after each step.

## 9. Restore the original firmware

Write the 32MB backup back from address 0. It also writes above 16MB, so do not add `--no-stub`.

```
python -m esptool --chip esp32s3 -p COM4 write-flash 0 <backup folder>\full_32MB.bin
```

- **I have not tried this restore yet** (my watch still runs the Muse firmware).
- The token, pairing and Wi-Fi live in NVS. I have not tried erasing them either. The SDK's documentation says that to pair again, "hold the button for 5 seconds, then pair it in the Muse app".

## 10. What was checked

- Combination checked: SDK commit `be0773a`, ESP-IDF v6.0.3, Windows 11, Python 3.12, ffmpeg 8.1.1
- "2. Applying the changes" and "3. Build" were checked on a clean `be0773a` with only the files in this repository, up to a successful build (see "Build check" below).
- "4. Flash" onwards are steps I ran once on my own watch. Not tried on any other unit.

## Files (lines)

| File | Lines | Purpose |
|---|---:|---|
| `sdk/muse-sdk-local.diff` | 532 | Diff to the SDK (the 9 files in the table below; the font is excluded) |
| `sdk/muse_sd_history.c` | 190 | New. Saves each reply to microSD so the read-back screen can page back through them |
| `sdk/muse_sd_history.h` | 30 | New. Header for the above |
| `tools/sdkconfig.muse-cjk` | 7 | Build settings overlay (Japanese glyphs, read-back screen, avatar still and motion, screen capture; white matte off) |
| `tools/muse_build206.ps1` | 30 | Windows build (same settings chain as board.sh, plus the overlay above) |
| `tools/backup32.ps1` | 34 | Backs up the whole 32MB flash before flashing |
| `tools/set_token.py` | 39 | Sends the SDK token to the watch without showing it |
| `tools/subset_cjk.py` | 121 | Cuts the CJK font down to the characters used in Japanese |
| `tools/blackbg.py` | 53 | Turns the white background of avatar clips black (PC side) |
| `tools/pack_black.py` | 28 | Builds the pack for the watch from the black-background clips (PC side) |
| `tools/install_pack.py` | 43 | Installs the pack on the watch (also a pack made for a different avatar; pairs with the firmware change) |
| Total | 1,107 | |

`LICENSE` is the full text of the Apache License 2.0 (same as the original SDK). Some comments and messages in the Python tools are in Japanese.

### What the diff changes (`muse-sdk-local.diff`)

| SDK file | Purpose |
|---|---|
| `components/muse/CMakeLists.txt` | Adds `muse_sd_history.c` to the build |
| `components/muse/Kconfig` | Lets the read-back screen (MUSE_LATEST_REPLY) be selected on the 2.06 too |
| `components/muse/boards/board_waveshare_s3_206.c` | Tells the UI the screen's corner radius (56px) |
| `components/muse/muse_ui.c` | Shows a clock line (date and time) at the top; sets the time once by SNTP after Wi-Fi connects. Calculates where reply text sits inside the rounded corners (`corner_room`, `fits_across`, `reply_bottom`; on the real watch, text is still cut off at the lower left and right corners) |
| `components/muse/muse_latest_reply.c` | Lets the read-back screen page back to earlier replies saved on SD |
| `components/muse/muse_review.c` | Also saves each received reply to SD |
| `components/muse/muse_chat_session.cpp` | Shrinks the incoming audio buffer from 512KB to 128KB (replies come as text; read-aloud is not used) |
| `components/muse/muse_avatar_motion.c` | Keeps using the installed clips after the avatar changes / while idle, switches randomly between the crystal-ball and PC-work clips |
| `main/avatar_sync.c` | A still, once shown, is not fetched again / the motion pack is kept when the saved data is cleared / console commands to go back to the previous still (`avatar.still`, `avatar.still.older`) |

The motion clips that stopped after one exchange were fixed by a setting, not code: `sdkconfig.muse-cjk` turns off `CONFIG_MUSE_AVATAR_WHITE_MATTE`, which frees about 1.09MB of PSRAM used for the matted still, so the free-memory check when playback starts (1MB + 768KB) passes.

## Font (`muse_font_cjk_16.c` is not included)

From the SDK's `components/muse/fonts/muse_font_cjk_16.c` (GNU Unifont 16px, 1bpp, converted with lv_font_conv; 33,024 characters: CJK symbols and kana, CJK unified ideographs, full-width forms and Hangul), `subset_cjk.py` keeps only these (7,178 characters):

- Kept: U+3000–30FF (symbols, kana), U+FF00–FFEF (full-width), kanji representable in cp932 (JIS X 0208 levels 1 and 2 plus the NEC/IBM extensions)
- Dropped: Hangul (U+1100–11FF, 3130–318F, AC00–D7AF) and kanji not in cp932

```
python -I -X utf8 subset_cjk.py <SDK's muse_font_cjk_16.c> <output .c>
```

The original font's conversion settings (at the top of the SDK's file):
`lv_font_conv --font unifont.otf --size 16 --bpp 1 --format lvgl --lv-font-name muse_font_cjk_16 --no-compress -r 0x3000-0x30FF -r 0x4E00-0x9FFF -r 0xFF00-0xFFEF -r 0x1100-0x11FF -r 0x3130-0x318F -r 0xAC00-0xD7AF`

## Build check

I checked out a clean `be0773a` and ran "2. Applying the changes" and "3. Build" with only the files in this repository.

- The build passed (rc 0). `muse-gadget.bin` is 2,953,216 bytes, the same size as the build I flashed to my watch. Every setting line in `sdkconfig` also matched my build
- 180 warnings, all deprecation notices for old LVGL functions (such as `lv_obj_add_flag`); my build shows the same number
- The generated font matched mine except for one comment line
- Flashing and the later steps (4–9) were not run with this build
