<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="brand/logo-dark.svg">
    <img src="brand/logo-light.svg" alt="Hoard" width="300">
  </picture>
</p>

<p align="center"><a href="README.md">English</a> · <b>日本語</b> · <a href="README.ko.md">한국어</a> · <a href="README.pt-BR.md">Português (Brasil)</a></p>

<p align="center">
  <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest"><img src="https://img.shields.io/github/v/release/Soloflighter1010/Hoard-Asset-Manager?style=for-the-badge&logo=github" alt="最新リリース"></a>
  <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases"><img src="https://img.shields.io/github/downloads/Soloflighter1010/Hoard-Asset-Manager/total?style=for-the-badge&color=blue" alt="ダウンロード数"></a>
  <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/stargazers"><img src="https://img.shields.io/github/stars/Soloflighter1010/Hoard-Asset-Manager?style=for-the-badge&color=yellow" alt="スター"></a>
  <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues"><img src="https://img.shields.io/github/issues/Soloflighter1010/Hoard-Asset-Manager?style=for-the-badge&color=orange" alt="Issue"></a>
  <a href="https://hoard.furryup.link/"><img src="https://img.shields.io/badge/VCC-Supported-00a896?style=for-the-badge&logo=unity" alt="VCC対応"></a>
  <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/LICENSE"><img src="https://img.shields.io/github/license/Soloflighter1010/Hoard-Asset-Manager?style=for-the-badge" alt="ライセンス"></a>
</p>

<p align="center"><b>手元のアバターアセットを、探せるひとつの山に。</b><br>
いつも使っているフォルダーをHoardに教えるだけ。中身を画像・検索・タグのあるひとつのライブラリとして表示し、それを使うUnityプロジェクトも並べて管理できます。ファイルは今の場所のままです。</p>

あのパーカー、どこかのドライブのどこかのフォルダーの、どこかのzipに入っているはず。バージョンはいくつ?どのアバター用?
Hoardなら、フォルダーを5つも開かずに答えが分かります。

> **このページとHoardの日本語訳は、AIの助けを借りて作りました。** 不自然な表現や誤りがあるかもしれません。見つけたら[翻訳の修正](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml)で教えてください。
>
> このページは英語版の[README](README.md)の翻訳です。内容が異なる場合は英語版が正しい情報です。Hoardのアプリ自体も日本語で使えます(**設定 › 外観 › 言語**、または初回セットアップの最初の画面で選べます)。

- **ローカル:** 今持っているフォルダーやファイルを追加します。Hoardは今の場所のまま一覧に載せます。Hoardにコピーを作らせることもできます。画像、作った人、メモをつけて、フォルダーにまとめられます。
- **同期フォルダー:** 入れたものが、そのままHoardに入ります。コンピューターの右クリックメニューにも **Hoardに追加** が加わります。
- **すぐ見つかる:** 名前、クリエイター、タグ、ファイル名で検索できます。`.unitypackage` や `.zip` は、展開せずに中身を見られます。
- **プロジェクト:** Creator CompanionやALCOMと同じ一覧の、自分のUnityプロジェクト。パッケージ、バックアップ、Gitの履歴も管理できます。[Hoard for Unity](#hoard-in-unity)と[Hoard for Blender](#hoard-in-blender)で、どちらのエディターの中からもファイルを使えます。
- **ストアは、使いたいときだけ:** Booth、Gumroad、Payhip、itch.ioで買ったものを一覧にし、ダウンロードして最新に保つこともできます。どこにもサインインしなくてもHoardは使えます。

無料のオープンソースで、自分のコンピューターで動き、オフラインでも使えます。

<p align="center">
<picture>
  <source srcset="site/img/local-folders-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/local-folders-dark.webp" width="99%" alt="Hoardのローカル:アバター、衣装、ワールドなど自分で作ったフォルダーが、中の商品の画像つきの大きなタイルで並び、その横にほかの商品がクリエイターの名前つきで並んでいます。">
</picture>
<picture>
  <source srcset="site/img/local-add-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/local-add-dark.webp" width="49%" alt="自分のものを追加:フォルダーを選んだところ。中に何が見つかったかをHoardが伝え、ファイルを今の場所のままにするか、Hoardにコピーするかを選べます。">
</picture>
<picture>
  <source srcset="site/img/inside-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/inside-dark.webp" width="49%" alt="Unityパッケージの中身を見る:展開せずに読み取ったフォルダーとファイル。">
</picture>
<picture>
  <source srcset="site/img/library-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/library-dark.webp" width="49%" alt="Hoardのライブラリ:いくつものストアの商品が画像のタイルで並び、ストアのタブ、検索、種類ごとにまとまったタグがあります。">
</picture>
<picture>
  <source srcset="site/img/downloads-details-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/downloads-details-dark.webp" width="49%" alt="タイルの横に開いた商品の詳細:ストア、使っているUnityプロジェクト、フォルダーを開くボタンと編集用コピーを作るボタン。">
</picture>
<picture>
  <source srcset="site/img/project-manage-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/project-manage-dark.webp" width="49%" alt="HoardでUnityプロジェクトを管理:VRChatのパッケージとそのアップデート、ライブラリから入れた商品と、それぞれが追加したフォルダー。">
</picture>
<picture>
  <source srcset="site/img/sets-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/sets-dark.webp" width="49%" alt="セットのタブ:商品の画像でできた大きなタイルのセットと、BoothとGumroadから読み込んだウィッシュリスト。">
</picture>
</p>

<sub>ローカル、自分のものを追加、中身を見る、ライブラリ、商品の詳細、Unityプロジェクト、セット。写っているのはメンテナー自身のライブラリにある実際の商品で、画像はクリエイターのものです。<a href="https://hoard.furryup.link/ja/credits.html">それぞれの作者と入手先</a>。作ってくださった皆さん、ありがとうございます。</sub>

インストールから問題の解決まで、すべてのガイドは **[Wiki](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/ホーム)** にあります(日本語)。

---

## 📖 目次
- [インストール(Windows)](#install-windows)
- [インストール(macOS・Linux)](#install-macos-linux)
- [Hoardの使い方](#using-hoard)
  - [今あるものを追加する](#add-yours)
  - [同期フォルダーとHoardに追加](#sync-folder)
  - [見つける](#find)
  - [買ったものも入れる](#stores)
- [UnityでHoardを使う](#hoard-in-unity)
- [BlenderでHoardを使う](#hoard-in-blender)
- [アセットマニフェスト](#asset-manifests)
  - [マニフェストのあるものを追加する](#manifest-add)
  - [マニフェストを作る](#manifest-make)
  - [ブラウザー拡張機能](#extension)
- [Jinxxy: 変更点とリストの戻し方](#jinxxy)
- [バックアップ](#backups)
- [Hoardがあなたを守るしくみ](#keeping-you-safe)
- [サインイン情報](#sign-ins)
- [タグ](#tags)
- [オフライン](#offline)
- [知っておいてほしいこと](#things-to-know)
- [問題の報告と貢献](#reporting)
- [開発者向け](#developers)
- [法的情報](#legal)

---

**まずはブラウザーで試す:** [Hoardを試す](https://hoard.furryup.link/demo/ja/)では、実際の商品のライブラリと見せかけのサインインで、Hoardそのものの画面を動かせます。そこでしたことは、ブラウザーの外へは出ません。

このページは最新リリースについて書いています。**6.0ベータ** とあるものは、今は[6.0ベータ](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases)だけにあります。

<a id="install-windows"></a>
**まずはブラウザーで試せます:** [Hoardを試す](https://hoard.furryup.link/demo/ja/)では、本物の商品のライブラリーと仮のサインインで、Hoard自身の画面を動かせます。そこで何をしても、ブラウザーの外には出ません。

## インストール(Windows)

Hoard 5.1、またはbeta 6より前の5.2.0 betaを使っている場合、そのHoardは別の作り方で作られているため、このHoardへ自分でアップデートできません。先にアンインストールしてください(方法は[Hoardのインストール](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Hoardのインストール#新しいhoardに移る)にあります)。ライブラリ、設定、サインインはそのまま残ります。それより新しいHoardを使っている場合は、アップデートするだけです(下を参照)。

1. [最新リリース](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest)から **`Hoard-<バージョン>-windows-setup.exe`** をダウンロードして実行します。自分のアカウントだけにインストールされ、管理者の確認は出ません。スタートメニューにHoardが追加されます。
2. リリース直後はしばらく **「WindowsによってPCが保護されました」** と表示されることがあります。Hoardはコード署名されています(**詳細情報**を選ぶと、発行元としてHoardのメンテナーが表示されます)が、新しい発行元はまずMicrosoftの信頼を得る必要があります。[CODE_SIGNING.md](CODE_SIGNING.md)(英語)をご覧ください。**実行**を選んでください。ダウンロードがこのプロジェクトのGitHubビルドから来たものか確かめるには:`gh attestation verify Hoard-<バージョン>-windows-setup.exe -R Soloflighter1010/Hoard-Asset-Manager`
3. スタートメニューから **Hoard** を開きます。専用のウィンドウで開きます。短いセットアップアシスタントが、言語、使いやすさ(文字の大きさ、ディスレクシア向けフォント、間隔、色、動き)、ファイルの保存先、使うストア(あれば)を順番に案内します。**設定** の **Hoardをもう一度セットアップ** からいつでもやり直せます。短いツアーがあなた自身のものを使ってほかにできることを紹介します(**設定** の **ツアーを見る** からいつでも)。

**アップデート:** **設定** の **Hoardのアップデート** で **今すぐ確認** を選び、新しいバージョンへの **アップデート** を選びます。Hoardが閉じ、ウィンドウが新しいバージョンをダウンロードして、Hoard自身の鍵の署名があるときだけ残し、インストールしてHoardをもう一度開きます(**アップデートを自動で確認** で、新しいバージョンが出たときに知らせます)。新しいセットアップを自分で上書きで実行してもかまいません。設定、ライブラリ、サインイン、タグは `%LOCALAPPDATA%\Hoard` に、ダウンロードはダウンロードフォルダーにあります。インストール・アップデート・アンインストールで触れるのは、プログラム自身のファイルだけです。

HoardのウィンドウはMicrosoft Edge WebView2を使います(Windows 11には含まれ、Windows 10でも自動で最新に保たれます)。

<a id="install-macos-linux"></a>
## インストール(macOS・Linux)

- **macOS 11以降:** [Releases](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases)から `Hoard-<バージョン>-macos-apple-silicon.dmg`(MシリーズのMac)または `Hoard-<バージョン>-macos-intel.dmg` をダウンロードして開き、Hoardを **アプリケーション** にドラッグします。まだAppleの署名がないため、最初は開けません。**完了** を選び、**システム設定 › プライバシーとセキュリティ › このまま開く** を選んでください。
- **Linux(x86_64):** AppImage(`Hoard-<バージョン>-linux-x86_64.AppImage`。実行できるようにして開きます)、DebianとUbuntu向けの `.deb`(`Hoard-<バージョン>-linux-amd64.deb`)、またはFlatpak(`Hoard-<バージョン>-linux-x86_64.flatpak`。ソフトウェアセンターで開くか、`flatpak install --user Hoard-<バージョン>-linux-x86_64.flatpak` を実行します。[Flathub](https://flathub.org/setup)のGNOMEランタイムを使い、以前のHoardのFlatpakに上書きでインストールされます)。

どれもHoard専用のウィンドウで開きます。Mac版、AppImage、.debはWindowsと同じように自分でアップデートします。Flatpakは、新しい `.flatpak` を同じ方法でインストールしてアップデートします(どれを使うかは **設定 › Hoardのアップデート** に表示されます)。詳しくは[Hoardのインストール](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Hoardのインストール)をご覧ください。

**ソースから(どのOSでも):** [Python 3.10以降](https://www.python.org/downloads/)をインストールし、`Hoard-<バージョン>.zip` をダウンロード・展開して、`Hoard.bat`(Windows)または `./run.sh` を実行します。専用のPython環境を用意し(すべてのパッケージを記録済みのフィンガープリントと照合します)、Hoardを開きます。

**Hoard 1.xから移行する場合:** サインインとタグは自動で引き継がれます。ライブラリの一覧とダウンロードフォルダーは、セットアップアシスタントで1.xを動かしていたフォルダーを選ぶと移せます。

<a id="using-hoard"></a>
## Hoardの使い方

<a id="add-yours"></a>
### 今あるものを追加する

1. 上のバーの **ローカル** を開き、**自分のものを追加** を選びます。
2. フォルダーかファイルを選ぶか、Hoardのウィンドウにドロップします(フォルダーのドロップは **6.0ベータ**)。
3. それが何かを選びます。ひとつの商品か、中のフォルダーごとに別の商品か。クリエイターごとのフォルダーに商品を入れているなら、クリエイターの名前もそこから取ります。
4. ファイルを今の場所のままにするか、Hoardにコピーを作らせるかを選びます。今の場所のままなら、Hoardは読むだけです。フォルダーの中を動かしたり、名前を変えたり、書き換えたりすることはありません。

商品には、中の画像か自分で選んだ画像がタイルにつきます。**編集...** で名前、作った人、メモ、ストアのページを変えられます。いくつか選んで右クリックすると、ローカルの **フォルダー**(アバターごとなど)にまとめられます。

追加したフォルダーの中を変えると、数分後には自動で反映されます(**6.0ベータ**。それより前は、詳細の **再スキャン** を選びます)。

ほかのツールから移る場合は、**設定** から[KonoAsset](https://github.com/siloneco/KonoAsset)や[BB's Library Manager](https://github.com/BunBnnuy/BBLM)にあるものを、タグや画像ごと取り込めます。Hoardはそのフォルダーを読むだけです。

<a id="sync-folder"></a>
### 同期フォルダーとHoardに追加

同期フォルダーは、Hoardが見ているフォルダーです。入れたものは自動でローカルに追加されます。フォルダーは今の場所のまま一覧に載り、ファイルはコピーされます。

- **作る:** ローカルの **同期フォルダーを設定** を選ぶか(**6.0ベータ**)、**設定** の **ローカルの同期フォルダー** でフォルダーを選びます。Hoardは動いている間、数分おきに中を見ます。ローカルの **同期フォルダーを更新** で、すぐに見に行きます(**6.0ベータ**)。
- **Hoardに追加:** 同期フォルダーがあれば、コンピューターのどのファイルやフォルダーも、右クリックして **Hoardに追加** を選べます。Windows 11では **その他のオプションを確認**、Macでは **クイックアクション** の中にあります。LinuxではGNOMEのファイル(**スクリプト** の中)、Dolphin、Nemoで使えます。設定でオフにできます。

詳しくはWikiの[自分のパッケージ](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/自分のパッケージ)をご覧ください。

<a id="find"></a>
### 見つける

- **検索** は、名前、クリエイター、タグ、商品の中のファイル名で探せます。左側の絞り込みは組み合わせられます。
- **中身を見る** は、`.unitypackage` や `.zip` の中身を、展開せずにフォルダーごとに、Unityが保存しているプレビューつきで表示します。
- **必要なもの** には、商品のパッケージが使っていて中に入っていないものが出ます。lilToon、Poiyomi、Modular Avatarなどのシェーダーやツール、素体などほかの商品のファイルです。
- **[タグ](#tags)** は自分で作れます。商品名からのおすすめもあります。
- **セット** は、アバター、衣装、シェーダーなど一緒に使うものをまとめます。Hoard for Unityでまとめてインポートでき、中身と買える場所が分かる短いリンクで共有もできます。
- **ディスク容量** は、場所を取っているものと、2つ持っているものを見せます。
- **アーカイブ**、**削除**、**非表示** で、じゃまなものを片づけられます。**非表示** はPINで守りますが、プライバシー用の目隠しで、暗号化ではありません。PINを決めると、Hoardが6つの復元ワードを一度だけ表示します。忘れたPINをリセットするのに必要なので、書き留めておいてください。

詳しくはWikiの[ライブラリ](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/ライブラリ)、[ダウンロード](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/ダウンロード)、[セット](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/セット)、[プロジェクト](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/プロジェクト)をご覧ください。

<a id="stores"></a>
### 買ったものも入れる

ここは、使いたい場合だけで大丈夫です。Booth、Gumroad、Payhip、itch.ioで買っているなら、**ライブラリ** に購入品を一覧にし、`<ストア>/<クリエイター>/<商品>` の整ったフォルダーにコピーを保存できます。

1. **ストア** を開き、使っているストアそれぞれに、専用のブラウザーウィンドウで一度だけサインインします。
2. **同期** を選びます。持っているものを読み込んでから、新しいものをダウンロードします。**停止** で安全に一時停止できます。
3. **アップデートを確認** は、ダウンロードした後にクリエイターが変えたものを一覧にし、**アップデート** で取得します。置き換えたファイルは **以前のバージョン** に残ります。

| ストア | Hoardがすること |
|---|---|
| **Booth**、**Gumroad** | 持っているものを一覧にし、ダウンロードし、アップデートを知らせます |
| **itch.io** | 同じです。パスワードの代わりにAPIキーを使います。**ストア** の **APIキーを追加** が作り方を案内します |
| **Payhip** | 持っているものを、各商品のダウンロードページつきで一覧にします。ファイルはPayhipでご自身でダウンロードしてください |
| **Jinxxy** | 5.2.1からは何もしません。Jinxxyが許可していないためです。いつものブラウザーでダウンロードして、[ローカルに追加](#add-yours)してください |

- **サインインしたくない場合は**、いつものブラウザーでライブラリページを保存(Ctrl+S、「ウェブページ、単一ファイル」)して、Hoardにドロップするか、**ストア** の **ページを取り込む** を使ってください。
- **保存したパスワード** は、Hoard専用のブラウザーウィンドウにはありません。サインインのアシスタントが、Chrome、Edge、Firefox、Safari、パスワードマネージャーでの見つけ方を案内します。

詳しくはWikiの[ストア](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/ストア)をご覧ください。

そのほかは **設定** にあります。ファイルの保存先、テーマ、文字の大きさ、ディスレクシア向けフォント、言語(English、日本語、한국어、6.0ベータではPortuguêsも)などです。すべての機能はコマンドラインからも使えます(スクリプトやデスクトップのないコンピューター向け): [docs/COMMAND-LINE.md](docs/COMMAND-LINE.md)(英語)

<a id="hoard-in-unity"></a>
## UnityでHoardを使う

**Hoard for Unity** は、HoardがダウンロードしたものをUnityエディターに持ち込みます。**Hoard › Open Hoard**(Unityのメニューバーにある専用のメニュー)を開くと、サムネイルつきでダウンロードを検索し、開いているプロジェクトにすでに入っている商品を確認し(各 `.unitypackage` 内のアセットのGUIDから読み取ります)、Unity自身のインポート画面で **Import** できます。もう一度ダウンロードする必要はありません。商品が `.zip` に入っている場合(Boothの商品によくあります)も、その `.zip` の下に表示され、**Import** でそのパッケージだけを展開して同じ画面を開きます。そのプロジェクトにないもの(シェーダーやツール)が必要な商品は、それを表示し、**Import** の前に確認します。Hoardのカタログを読むだけで、Hoardの封印を確認し、エディター専用なので、アップロードするものには何も入りません。(Hoard for Unityの画面は今のところ英語です。)

VRChat Creator Companionで追加するには、[HoardのWebサイト](https://hoard.furryup.link/ja/#unity)を開いて **VCCに追加** を選ぶか、**Settings › Packages › Add Repository** を開いて `https://hoard.furryup.link/index.json` を貼り付けます。そのあと、プロジェクトに **Hoard** を追加します。VCCを使わない場合は、[Releases](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases?q=unity-v&expanded=true)ページのリリース(「Hoard for Unity ...」、タグ `unity-v...`)から `.unitypackage` をインポートしてください。詳しくは[Packages/soloflighter.hoard/README.md](Packages/soloflighter.hoard/README.md)(英語)をご覧ください。

スクリプトやデスクトップのないコンピューター向けに、<a id="hoard-in-blender"></a>
## BlenderでHoardを使う

**Hoard for Blender** は、Blender 4.0以降のアドオンです。3Dビューのサイドバー(**N**)の **Hoard** タブに、ダウンロードしたものが画像つきで並びます。商品を選ぶと、`.zip` や `.unitypackage` の中も含めて、モデル、`.blend` ファイル、画像が表示され、**インポート** でそれだけ、またはチェックを入れたモデルをまとめて取り出せます。Unityパッケージのモデルは、Unityのマテリアルが使うテクスチャつきで入ります。

[HoardのWebサイト](https://hoard.furryup.link/ja/#blender)で **Hoard for Blenderを入手** を選び、`.zip` をBlenderにドラッグしてください。使い方とアップデートのしかたは[Hoard for Blenderの使い方](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Hoard-for-Blenderの使い方)にあります。

<a id="asset-manifests"></a>
## アセットマニフェスト

アセットマニフェストは、クリエイターが販売するフォルダーやzipのいちばん上に入れる、`asset-manifest.json` という小さなファイルです。商品の名前、作った人、バージョン、対応アバター、必要なものが書いてあります。Hoardがそれを読むので、誰も手で入力しなくて済みます。ほかのツールも同じファイルを読めます。形式は公開されています: [docs/ASSET-MANIFEST.md](docs/ASSET-MANIFEST.md)(英語)

<a id="manifest-add"></a>
### マニフェストのあるものを追加する

Hoardがアセットマニフェストを読むのは **6.0ベータ** からです。

1. **ローカル** で **自分のものを追加** を選び、商品のフォルダーかzipを選びます(ウィンドウにドロップしても、同期フォルダーに入れてもかまいません)。
2. 名前、作った人、画像、タグ、ストアのページへのリンクが、マニフェストから入ります。自分で入力したものがあれば、そちらが優先されます。
3. 詳細に **Hoard ready** と表示され、バージョン、必要なもの、そのうち持っているものが分かります。

まちがいのあるマニフェストは使われず、商品はいつもどおり追加されます。どこがまちがっているかは `hoard-server manifest <フォルダーかzip>` で分かります。Hoardはファイルを自分のコンピューターで読むだけで、中のリンクを開くことはありません。

<a id="manifest-make"></a>
### マニフェストを作る

販売するもの、配布するもののために:

- **Webサイトで:** [マニフェストメーカー](https://hoard.furryup.link/ja/manifest.html)。フォルダーかzipを選び、内容を書いて、ファイルを保存します。ブラウザーの中で動き、何もアップロードしません。見本の商品から始めることもできます。
- **Hoardで**(**6.0ベータ**):**メニュー** の **アセットマニフェストを作る…**。フォルダーにそのまま保存します。
- **商品のページから:** [ブラウザー拡張機能](#extension)。
- **手で:** これをコピーして、自分の商品に合わせて書き換えます。

```json
{
  "schema_version": 1,
  "asset_id": "example-creator.cyberpunk-jacket",
  "name": "Cyberpunk Jacket",
  "creator": "Example Creator",
  "version": "2.4.0",
  "category": "Clothing",
  "compatible_avatars": ["Novabeast", "Rexouium"],
  "store_links": {"booth": "https://booth.pm/en/items/1234567"},
  "dependencies": ["Poiyomi Toon Shader"],
  "thumbnail": "preview.png",
  "files": ["CyberpunkJacket.unitypackage"]
}
```

`asset-manifest.json` をフォルダーやzipのいちばん上、中に書いたファイルと同じ場所に置いて、いつもどおり販売してください。チェックが通ると、Webサイトのメーカーで商品ページ用の **Hoard Ready** バッジを受け取れます。

<a id="extension"></a>
### ブラウザー拡張機能

クリエイター向けです。商品のページからマニフェストを作り始めるので、ページに書いてあることを入力し直さなくて済みます。Booth、Gumroad、Payhip、itch.ioの商品ページを開いて、ツールバーのHoardのボタンを押すと、横にガイドが開きます。商品名、作った人、リンクが入っていて、ページにバージョンがあればそれも入ります。ファイルを選び、確認して、保存します。日本語で使えます。

読むのは、ボタンを押したそのページだけです。どこにも何も送りません。Chromeウェブストアにも、Firefoxのアドオンサイトにもないので、自分で追加します。

**Chrome、Edge、Brave、Opera、Vivaldi**

1. [Chrome用をダウンロード](https://hoard.furryup.link/extension/hoard-asset-manifest-chrome.zip)して、消さずに置いておくフォルダーに展開します。
2. `chrome://extensions`(Edgeでは `edge://extensions`)を開き、**デベロッパー モード** をオンにします。
3. **パッケージ化されていない拡張機能を読み込む** を選び、そのフォルダーを選びます。
4. ツールバーのパズルの形のメニューから、**Hoard アセットマニフェスト** を固定します。

**Firefox**(128以降)

1. [Firefox用をダウンロード](https://hoard.furryup.link/extension/hoard-asset-manifest-firefox.zip)します。zipのままにしておきます。
2. `about:debugging#/runtime/this-firefox` を開きます。
3. **一時的なアドオンを読み込む…** を選び、zipを選びます。Firefoxを閉じるまで使えます。

<a id="jinxxy"></a>
## Jinxxy: 変更点とリストの戻し方

> [!IMPORTANT]
> **Jinxxyをお使いの方は5.2.2にアップデートしてください。** 5.2.1から、HoardはJinxxyにアクセスしません。さらに5.2.1では、次にHoardを起動したときに、Jinxxyの商品がライブラリのリストから消えてしまいました。ダウンロードしたファイルは残っています。5.2.2でこれを直し、バックアップからリストを戻せるようにしました。[Jinxxyのリストを戻す](#jinxxyのリストを戻す)をご覧ください。

許可を求めたところ、Jinxxyからは、お客様のアカウントにアプリがサインインしたり、読み込んだり、ダウンロードしたりすることは認めていないという回答がありました。そのため **5.2.1** から、HoardはJinxxyにまったくアクセスしません。サインインも、インベントリ・ギフト・ほしい物リストの読み込みも、画像や商品ページの読み込みも、ダウンロードやアップデートの確認もしません。Hoardに保存されていたJinxxyのサインインは、あなたのコンピューター上で削除されます(そのセッションも終わらせたい場合は、jinxxy.comでもサインアウトしてください)。Jinxxyで手に入れたもの、つまりダウンロードしたファイル、あなたのタグ、セット、プロジェクトは残ります。**ストア** では、Jinxxyの行に **手動で管理** と表示されます。新しく手に入れたものは、いつものブラウザーで[jinxxy.com](https://jinxxy.com/my/inventory)からダウンロードし、そのファイルを **ローカル** に追加してください。詳しくはwikiの[Jinxxy](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/ストア#jinxxy)をご覧ください。

**5.2.1では、Hoardを再び起動したときにJinxxyのリストが消えてしまいました。5.2.2で直っています。** 5.2.1は最初の起動で、予定どおりJinxxyのサインインを削除しました。次にHoardを起動したとき、以前からあるチェックが、なくなったサインインをサインアウトと取り違えました。そしてJinxxyの商品をすべて、Hoardが保存していた画像ごと、ライブラリのリストから削除しました。ダウンロードしたファイルには触れておらず、**ダウンロード** にも表示されたままです。5.2.2では、Hoardがもう読み込めないストアのリストを削除することはありません。

### Jinxxyのリストを戻す

リストが消える前に作ったバックアップが必要です([バックアップ](#backups)を参照。ドキュメント › Hoard backups にあります)。

1. **5.2.2** にアップデートします: **設定** › **今すぐ確認**、または[最新のリリース](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest)から。
2. **メニュー** › **ストア** を開きます。Jinxxyの行で **バックアップから商品を戻す…** を選び、バックアップファイルを選びます。
3. バックアップにJinxxyの商品がいくつあるかが表示され、何かを変える前に確認されます。

戻るのはJinxxyの商品だけです。今リストにあるものはそのまま残り、バックアップのほかの内容は使われません。設定、タグ、セットもそのままです。ダウンロードした商品には、ダウンロードフォルダーにあるその商品のフォルダーから画像が付きます(HoardはJinxxyから画像を取得できないためです)。ダウンロードしていない商品は頭文字で表示され、**Jinxxyを開く** からダウンロードしに行けます。

バックアップがなくても、ダウンロードしたJinxxyの商品はディスク上と **ダウンロード** に残っていて、タグやセットにも入ったままです。戻せないのは、Jinxxyで持っているもののリストだけです。HoardはもうJinxxyからそれを読み込めないためです。

<a id="no-liability"></a>
### ストアがあなたのアカウントに対して行うことへの責任

Hoardは[MITライセンス](LICENSE)のフリーソフトウェアで、「現状のまま」、いかなる保証もなく提供されます。[TERMS.md](TERMS.md)にあるとおり、メンテナーと貢献者は、ストアがあなたのアカウントに対して行う措置について責任を負いません。Jinxxyやほかのストアが、アカウントを制限・停止・凍結(BAN)・削除した場合や、それによって失われたものも含みます。Hoardをあなたのアカウントで使うかどうかはあなたの選択であり、あなたの責任です。各ストアの規約を確認してください。5.2.2から、WindowsのインストーラーとmacOSのディスクイメージはライセンスを表示し、同意したときだけ先に進みます。Linux版にも、同じ[LICENSE](LICENSE)と[TERMS.md](TERMS.md)が付いています。

<a id="backups"></a>
## バックアップ

バックアップは、Hoardで設定したものをまとめた1つのファイルです。設定、タグ、セット、アーカイブの選択、ライブラリのリストが入ります。サインイン、キー、ダウンロードしたファイルは入りません。それも残したい場合は、ダウンロードフォルダーを自分でコピーしてください。ときどき、そしてアップデートの前に作っておきましょう。

- **作る:** **メニュー** › **設定** › **バックアップ** › **バックアップを作る**。ドキュメント › Hoard backups に日時の名前で保存され、ほかのファイルを上書きしません。非表示の商品は、非表示ライブラリのロックを解除しているときだけ入ります。
- **復元する:** 同じ場所の **バックアップから戻す...** から、ファイルを選びます。中身が表示され、先に確認されます。元に戻せるよう、まず今の状態をバックアップとして保存します。そのあと、設定、タグ、セット、選択がバックアップのものに置き換わり、ライブラリのリストは、まだ何もないストアの分だけ補われます。
- **Jinxxyのリストだけ:** **ストア** のJinxxyの行にある **バックアップから商品を戻す…**(上記)は、バックアップのJinxxyの商品だけを使い、ほかは使いません。

<a id="keeping-you-safe"></a>
## Hoardがあなたを守るしくみ

あなたを守っているものを、分かりやすい言葉で説明します。技術的な詳細は[SECURITY.md](SECURITY.md)(英語)にあります。

**ストアのアカウント**
- **Hoardがあなたのパスワードを見ることはありません。** サインインはストア自身のページで行います。Hoardが保存するのは、ストアが発行する「サインインしたままにする」ための通行証だけで、いつものブラウザーが保存するものと同じです。
- **その通行証はあなたのコンピューターでロックされています。** Windowsアカウント、MacのキーチェーンまたはLinuxのキーリングで暗号化されるので、Hoardのファイルを別のコンピューターにコピーしても誰も使えません。
- **ストアごとに別々に保管されます。** BoothのサインインとGumroadのサインインが混ざることはありません。
- **サインアウトすると本当にサインアウトします。** Hoardはストアにセッションの終了を求め、保存したものを削除し、何も残っていないことを確かめてから、何をしたかを伝えます。そのストアの商品もライブラリから外れるので、次にサインインした人にあなたの購入品が見えることはありません。ダウンロードしたファイルは残ります。

**あなたのコンピューター**
- **Hoardのページを見られるのはあなただけです。** Hoardを動かしているコンピューターでしか開きません。ほかの機器と共有するにはあなたがオンにする必要があり、そのときは安全な接続とキーが必要です。
- **Webサイトから悪用されることはありません。** ほかのサイトはHoardのページを読んだり、ボタンを押したり、自分のページの中に隠したりできません。
- **ストアからのものがあなたのコンピューターで実行されることはありません。** ストアの名前、リンク、画像は、ただのテキストと普通の画像として表示され、コードとしては扱われません。
- **ダウンロードは決められた場所にだけ届きます。** すべてのダウンロードとストアへのリクエストは各段階で確認されます。安全な接続のみで、あなたのコンピューターや家庭内ネットワークには向かわず、ストアのサインイン情報はそのストアにだけ送られ、ファイルを置いているサーバーには送られません。
- **家庭内ネットワークには入りません。** 商品の画像はインターネット上からだけ取得し、ルーターやNAS、ほかの機器からは取得しません。

**あなたのファイル**
- **今の場所のまま一覧に載せたものは、そのままです。** Hoardは読むだけです。フォルダーの中を動かしたり、名前を変えたり、書き込んだりすることはありません。
- **ダウンロードはダウンロードフォルダーの中にだけ保存されます。** ストアが送ってきたものも、Hoardの記録に書き込まれたものも、ほかの場所にファイルを保存させることはできません。
- **ファイル名で別のものになりすますことはできません。** プログラムの名前を画像のように見せかける隠し文字(実際の名前が `Hoodie…exe` のファイルを `Hoodie…jpg` と見せるもの)は取り除かれます。
- **ストアのボタンは本物のストアにだけ向かいます。** **Boothで開く** ボタンはbooth.pmしか開けないので、偽のサインインページにすり替えられることはありません。
- **改ざんは気づかれます。** Hoardは書き込むすべての記録に封印をします。ほかのプログラムが変更すると、Hoardがそれを伝え、確認用にコピーを残し、変更されたリンクは信用しません。
- **壊れたファイルがあっても何も壊れません。** 確認できるよう別に置かれ、Hoardはそのまま動き続けます。

**Hoard自体**
- **同じコンピューターのほかの人はHoardを変更できません。** セットアップで、プログラムのファイルはあなたのアカウントしか変更できないようにします。
- **セットアップがインストールするものは確認されます。** すべてのパッケージは事前に記録されたフィンガープリントと照合されるので、改ざんされたものはインストールされません。ブラウザーは公式の配布元から、決まったバージョンで取得します。
- **リリースは公開の場でビルドされます。** GitHubがソースコードから直接各リリースをビルドし、チェックサムとともに公開するので、ダウンロードが本物か確認できます。
- **すべての変更は、リリース前に自動でセキュリティテストされます。**

**あなたのプライバシー**
- **選ばない限り、開発者には何も送られません。** アカウントも、トラッキングも、広告もなく、**匿名の集計を共有** をオンにしない限り分析もありません(オンにすると、IDなしで1日に3つの数字だけを送ります)。Hoardが通信するのはあなたが使うストアだけです。保存するものと削除方法はすべて[PRIVACY.md](PRIVACY.md)(英語)にあります。
- 更新、サインイン、ダウンロード以外は、**オフラインでも使えます**。

**どのアプリでも防げないこと**
- **すでにコンピューターにいるマルウェア。** あなたとして動くウイルスは、あなたと同じようにサインイン済みのストアを使えます。コンピューターを最新に保ち、スキャンしてください。
- **あなたのコンピューターの管理者権限を持つ人。**
- **ストア自身のWebサイトの問題。**

**ご自身でも安全に**
- Hoardは、ユーザーフォルダーの中など、自分専用のフォルダーに置いてください。
- Hoardのアプリデータフォルダー(下記)は誰とも共有しないでください。サインイン情報が入っています。
- トラブル解決用のファイルを共有する前に、中身を確認してください。何を買ったかが分かることがあります。
- 新しいバージョンが出たらアップデートしてください(**設定**、**アップデート**)。

<a id="sign-ins"></a>
## サインイン情報

ストアを使わなければ、サインイン情報はありません。使うストアには、Hoard専用のブラウザーウィンドウ(いつものブラウザーではありません)で一度だけサインインします。ライブラリとダウンロードで共有するので、サインインは一度で済みます。ストアごとに1つのフォルダーで、ここに保存されます:

| Windows | macOS | Linux |
|---|---|---|
| `%LOCALAPPDATA%\Hoard\sign-ins` | `~/Library/Application Support/Hoard/sign-ins` | `~/.local/share/Hoard/sign-ins` |

- **macOS** では、Hoardのブラウザーがキーチェーンを使ってよいか一度だけ尋ねられます。**常に許可** を選んでください。
- **Linux** では、保護のためにキーリングが必要です(GNOME Keyring、Secret Serviceを有効にしたKeePassXC、またはKWallet)。ない場合、Hoardはサインインを保存しません。NASのようなデスクトップのないコンピューターでは、Hoardの `config.json` に `"allow_unprotected_signins": true` を設定すると許可できます。その場合、サインイン情報はあなたのユーザーアカウントだけが読めることでのみ守られます。
- **サインアウト:** **ストア** から、1つのストアまたはすべてのストアについて行えます。そのストアの商品はライブラリから外れる(ダウンロードしたファイルは残ります)ので、コンピューターを共有しても2人の購入品が混ざりません。
- **以前のバージョンのサインイン情報**(1つの共有フォルダー、またはプログラムの隣の `.browser-profile`)は、初回起動時に自動でストアごとのフォルダーに分けられ、古いコピーは削除されます。

**1つのダウンロードフォルダーを2台のコンピューターで使う場合**(NASなど):各コンピューターのHoardは自分のキーで記録に封印するので、相手の変更を未確認として扱い、ストアのリンクをもう一度取得します。フォルダーを共有するには、一方のコンピューターのHoardのアプリデータフォルダーにある `integrity.key` を、もう一方の同じ場所にコピーしてください。

<a id="tags"></a>
## タグ

Hoardには2種類のタグがあります:

- **あなたのタグ:** 自分で作って商品につけるタグ。
- **おすすめのタグ:** いくつもの商品名に出てくる言葉(`FoxyHoodie v2` なら `foxy` と `hoodie`)。つなぎの言葉やバージョン番号は除かれます。

タグのつけ方:

- **1つの商品:** 商品を開き、**タグ** の下にタグを入力するか、おすすめをクリックして追加します。タグの横の×で外せます。追加したタグは、ほかのストアで持っている同じ商品のすべてのコピーにつきます。
- **複数の商品:** チェックボックスにチェックを入れるか、Ctrlクリック・Shiftクリックで選び(タッチ画面では **選択** を選んでからクリック、クリエイターなどで絞り込んでから **表示中をすべて選択** も使えます)、選択バーの **タグ** か右クリックで **タグを追加** または **タグを外す** を選びます。
- **タグの画面**(**タグ** ボタン)には、すべてのタグとおすすめが表示されます:
  - おすすめを **残す** と、その言葉が名前に入っているすべての商品(これから買うものも含む)につくあなたのタグになります。**非表示** にすると、おすすめに出なくなります。
  - タグの **名前を変更** できます。既存のタグと同じ名前にすると、2つが1つにまとまります。
  - **名前と一致させる** で、どのタグにもこの自動の一致をつけられます。**削除** でタグを削除します。

タグはHoardの非公開のアプリデータフォルダー(Windowsでは `%LOCALAPPDATA%\Hoard\tags.json`)に保存され、ライブラリとダウンロードで共有されます。片方でタグをつけると、もう片方でもついています。サイドバーからどのタグでも絞り込め、絞り込みは組み合わせられます。

<a id="offline"></a>
## オフライン

更新、サインイン、ダウンロード以外は、インターネットに接続していなくても使えます。更新のたびにすべての商品画像を保存するので、ライブラリ全体も検索も画像もオフラインで使え、書体もアプリに含まれています。ストアにつながらないときはHoardがそう伝え、保存したライブラリとダウンロードはそのまま残ります。

<a id="things-to-know"></a>
## 知っておいてほしいこと

- Hoardは非公式のツールで、Booth(pixiv)、Gumroad、Jinxxy、Payhip、itch.ioとは提携しておらず、承認も受けていません。あなた自身のアカウントの購入品を、あなた自身のサインインで読み込むだけです。
- ストアはWebサイトを変更します。変更されると、そのストアの読み込みが更新されるまで動かなくなることがあります。Payhipはすでに自動操作のブラウザーを確認しています。Hoardはあなたの手を借りてこれに対応します(確認を済ませられる見えるウィンドウ、または自分のブラウザーで保存したページ)。
- ダウンロードしても、アセットについてできることは変わりません。各クリエイターのライセンスと各ストアの規約に従ってください。

<a id="reporting"></a>
## 問題の報告と貢献

Issueやディスカッションは日本語でもかまいません。

- **バグと問題:** 不具合を見つけたら、何をして何が起きたかを書いて[バグ報告](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=bug_report.yml)を開いてください。ストアが正しく読み込まれない場合は、**ストア** でそのストアの問題の横にある **レポートを作成**(またはHoardの上部の **問題を報告**)を選び、保存されたレポートを添付してください。さらに詳しく調べるときは、`hoard-server debug <ストア>` でストアのページを保存できます(場所は[コマンドライン](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/コマンドライン)にあります。ソースからは `Hoard.bat debug <ストア>` または `./run.sh debug <ストア>`)。添付する前に、保存された中身を確認してください。これらのファイルには購入品が、スクリーンショットにはアカウント名が写ることがあります。
- **機能の要望:** 使い勝手を良くするアイデアがあれば、[機能の要望](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=feature_request.yml)を開いてください。
- **新しいストア:** ほかのストアに対応してほしい場合は、[ストア対応の要望](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=storefront_integration.yml)を送ってください。
- **ディスカッションとサポート:** 一般的な質問は[Discussions](https://github.com/Soloflighter1010/Hoard-Asset-Manager/discussions)でスレッドを立ててください。
- **翻訳:** 日本語の訳はAIの助けを借りて作りました。おかしいところがあれば[翻訳の修正](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml)で教えてください。訳は `hoard/web/i18n/ja.json` にあります。
- **セキュリティの問題:** [SECURITY.md](SECURITY.md)(英語)の方法で、非公開で報告してください。

## AIを使って作成

Hoardのコード、デザイン、ドキュメントの大部分は、メンテナーの指示とテストのもとでAIアシスタント(AnthropicのClaude)が書いたものです。それがあなたにとって何を意味するかは[AI-DISCLOSURE.md](AI-DISCLOSURE.md)(英語)で説明しています。日本語と韓国語の翻訳も、このページを含めてAIの助けを借りて作りました。Hoard自体はAIを使っておらず、あなたのデータがAIに送られることはありません。

<a id="developers"></a>
## 開発者向け

Hoardのしくみ(ストアの読み込み、サインイン、ローカルサーバーとその安全のルール、リリースの作り方)は[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)(英語)で説明しています。テストとリリースの手順は、wikiの[Development](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Development)と[Releasing](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Releasing)のページ(英語)にあります。開発者向けの詳細は[英語版のREADME](README.md#for-developers)をご覧ください。

<a id="legal"></a>
## 法的情報

- [LICENSE](LICENSE):MIT。Hoardは現状のまま、保証なしで提供され、作者はストアがあなたのアカウントに対して行うことに責任を負いません([上記](#no-liability)を参照)。
- [TERMS.md](TERMS.md):利用規約
- [PRIVACY.md](PRIVACY.md):プライバシーポリシー
- [COPYRIGHT.md](COPYRIGHT.md):著作権、名前とロゴ、サードパーティのソフトウェアとクレジット
- [SECURITY.md](SECURITY.md):セキュリティの問題の報告
- [CODE_SIGNING.md](CODE_SIGNING.md):コード署名のポリシー

法的文書は英語版が正式なものです。ロゴのファイルは `brand/` にあります。ロゴは「ヒープ」で、ストアごとの箱、プロジェクトの立方体の箱、いちばん上の金色の箱でできていて、`hoard/heap.py` が描きます。ワードマークはDela Gothic Oneからアウトライン化しているので、フォントをインストールする必要はありません。
