# muse-gadget-sdk-waveshare-206-ja

> **Zenn の記事のための置き場です。メンテナンスはしません。Issue と Pull Request には対応しません。**
> This repository only accompanies a Zenn article. It is not maintained; issues and pull requests will not be handled. English: [README.en.md](README.en.md)

自作スマートウォッチ（Waveshare ESP32-S3-Touch-AMOLED-2.06）で Muse Gadget SDK を動かすために加えた変更の一式です。
SDK 全体ではなく、元の SDK に当てる差分と、足すファイル・道具だけを置いています。

- 記事：[ESP32-S3-Touch-AMOLED-2.06 に Meta の Muse Gadget SDK を入れ、日本語と動くアバターを出した](https://zenn.dev/maruhana/articles/smartwatch-muse-gadget-sdk)（Zenn）

- 元の SDK：[facebookincubator/muse-gadget-sdk](https://github.com/facebookincubator/muse-gadget-sdk) の commit `be0773a`（Apache License 2.0）
- Meta とは関係のない、個人の改変です
- 手を入れたファイルは、元の著作権表示とライセンス表示を残しています。変えた行には `local:` / `local patch` の印があります
- トークン・Wi-Fi の名前とパスワードはソースに入っていません（腕時計にシリアルで入れ、NVS に保存します）
- 開発環境：ESP-IDF v6.0.3・Windows 11（SDK の公式の対象は macOS と Linux。ビルドの台本 `tools/muse/board.sh` を PowerShell に置き換えました）

以下の手順は、作者が実際に流したものです。試していない所は「試していない」と書いています。コマンドの `COM4` は、自分の腕時計のポートに置き換えてください。

## 用意するもの

- 基板：Waveshare ESP32-S3-Touch-AMOLED-2.06（flash は 32MB。`esptool flash-id` で確かめた）
- データが通る USB-C のケーブル
- microSD（返事を残す読み返し画面に使う。無くても会話はできる）。作者は FAT でフォーマット済みのカードをそのまま使った。ファームはカードをフォーマットしない。容量の上限は試していない
- Muse のアカウントと、スマホの Muse アプリ。アプリの **Settings > Devices > Developer mode** で **Allow community devices** をオンにする（元の SDK の `esp32/README.md`）
- **SDK トークン**：[gadgets.muse.ai](https://gadgets.muse.ai/settings/sdk-tokens) の **Account > SDK tokens** で発行する（日本のアカウントで発行できた）。トークンは公開しない。使う前に [Gadget SDK Terms](https://gadgets.muse.ai/sdk-terms) を読む
- PC：Windows 11
  - [ESP-IDF v6.0.3](https://docs.espressif.com/projects/esp-idf/en/v6.0.3/esp32s3/get-started/windows-setup.html)。作者は v6.0.3 を取得して、`idf_tools.py install --targets=esp32s3` と `idf_tools.py install-python-env` を PowerShell で流した（Git Bash から流すと MSys の検査で止まる）
  - Python 3.12（作者は 3.12.10）と、部品 `pip install numpy scipy pyserial`（作者の版：numpy 2.3.5・scipy 1.17.1・pyserial 3.5）
  - ffmpeg（作者は 8.1.1。PATH に入れておく）

## 1. 元のファームを吸い出す（書き込む前に）

書き込むと元のファームは消えます。先に 32MB 全体を吸い出します。「2. 当て方」の最初の 2 行（`git clone` の 2 つ）を先に流し、その親のフォルダで次を流します。

```
powershell -ExecutionPolicy Bypass -File muse-gadget-sdk-waveshare-206-ja\tools\backup32.ps1 -Idf <esp-idf-v6.0.3 のフォルダ> -Tools <IDF_TOOLS_PATH> -Port COM4 -OutDir <吸い出しを置くフォルダ>
```

- 1MB ずつ 32 回読んで、`full_32MB.bin` につなぎ、SHA256 を出します。
- 前半 16MB は `--no-stub` で読みます（USB-Serial/JTAG ではこの方が安定した）。後半 16MB は stub で読みます。`--no-stub`（ROM の読み出し）は 16MB より上の番地を扱えず、失敗しました。
- 1MB に約 5 秒かかります。途中で止まったら、同じコマンドをもう一度流すと続きから読みます。

## 2. 当て方

元の SDK とこのリポジトリを並べて取り、SDK の側で当てます（Windows のコマンドプロンプトの例）。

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

## 3. ビルド

PowerShell で流します。ESP-IDF v6.0.3 を入れておいてください。

```
powershell -ExecutionPolicy Bypass -File ..\muse-gadget-sdk-waveshare-206-ja\tools\muse_build206.ps1 -Idf <esp-idf-v6.0.3 のフォルダ> -Tools <IDF_TOOLS_PATH> -Sdk <muse-gadget-sdk\esp32 のフルパス> -Overlay <..\muse-gadget-sdk-waveshare-206-ja\tools\sdkconfig.muse-cjk のフルパス>
```

- 出力は `esp32\build-muse-waveshare-s3-206-cjk\` に出ます。
- ビルドの途中で、ESP-IDF の部品置き場の部品と、libwebp（GitHub）を取ってきます（ネットにつないでおく）。
- **SDK は浅いフォルダに置いてください。** 深いフォルダ（パスが 150 字ほど）に置いたら、libwebp の準備の段で `manifest 'build.ninja' still dirty after 100 tries` が出て止まりました。`C:\Users\<名前>\deps\` の下に置き直したら通りました。
- トークンはファームに埋め込みません。

## 4. 書き込む

ESP-IDF の環境を読み込んだ PowerShell で、SDK の `esp32` フォルダから流します（`flasher_args.json` と同じ番地です）。

```
$env:IDF_TOOLS_PATH = "<IDF_TOOLS_PATH>"; . <esp-idf-v6.0.3 のフォルダ>\export.ps1
$B = "build-muse-waveshare-s3-206-cjk"
python -m esptool --chip esp32s3 -p COM4 -b 460800 --before default-reset --after no-reset write-flash --flash-mode dio --flash-freq 80m --flash-size keep 0x0 $B\bootloader\bootloader.bin 0x10000 $B\partition_table\partition-table.bin 0x1d000 $B\ota_data_initial.bin 0x20000 $B\muse-gadget.bin
```

- 4 つとも `Hash of data verified.` が出れば書けています。作者の回では、書き込みのあと腕時計が自分で再起動し、Muse のファームが立ち上がりました。
- 2 回目からは、アプリだけを書き換えれば足ります：`python -m esptool --chip esp32s3 -p COM4 -b 460800 write-flash 0x20000 $B\muse-gadget.bin`
- 消去（erase-flash）はしていません。
- 書き込めないとき（ポートが見えないなど）は、BOOT を押したまま RESET を押す、ESP32-S3 の普通のやり方で入れます。作者の腕時計では、この手順は要りませんでした（試していない）。

## 5. トークンを入れる

USB でつないだまま、`>sdk_token=mgst_…` の 1 行を腕時計のシリアルに送ります。腕時計はトークンを NVS に保存し、`@sdk_token ok` と返して再起動します（元の SDK の `esp32/README.md`）。

作者は、画面にトークンを出さずに送る台本を使いました。

```
python -I -X utf8 ..\muse-gadget-sdk-waveshare-206-ja\tools\set_token.py COM4
```

（SDK のフォルダ `muse-gadget-sdk` から流す形です。）

- トークンを貼り付けて Enter を押します。画面には出ず、ファイルにも残しません。
- 腕時計の返事（`@sdk_token …` の行）だけが表示されます。

## 6. ペアリングと Wi-Fi

1. スマホの Muse アプリの **Settings > Devices > Add Device**（右上の **+**）で、腕時計（`MuseGadget-XXXXXX`）を足します。腕時計の画面の案内に従い、確認を求められたら BOOT を押します（元の SDK の `esp32/README.md` の手順。作者はこれでつながりました）。
2. 腕時計に「Set up Muse first」と出て、答えが返ってきませんでした。腕時計のログは `setup=advertising wifi=down` でした。
3. Wi-Fi を設定し、Muse アプリから Wi-Fi を選び直したら、答えが返るようになりました。ログは `setup=done wifi=up ws=up` です。どの画面で Wi-Fi を入れたかは、記録が残っていません。元の SDK の資料では、腕時計の **Settings → Wi-Fi** です。
4. 話すときは、BOOT を押したまま話して、離します（0.25 秒以上）。

ペアリングと Wi-Fi は、アプリを書き換えても残りました。

## 7. アバターを自分のものにする

- Muse アプリで自分のアバターを作っておきます。
- 腕時計の Settings で、アバターの取り元を **My Muse** にすると、アバターの静止画（WebP）が届いて表示されます（元の SDK の `esp32/docs/avatar-sources.md`。画面の細かい道筋は記録が残っていません）。このファームでは、一度表示した静止画は、そのあと取り直しません。
- 既定（選ぶ前）のキャラは、SDK が描くドット絵です。

## 8. 動くアバター（動画）を入れる

腕時計を USB でつなぎ、ペアリングが済んだ状態で、SDK のフォルダ（`muse-gadget-sdk`）から流します。
先に、環境変数 `MUSE_SDK_ESP32` に SDK の `esp32` フォルダを入れておきます（`pack_black.py` と `install_pack.py` が SDK の `avatar_clips.py` を使うため）。コマンドプロンプトでは次のとおりです。

```
set MUSE_SDK_ESP32=<muse-gadget-sdk の esp32 のフルパス>
```

作者は、待機を水晶玉の動き（`making_something`）に、話したあとを PC 作業の動き（`working`）にしました。SDK が再生するのは `idle`・`waking`・`working` の 3 種類だけなので、水晶玉は `idle` の名前で入れます。

```
python -X utf8 esp32\tools\muse\avatar_clips.py export --port COM4 --directory clips --clips idle working
python -X utf8 esp32\tools\muse\avatar_clips.py export --port COM4 --directory clips_ball --clips making_something
mkdir clips\black
python -I -X utf8 ..\muse-gadget-sdk-waveshare-206-ja\tools\blackbg.py clips_ball\making_something.mp4 clips\black\idle.mp4 232
python -I -X utf8 ..\muse-gadget-sdk-waveshare-206-ja\tools\blackbg.py clips\working.mp4 clips\black\working.mp4 232
python -X utf8 ..\muse-gadget-sdk-waveshare-206-ja\tools\pack_black.py clips pack.mav 192 12
python -X utf8 ..\muse-gadget-sdk-waveshare-206-ja\tools\install_pack.py COM4 pack.mav
```

- `export` は、いまのアバターの動画を腕時計を通して書き出します。SDK の既定は `idle`・`waking`・`working` です。作者の Muse には `waking` がありませんでした。
- `pack_black.py` は、`clips\manifest.json` に載っている種類（ここでは `idle` と `working`）について、`clips\black\<種類>.mp4` を拾ってパックにします。
- `blackbg.py` の `232` は、白とみなす明るさのしきい値です（既定も 232）。
- 待機中は、ファームが水晶玉と PC 作業をランダムに切り替えます（差分の `muse_avatar_motion.c`）。
- 作者は、書き出しを 2 つのフォルダに分けて流しました（`idle working` と `making_something`）。水晶玉を待機にしたパックは、そのあと `manifest.json` を写して作りました。上のコマンドの並びは、それを 1 本にまとめたものです。この並びのまま通しで流したことはありません。

> **SDK の照合を 2 つゆるめています。** ①入れた動画のパックを、いまのアバターの source と照らさず、パック自身の source で確かめます（アバターが替わっても、入れた動画を使い続けるため。長さ・CRC・ペアの VM との照合は残しています）。②キャラの静止画は、一度表示できたら Muse から取り直しません。そのまま使う前に、この 2 点を承知してください。

## アバターの詳細版（Muse の自分のアバターを腕時計に出す）について

既定のキャラの代わりに、Muse の自分のアバターを腕時計に出したい人のためのメモです。SDK の資料（`esp32/docs/avatar-sources.md`・`avatar-validation-s3-206.md`・Kconfig の説明）か、作者の腕時計で測った値だけを書いています。

**アバターの取り元は 2 つあります。**

- **Built-in**（既定）：ファームが自分で描くドット絵のキャラ。
- **My Muse**（試験的）：ペアの Muse の、自分のアバター。設定は `CONFIG_MUSE_AVATAR_SYNC`。腕時計が Wi-Fi でアバターの静止画を取ってきます（512px の WebP の写しを頼み、466px に描く）。PSRAM が要ります。ビルドのときに libwebp v1.6.0 を取ってきます（SHA-256 で固定）。腕時計の Settings で切り替えられ、再起動は要りません。

**動画は別の設定です。** `CONFIG_MUSE_AVATAR_ANIMATIONS`（試験的・既定はオフ・`CONFIG_MUSE_AVATAR_SYNC` が前提・ESP32-S3 / S31 / P4）。腕時計は、動画を自分では取ってきません。

1. PC が、**腕時計を通して USB で**、アバターの MP4 の動画を書き出す（`avatar_clips.py export`）。
2. PC が、H.264 の「パック」に変換する（`avatar_clips.py convert`、ここでは `pack_black.py`）。
3. PC が、USB でパックを腕時計に入れる（`avatar_clips.py install`、ここでは `install_pack.py`）。

SDK の上限は、240px まで・6 本まで・1 本 240 コマまで・パック全体で 1MiB までです。腕時計が再生するのは `idle`・`waking`（起動時）・`working`（会話中）だけです。スマホ側にあるほかの動画（水晶玉の `making_something` など）は、8 章のようにこの名前で入れたときだけ再生されます。動画を繰り返すだけで、顔や口の仕組みはありません（口の動きは合いません）。

**使った設定**（`tools/sdkconfig.muse-cjk`）：

```
CONFIG_MUSE_CJK_FONT=y
CONFIG_MUSE_LATEST_REPLY=y
CONFIG_MUSE_AVATAR_SYNC=y
# CONFIG_MUSE_AVATAR_WHITE_MATTE is not set
CONFIG_MUSE_AVATAR_ANIMATIONS=y
CONFIG_LV_USE_SNAPSHOT=y
```

**この基板で難しいのはメモリです。** PSRAM は 8MB で、アプリ自体も PSRAM から動きます（コードと定数で約 2.87MB）。測った値（heartbeat のログの `psram=`）：

| 状態 | PSRAM の空き |
|---|---:|
| 日本語フォントは全部＋読み返し画面・アバターの機能なし | 1,963KB |
| 日本語だけのフォント・アバターの機能なし | 2,885KB |
| ＋静止画（`AVATAR_SYNC`）と白抜き | 2,731KB |
| ＋動画（`AVATAR_ANIMATIONS`）・240px・16fps のパックを入れた | 1,456KB |
| 白抜きを切り＋音声バッファ 128KB・192px・12fps の動画を再生中 | 1,964KB |

（どれも Wi-Fi と Muse につながった状態の値。最後の行は動画の再生中なので、解読に使う分がすでに引かれています。）

- SDK は、再生を始める（始め直す）たびに、PSRAM が **1MB＋768KB** 以上空いているかを確かめます。足りないと、黙って止まります。空き 1,456KB では、動画は 1 回の会話のあとに止まりました。
- 原因は `CONFIG_MUSE_AVATAR_WHITE_MATTE` でした。静止画の白い背景を抜いた写しを持ち続けます（SDK の資料で約 1.09MB）。切ったら、会話のあとも動画が動き出しました。
- 白抜きを切ると、動画の白い背景が四角く見えます。`tools/blackbg.py` で、パックにする前に PC で黒にします。
- ほかに 2 つ削りました。日本語だけのフォント（PSRAM の空きが約 0.9MB 増えた。アバターより前に済ませた）と、音声の受け取りバッファ 512KB → 128KB（`muse_chat_session.cpp`。Muse はガジェットへの返事を文字で送る）です。
- 解読の速さ：240px・16fps では 1 コマに約 40〜100ms かかり、コマが飛びました。なめらかさのため 192px・12fps にしました（192px での時間は記録していません）。

**アバターの日替わり。** Muse のアバターは毎日替わります。SDK はパックを作ったときの静止画に結びつけるので、翌日には入れたパックが古い扱いになり、新しい静止画に戻ります。差分ではこれをゆるめています。パックはパック自身の source で確かめ、静止画は一度出たら取り直しません（8 章の注記）。この変更が無いと、毎日、書き出し・変換・入れ直しが要ります。

**作者が進めた順：** Built-in のキャラはそのまま動いた → `CONFIG_MUSE_AVATAR_SYNC`（＋白抜き）：静止画が出た → `CONFIG_MUSE_AVATAR_ANIMATIONS` と 240px の動画：1 回で止まった → 白抜きを切った：動き続けた（白い四角が出た）→ `blackbg.py` → 音声バッファ 512KB → 128KB → 192px・12fps → 日替わりでもパックと静止画を残す。

ほかの基板では数字が変わります。手順ごとに、heartbeat のログの `psram=` で空きを確かめてください。

## 9. 元に戻す

吸い出した 32MB を、先頭から書き戻します。16MB より上も書くので、`--no-stub` は付けません。

```
python -m esptool --chip esp32s3 -p COM4 write-flash 0 <吸い出しのフォルダ>\full_32MB.bin
```

- **この書き戻しは、まだ試していません**（作者の腕時計は、いまも Muse のファームで動いています）。
- トークン・ペアリング・Wi-Fi は NVS に入っています。消す手順も試していません。元の SDK の資料には、ペアリングし直すときは「ボタンを 5 秒押して、アプリでペアリングし直す」とあります。

## 10. 確かめた範囲

- 確かめた組み合わせ：SDK の commit `be0773a`・ESP-IDF v6.0.3・Windows 11・Python 3.12・ffmpeg 8.1.1
- 「2. 当て方」と「3. ビルド」は、まっさらな `be0773a` に、このリポジトリのファイルだけで当てて、ビルドが通るところまで確かめました（下の「ビルドの確かめ」）。
- 「4. 書き込む」以降は、作者の腕時計で一度だけ流した手順です。別の個体では試していません。

## ファイル（行数）

| ファイル | 行数 | 何のための変更か |
|---|---:|---|
| `sdk/muse-sdk-local.diff` | 532 | SDK への差分（下の表の 9 ファイル分。フォントは除く） |
| `sdk/muse_sd_history.c` | 190 | 新規。受け取った返事を microSD に書き残し、読み返し画面でさかのぼれるようにする |
| `sdk/muse_sd_history.h` | 30 | 新規。上の見出し |
| `tools/sdkconfig.muse-cjk` | 7 | ビルドの設定の上書き（日本語の字・読み返し画面・アバターの静止画と動画・画面の取り出し。白抜きは切る） |
| `tools/muse_build206.ps1` | 30 | Windows でのビルド（board.sh と同じ設定の並びに、上の上書きを足す） |
| `tools/backup32.ps1` | 34 | 書き込む前に、flash の 32MB 全体を吸い出す |
| `tools/set_token.py` | 39 | SDK トークンを、画面に出さずに腕時計へ送る |
| `tools/subset_cjk.py` | 121 | 日本語フォントを日本語で使う字だけに減らす |
| `tools/blackbg.py` | 53 | アバター動画の白い背景を黒にする（PC 側） |
| `tools/pack_black.py` | 28 | 黒背景にした動画から、腕時計に入れるパックを作る（PC 側） |
| `tools/install_pack.py` | 43 | パックを腕時計に入れる（いまのアバターと違うパックも入れられる。ファーム側の変更と組） |
| 合計 | 1,107 | |

`LICENSE` は Apache License 2.0 の全文（元の SDK と同じ）。

### 差分の中身（`muse-sdk-local.diff`）

| SDK のファイル | 何のための変更か |
|---|---|
| `components/muse/CMakeLists.txt` | `muse_sd_history.c` をビルドに入れる |
| `components/muse/Kconfig` | 読み返し画面（MUSE_LATEST_REPLY）を 2.06 でも選べるようにする |
| `components/muse/boards/board_waveshare_s3_206.c` | 画面の角の丸み（56px）を伝える |
| `components/muse/muse_ui.c` | 上に時計の行（日付と時刻）を出す。Wi-Fi につないだあと一度だけ SNTP で時刻を合わせる。返事の文字を画面の角の内側に置く計算（`corner_room`・`fits_across`・`reply_bottom`。実機ではまだ下の左右の角で欠ける） |
| `components/muse/muse_latest_reply.c` | 読み返し画面で、SD に残した前の返事へめくれるようにする |
| `components/muse/muse_review.c` | 返事を受け取ったら SD にも書き残す |
| `components/muse/muse_chat_session.cpp` | 音声の受け取りバッファを 512KB から 128KB に縮める（返事は文字で来て、読み上げは使わない） |
| `components/muse/muse_avatar_motion.c` | 入れた動画を、アバターが替わっても使い続ける／待機中は水晶玉と PC 作業の動画をランダムに切り替える |
| `main/avatar_sync.c` | 静止画は一度出たら取り直さない／保存が消されても動画のパックは残す／前の静止画に戻す端末の命令（`avatar.still`・`avatar.still.older`） |

話しかけると動画が止まった件は、コードではなく設定で直した（`sdkconfig.muse-cjk` で `CONFIG_MUSE_AVATAR_WHITE_MATTE` を切る＝静止画の白抜きに使う約 1.09MB の PSRAM を空け、動画の再生を始めるときの空きの判定〔1MB＋768KB〕を満たす）。

## フォント（`muse_font_cjk_16.c` は載せない）

SDK に入っている `components/muse/fonts/muse_font_cjk_16.c`（GNU Unifont 16px・1bpp を lv_font_conv で変換したもの。33,024 字＝CJK の記号とかな・CJK 統合漢字・全角・ハングル）から、`subset_cjk.py` で次の字だけを残した（7,178 字）。

- 残す：U+3000–30FF（記号・かな）、U+FF00–FFEF（全角）、cp932 で表せる漢字（JIS X 0208 第 1・第 2 水準と NEC/IBM 拡張）
- 落とす：ハングル（U+1100–11FF・3130–318F・AC00–D7AF）、cp932 に無い漢字

```
python -I -X utf8 subset_cjk.py <SDK の muse_font_cjk_16.c> <出力の .c>
```

元のフォントの変換の指定（SDK のファイルの先頭にある）：
`lv_font_conv --font unifont.otf --size 16 --bpp 1 --format lvgl --lv-font-name muse_font_cjk_16 --no-compress -r 0x3000-0x30FF -r 0x4E00-0x9FFF -r 0xFF00-0xFFEF -r 0x1100-0x11FF -r 0x3130-0x318F -r 0xAC00-0xD7AF`

## ビルドの確かめ

まっさらな `be0773a` を取り出し、このリポジトリのファイルだけで「2. 当て方」と「3. ビルド」を流しました。

- ビルドは通った（rc 0）。`muse-gadget.bin` は 2,953,216 バイトで、作者が腕時計に焼いたビルドと同じ大きさ。`sdkconfig` の設定の行も、作者のビルドと全部一致した
- 警告は 180 件。どれも LVGL の古い関数の使用の知らせ（`lv_obj_add_flag` など）で、作者のビルドでも同じ数が出る
- 作ったフォントは、作者の手元のものとコメント 1 行を除いて一致した
- 書き込みから先（4〜9）は、このビルドでは流していない
