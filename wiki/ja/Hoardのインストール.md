<!-- Translated from Installing-Hoard (English 71d51ad8d2b2). When the English page changes: python3 scripts/wiki_translations.py --diff -->
<p><sub><a href="Installing-Hoard">English</a> · <b>日本語</b> · <a href="Hoard-설치">한국어</a> · <a href="Como-instalar-o-Hoard">Português (Brasil)</a> · AIの助けを借りて英語版から翻訳したページです。英語版と内容が違うときは、英語版が正しい情報です。おかしな訳を見つけたら<a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml">翻訳の修正</a>で教えてください。</sub></p>

HoardはWindows、macOS、Linux(AppImage、.deb、Flatpak)向けのアプリです。3つのどれでも、ソースから実行することもできます。

[GitHubのHoardのリリース](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest)から、または[HoardのWebサイト](https://hoard.furryup.link/ja/#download)のダウンロードボタンからダウンロードしてください。どちらも同じファイルにつながっています。Hoardを公開しているのはこの2か所だけです。

## Windows

1. [最新リリース](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest)から **`Hoard-<version>-windows-setup.exe`** をダウンロードして実行します。あなたのアカウントだけにインストールされ、管理者の確認は出ません。インストール先はあなたのアカウント専用のアプリのフォルダー(`%LOCALAPPDATA%\Hoard`、ふつうは `C:\Users\<あなたの名前>\AppData\Local\Hoard`)で、スタートメニューにHoardが追加されます。あなたのアカウントだけが変更できるフォルダーで、ストアのサインインを安全に保つためです。
2. Windowsが青い画面で **「WindowsによってPCが保護されました」** と表示し、**実行しない** ボタンしかないことがあります。新しいアプリではよくあることで、そのまま進めます。[Windowsに「PCが保護されました」と表示されたら](#windowsにpcが保護されましたと表示されたら)をご覧ください。
3. スタートメニューから **Hoard** を開きます。専用のウィンドウで開き、短いセットアップアシスタントが残りを案内します。[はじめに](はじめに)をご覧ください。

ウィンドウを閉じるとHoardは終了します。ダウンロード中は先に確認します。止めて閉じる、バックグラウンドで続ける、すぐに閉じる、から選べます(途中で止まったダウンロードは、次回その続きから再開します)。

Hoardのウィンドウは、Microsoft Edge WebView2(アプリの中にWebページを表示するWindowsの部品)が表示しています。Windows 11には含まれていて、Windows 10でも最新に保たれているので、インストールするものはありません。

### Windowsに「PCが保護されました」と表示されたら

**どんな表示か:** 青い画面に「WindowsによってPCが保護されました。Microsoft Defender SmartScreen は認識されないアプリの起動を停止しました」とあり、**実行しない** ボタンがあります。

**なぜ表示されるか:** SmartScreenは、まだダウンロードした人の少ないプログラムすべてについて警告します。Hoardの新しいバージョンも、出てからしばらくはそう見なされます。ファイルに何かが見つかったという意味ではありません。

**進み方:** **詳細情報** を選びます。すると発行元が表示されます。Hoardにはコード署名があるので、Hoardのメンテナーの名前が表示されます。**実行** を選んでください。

**本物のHoardか確かめるには:** 発行元が **不明な発行元** と表示されたら、実行しないでください。Hoardのインストーラーには、必ずメンテナーの署名があります。[最新リリース](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest)からもう一度ダウンロードしてください。ほかの確かめ方は[ダウンロードしたファイルを確かめる](#ダウンロードしたファイルを確かめる)をご覧ください。

### アップデート

**設定** の **Hoardのアップデート** で **今すぐ確認** を選びます。新しいバージョンがあれば、**(バージョン)にアップデート** を選びます。Hoardは閉じ(実行中のダウンロードは次回再開します)、新しいバージョンのインストーラーをダウンロードしてインストールし、もう一度開きます。インストーラーは、Hoardに組み込まれたHoard自身の鍵の署名があるときだけ残すので、ほかのものが代わりにインストールされることはありません。更新やダウンロードの途中ではアップデートしません。終わるのを待つか、**停止** してください。

**アップデートを自動で確認**(オフにしない限りオン)がオンなら、Hoardは起動するたびと、開いている間は1日1回、バックグラウンドでGitHubに問い合わせます。新しいバージョンがあると、ページの上、Hoardのバージョンの横に **(バージョン)にアップデート** と表示されます。確認のときにGitHubに送るのはリクエストそのものだけです。[セキュリティとプライバシー](セキュリティとプライバシー)をご覧ください。

新しいインストーラーを、いつでも自分で今のHoardに上書きで実行することもできます。アップデートはプログラムのファイルを置き換えるので、古いバージョンのものは残りません。

設定、ライブラリ、サインイン、タグはプログラムと同じフォルダーに、ファイルはダウンロードフォルダーにありますが、インストール、アップデート、アンインストールで触れるのはプログラム自身のファイルだけです。

### アンインストール

ほかのアプリと同じように、Windowsの **設定 › アプリ** から行います。消えるのはプログラムだけです(アプリのデータを削除するオプションで消えるのは、ウィンドウ自身のキャッシュだけです)。Hoardが保管しているものをすべて消すには、[Hoardの保存場所](Hoardの保存場所#すべてを削除する)をご覧ください。

### ダウンロードしたファイルを確かめる

Hoardを使うのに、ここに書いたことは必要ありません。ファイルがHoardのメンテナーの公開したもので、手を加えられていないことを確かめたい人のための説明です。

- **いちばん簡単な確かめ方:** [GitHubのHoardのリリース](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest)か、[HoardのWebサイト](https://hoard.furryup.link/ja/#download)のダウンロードボタンからだけダウンロードします。Windowsでは、インストーラーの発行元(上の警告の中、またはファイルの **プロパティ** の **デジタル署名** タブ)がHoardのメンテナーです。
- **ウイルススキャン:** どのファイルも、リリースを公開する前にVirusTotalでスキャンされ、リリースノートから各ファイルのレポートを開けます。Mac版のHoardはAppleの署名がなく、新しく署名したプログラムはまだ評判が少ないので、まれに1つか2つのエンジンが誤って検出することがあります。どのエンジンかはレポートでわかります。いずれにしても、各リリースは公開前に人の目で確認しています。
- **ファイルの指紋:** 各リリースには、ファイルごとのSHA-256の指紋が載っています。英数字の長い文字列で、ファイルが1バイトでも変わると変わります。リリースのページの `SHA256SUMS-windows-x86_64.txt`(Windowsのインストーラー)、`SHA256SUMS-macos-apple-silicon.txt` と `SHA256SUMS-macos-intel.txt`(Mac用のファイル)、`SHA256SUMS-linux-x86_64.txt`(AppImageと.deb)、`SHA256SUMS-flatpak.txt`(Flatpak)、`SHA256SUMS.txt`(ソースのzip)にあります。自分のファイルの指紋を見るには、Windowsではスタートメニューから **PowerShell** を開いて `Get-FileHash `(後ろにスペース)と入力し、ダウンロードしたファイルをウィンドウにドラッグしてEnterを押します。Macでは **ターミナル** を開いて `shasum -a 256 ` と入力し、ファイルをドラッグします。Linuxでは `sha256sum` で同じようにします。表示された文字列が、そのファイルの欄にあるものと同じなら大丈夫です(大文字か小文字かは関係ありません)。
- **どうビルドしたか:** どのリリースも、このリポジトリからGitHub Actionsで直接ビルドされ、どうビルドしたかの署名付きの記録があります。[GitHub CLI](https://cli.github.com/)で `gh attestation verify <file> -R Soloflighter1010/Hoard-Asset-Manager` を実行すると、ファイルをその記録と照らし合わせます。

## macOS

HoardはmacOS 11(Big Sur)以降で動きます。

1. お使いのMac用のディスクイメージを[最新リリース](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest)からダウンロードします。MシリーズのチップのMacは **`Hoard-<version>-macos-apple-silicon.dmg`**、IntelのMacは **`Hoard-<version>-macos-intel.dmg`** です。(Appleメニュー › **このMacについて** でわかります。「チップ Apple M…」か「プロセッサ … Intel」です。)
2. 開いて、**Hoard** を **アプリケーション** にドラッグします。
3. アプリケーションからHoardを開きます。初回はmacOSが止めます。よくあることで、そのまま進めます。[macOSに開けないと表示されたら](#macosに開けないと表示されたら)をご覧ください。そのあとは専用のウィンドウで開き、短いセットアップアシスタントが残りを案内します。[はじめに](はじめに)をご覧ください。

Hoardのブラウザーが初めてストアにサインインするとき、macOSがキーチェーン(Macがパスワードを保管している場所)を使ってよいか尋ねます。**常に許可** を選んでください。Hoardのブラウザー(Chromium、約150 MB)は一度だけ `~/Library/Caches/ms-playwright` にダウンロードされます。

### macOSに開けないと表示されたら

**どんな表示か:** **“Hoard”は開いていません**、またはHoardにマルウェアが含まれていないことを **Appleは確認できませんでした** という画面で、**完了** と **ゴミ箱に入れる** があります。

**なぜ表示されるか:** macOSは、Appleの署名がないアプリすべてについてこう表示します。Hoardにはまだありません(毎年費用がかかるため)。アプリに何かが見つかったという意味ではありません。

**進み方:** **完了** を選びます(ゴミ箱に入れないでください)。**システム設定 › プライバシーとセキュリティ** を開いて、Hoardについてのメッセージまでスクロールし、**このまま開く** を選びます。macOSが確認してきたら、許可してください。このバージョンが止められることはもうありません。

**本物のHoardか確かめるには:** [最新リリース](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest)か[HoardのWebサイト](https://hoard.furryup.link/ja/#download)からだけダウンロードしてください。ほかの確かめ方は[ダウンロードしたファイルを確かめる](#ダウンロードしたファイルを確かめる)をご覧ください。

**アップデート:** **設定 › Hoardのアップデート** で新しいバージョンに **アップデート** します。Windowsと同じように、Hoardがダウンロードし、Hoardの署名があるときだけ残して、アプリケーションのアプリを置き換え、もう一度開きます。**アンインストール:** **Hoard** をアプリケーションからゴミ箱にドラッグします。設定、ライブラリ、サインイン、タグは `~/Library/Application Support/Hoard` にあり、削除しない限り残ります([Hoardの保存場所](Hoardの保存場所#すべてを削除する)をご覧ください)。

## Linux

Linux向けのHoardは、x86_64(IntelとAMD)のコンピューター向けで、3つの形があります:

- **AppImage**(`Hoard-<version>-linux-x86_64.AppImage`): ほとんどのLinuxで動く1つのファイルです。ファイルの **プロパティ** でプログラムとして実行できるようにしてから、開きます。自分でアップデートします。
- **.deb**(`Hoard-<version>-linux-amd64.deb`): Debian、Ubuntuとその仲間向けです。ソフトウェアセンターで開きます。自分でアップデートし、アップデートをインストールするときにパスワードを尋ねます。
- **Flatpak**(`Hoard-<version>-linux-x86_64.flatpak`): 下で説明します。システムのほかの部分から切り離されて(サンドボックスの中で)動きます。

HoardのウィンドウはWebKitGTK(アプリの中にWebページを表示するLinuxデスクトップの部品)を使います。.debは一緒にインストールし、AppImageは中に持っていて、Flatpakはランタイムと一緒に入手します。どれも設定、ライブラリ、サインイン、タグを、ほかのLinux版Hoardと同じ `~/.local/share/Hoard` に保管するので、ほかの形のライブラリも引き継がれ、Hoard for Unityからも見つかります。

サインインには、デスクトップがパスワードを保管するキーリングが必要です。GNOME Keyring、Secret Serviceをオンにした KeePassXC、KWalletのどれかです。ほとんどのデスクトップには、もうあります。

### Flatpak

ほとんどのデスクトップLinuxには、もうFlatpakがあります。ない場合は[flatpak.org/setup](https://flatpak.org/setup/)をご覧ください。

1. [最新リリース](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest)から **`Hoard-<version>-linux-x86_64.flatpak`** をダウンロードします。
2. ソフトウェアセンター(GNOME Software、KDE Discover)で開くか、ターミナルからインストールします:

   ```
   flatpak install --user Hoard-<version>-linux-x86_64.flatpak
   ```

   HoardはGNOMEランタイムで動き、Flatpakはそれを[Flathub](https://flathub.org/)から入手します。`org.gnome.Platform` が見つからないと表示されたら、一度Flathubを追加してからやり直してください:
   `flatpak remote-add --if-not-exists --user flathub https://dl.flathub.org/repo/flathub.flatpakrepo`
3. アプリケーションメニューから **Hoard** を開きます。専用のウィンドウで開き、短いセットアップアシスタントが残りを案内します。[はじめに](はじめに)をご覧ください。

Flatpakが使えるのは、ネットワーク、ウィンドウの表示、キーリング(サインイン用)、ホームフォルダーとリムーバブルドライブ(ダウンロードフォルダー用)だけです。Hoardのブラウザー(Chromium、約150 MB)は一度だけ `~/.var/app/io.github.soloflighter1010.Hoard/cache` にダウンロードされます。

**アップデート:** **設定 › Hoardのアップデート** に新しいバージョンがあると表示されたら、そのバージョンの `.flatpak` をダウンロードして、上と同じように開きます。古いものと置き換わります。**アンインストール:** ソフトウェアセンターでHoardを削除します。設定とライブラリは残ります。それも消すには[Hoardの保存場所](Hoardの保存場所#すべてを削除する)をご覧ください。

## ソースから実行する(Windows、macOS、Linux)

1. [Python 3.10以降](https://www.python.org/downloads/)をインストールします。
2. [最新リリース](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest)から `Hoard-<version>.zip` をダウンロードし、自分のフォルダーに展開します。
3. `Hoard.bat`(Windows)または `./run.sh`(macOSとLinux)を実行します。

最初の実行で、そのフォルダーに専用のPython環境を作ります。すべてのパッケージを事前に記録した指紋と照合するので、改ざんされたパッケージはインストールされません。Windowsでは、そのフォルダーをあなたのアカウントだけが変更できるようにもします。

ソースから実行すると、Hoardは専用のウィンドウではなくWebブラウザーで開きます。終了するには **設定** の **Hoardを終了** を選ぶか、Hoardのページを閉じるだけでかまいません。最後のページを閉じてから数分で自動的に止まります。

ストアへのサインインには、WindowsではMicrosoft Edgeを、それ以外やEdgeがない場合はHoard専用のブラウザー(バージョンを固定したChromium、約150 MB、1回だけダウンロード)を使います。

- **macOS** では、Hoardのブラウザーがキーチェーンを使ってよいか1回聞かれます。**常に許可** を選んでください。
- **Linux** では、サインインを守るためにキーリングが必要です。GNOME Keyring、Secret Serviceをオンにした KeePassXC、またはKWalletです。デスクトップのないコンピューターについては[ストア](ストア#サインイン)をご覧ください。ブラウザーが起動しない場合は、Hoardのフォルダーで `.venv/bin/python -m playwright install-deps chromium` を実行してください。

## 新しいHoardに移る

Hoard 5.1、または5.2.0のbeta 6より前のベータを使っている人だけのための説明です。これらのHoardは別の作り方で作られていて、今のHoardに自分でアップデートできません。古いHoardを先にアンインストールしないと、Hoardが2つになってしまいます。それより新しいHoardは、自分でアップデートします。

1. 今のHoardをアンインストールします:
   - **Windows:** Windowsの設定 › アプリ › インストールされているアプリ › Hoard › アンインストール。
   - **macOS:** Hoardを終了して、アプリケーションからゴミ箱に移動します。
   - **Linux(Flatpak):** アンインストールするものはありません。新しいFlatpakが古いものに上書きでインストールされます(Flatpakにとっては同じアプリです)。AppImageや.debにしたい場合は、先にソフトウェアセンターでFlatpakを削除してください。
   - **ソースから実行している場合:** アンインストールするものはありません。
2. お使いのコンピューター用の新しいHoardを[最新リリース](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest)からダウンロードして、上の手順でインストールします。

ライブラリ、設定、サインイン、ダウンロードはそのまま残ります。アンインストールで消えるのはプログラムだけで、新しいHoardも古いHoardと同じように見つけます。

![Hoardの上に出る、新しいHoardへの移行のお知らせ](https://hoard.furryup.link/img/docs/moving-note-ja.webp)

1. **方法**を選ぶと、このページが開きます。
2. **わかりました**で、お知らせを閉じます。

## Hoard 1.xから移行する

サインインとタグは自動で引き継がれます。セットアップアシスタントの **以前Hoardを使っていましたか?** のステップで、ライブラリの一覧とダウンロードフォルダーを引き継ぎます。1.xを実行していたフォルダーを選んでください。コマンドでもできます。[コマンドライン](コマンドライン)をご覧ください。
