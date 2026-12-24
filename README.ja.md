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

<p align="center"><b>買ったアバターアセットも、それで作るプロジェクトも、ぜんぶひとつの場所に。</b><br>
Booth、Gumroad、Payhip、itch.ioで購入したものと自分で追加したファイルを、検索・絞り込み・保管ができるひとつのライブラリにまとめ、それで作るUnityプロジェクトも管理します。</p>

あのパーカー、買ったのはBoothでしたか、それともGumroad?クリエイターはアップデートしましたか?ファイルはまだ手元にありますか?
Hoardなら、タブを4つも開かずに答えが分かります。

> **このページとHoardの日本語訳は、AIの助けを借りて作りました。** 不自然な表現や誤りがあるかもしれません。見つけたら[翻訳の修正](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml)で教えてください。
>
> このページは英語版の[README](README.md)の翻訳です。内容が異なる場合は英語版が正しい情報です。Hoardのアプリ自体も日本語で使えます(**設定 › 外観 › 言語**、または初回セットアップの最初の画面で選べます)。

- **ライブラリ:** Booth、Gumroad、Payhip、itch.ioで持っているものを、検索・絞り込み・タグづけができる1つのページに。複数のストアで持っている商品も見つけます。(5.2.1から、HoardはJinxxyにアクセスしません。Jinxxyで手に入れたものはそのまま残り、新しい購入品は自分で追加します。[Jinxxy](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/ストア#jinxxy)を見てください。)
- **ダウンロード:** `<ストア>/<クリエイター>/<商品>` の整ったフォルダーにローカルコピーを保存し、クリエイターがファイルを更新したら最新に保ちます(Payhipは一覧表示のみで、ダウンロードはしません。下記参照)。
- **プロジェクト:** Creator CompanionやALCOMと同じ一覧の、自分のUnityプロジェクト。VRChatのテンプレートからライブラリの商品入りで作り、パッケージを更新し、バックアップし、Gitで履歴を残せます。
- アプリもサインインもタグもひとつだけ。オフラインでも使えます。

<p align="center">
<picture>
  <source srcset="site/img/library-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/library-dark.webp" width="49%" alt="Hoardのライブラリ:複数のストアの商品が画像タイルで並び、ストアのタブ、検索、種類ごとにまとまったタグがあります。">
</picture>
<picture>
  <source srcset="site/img/downloads-details-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/downloads-details-dark.webp" width="49%" alt="Hoardのダウンロードページ:タイルの横に商品の詳細が開き、ストア、使っているUnityプロジェクト、フォルダーを開くボタンと編集用コピーを作るボタンがあります。">
</picture>
<picture>
  <source srcset="site/img/project-details-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/project-details-dark.webp" width="49%" alt="Hoardのプロジェクト:Creator Companionの一覧にあるUnityプロジェクトと、その横にプロジェクトの詳細(サイズ、パッケージ、バックアップ、ブランチ)。">
</picture>
<picture>
  <source srcset="site/img/project-git-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/project-git-dark.webp" width="49%" alt="プロジェクトのソース管理タブ:ブランチ、ステージする変更、コミットメッセージの欄、履歴、リモート。">
</picture>
<picture>
  <source srcset="site/img/project-manage-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/project-manage-dark.webp" width="49%" alt="HoardでのUnityプロジェクトの管理:VRChatのパッケージと更新、選べるほかのバージョン、ライブラリから入れた商品とそれぞれが追加したフォルダー、Hoard for Unityが見つけたものがあります。">
</picture>
<picture>
  <source srcset="site/img/inside-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/inside-dark.webp" width="49%" alt="Unityパッケージの中身を見る:フォルダーとファイルを、展開せずに表示します。">
</picture>
<picture>
  <source srcset="site/img/sets-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/sets-dark.webp" width="49%" alt="セットのタブ:商品の画像を並べた大きなタイルのセットと、BoothとGumroadから読み込んだほしい物リスト。">
</picture>
<picture>
  <source srcset="site/img/wishlist-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/wishlist-dark.webp" width="49%" alt="HoardでのBoothのほしい物リスト:各商品と価格、前より安くなった商品は前の価格に取り消し線がつき、購入リンクがあります。">
</picture>
<picture>
  <source srcset="site/img/mix-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/mix-dark.webp" width="49%" alt="組み合わせ:衣装のタグからランダムに選んだアバターとコーディネート。それぞれに「残す」、「選び直す」と「セットにする」があります。">
</picture>
<picture>
  <source srcset="site/img/local-add-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/local-add-dark.webp" width="49%" alt="ローカルに追加する画面:フォルダーかファイル、名前、作った人と対象、そしてHoardにコピーするかその場所のまま一覧に入れるかの選択。">
</picture>
</p>

<sub>ライブラリ、ダウンロードの商品の詳細、プロジェクトの詳細・ソース管理・パッケージ、中身を見る、セット、ほしい物リスト、組み合わせ、自分のものの追加の画面です。メンテナー自身のライブラリにある実際の商品を、クリエイターの画像とともに表示しています。<a href="https://hoard.furryup.link/credits.html">それぞれの作者と入手先</a>。素敵な作品をありがとうございます。</sub>

インストールからトラブル解決まで、すべてのガイドは**[wiki](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/ホーム)**にあります(日本語。[英語版](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki)もあります)。

---

## 📖 目次
- [インストール(Windows)](#install-windows)
- [インストール(macOS・Linux)](#install-macos-linux)
- [Hoardの使い方](#using-hoard)
- [UnityでHoardを使う](#hoard-in-unity)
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

<a id="install-windows"></a>
**まずはブラウザーで試せます:** [Hoardを試す](https://hoard.furryup.link/demo/)では、本物の商品のライブラリーと仮のサインインで、Hoard自身の画面を動かせます(英語)。そこで何をしても、ブラウザーの外には出ません。

## インストール(Windows)

Hoard 5.1、またはbeta 6より前の5.2.0 betaを使っている場合、そのHoardは別の作り方で作られているため、このHoardへ自分でアップデートできません。先にアンインストールしてください(方法は[Hoardのインストール](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Hoardのインストール#新しいhoardに移る)にあります)。ライブラリ、設定、サインインはそのまま残ります。それより新しいHoardを使っている場合は、アップデートするだけです(下を参照)。

1. [最新リリース](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest)から **`Hoard-<バージョン>-windows-setup.exe`** をダウンロードして実行します。自分のアカウントだけにインストールされ、管理者の確認は出ません。スタートメニューにHoardが追加されます。
2. リリース直後はしばらく **「WindowsによってPCが保護されました」** と表示されることがあります。Hoardはコード署名されています(**詳細情報**を選ぶと、発行元としてHoardのメンテナーが表示されます)が、新しい発行元はまずMicrosoftの信頼を得る必要があります。[CODE_SIGNING.md](CODE_SIGNING.md)(英語)をご覧ください。**実行**を選んでください。ダウンロードがこのプロジェクトのGitHubビルドから来たものか確かめるには:`gh attestation verify Hoard-<バージョン>-windows-setup.exe -R Soloflighter1010/Hoard-Asset-Manager`
3. スタートメニューから **Hoard** を開きます。専用のウィンドウで開きます。短いセットアップアシスタントが、言語、使いやすさ(文字の大きさ、ディスレクシア向けフォント、間隔、色、動き)、使うストア、各ストアへのサインイン、Payhipのショップ、ダウンロードの保存先を順番に案内します。**設定** の **Hoardをもう一度セットアップ** からいつでもやり直せます。ライブラリを読み込んだあとは、短いツアーがあなた自身のものを使ってほかにできることを紹介します(**設定** の **ツアーを見る** からいつでも)。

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

- **同期**(右上)は、使っている各ストアから持っているものを読み込み、新しいものをまとめてダウンロードします。進み具合が表示され、**停止** で安全に一時停止できます。
- **ストア**(右上):専用のブラウザーウィンドウで、各ストアに一度だけサインインします。**更新** で購入したものを読み込みます。**ダウンロード** でそのストアの新しいものをすべてローカルに保存し、**新しいものをダウンロード** ですべてのストアをまとめて行います。
- **ページを取り込む**(**ストア** 内)は、いつものブラウザーで保存したライブラリページ(Ctrl+S、「ウェブページ、単一ファイル」)を代わりに読み込みます。何件でも一度に選べ、フォルダーごとでも、ウィンドウにドロップしてもかまいません。ストアに更新をブロックされたときや、そこにサインインしたくないときに便利です。
- **ライブラリ** には持っているものすべてが表示されます。商品を開くと、詳細の確認、タグづけ、ストアのページを開く、**ダウンロード** ができます。すでに持っているものには **ディスク上** と表示され、ダウンロードへのリンクと、画像に小さなダウンロードの印がつきます。左の **ダウンロード済み** と **未ダウンロード** でそれだけを表示できます。
- **タスク** には、実行中のもの、順番待ちのもの、終わったものが進み具合とともに表示されます。ほかの作業中に何かを始めても、断られずに順番待ちに入ります。タスクから外すこともできます。
- **タグ**、**ストア**、**設定** は、動かしたりサイズを変えたりできるウィンドウで開き、並べて開いておけます。設定は変えるとすぐに保存されます。
- **ダウンロード** には、コンピューターにあるものがファイル、サイズ、フォルダーとともに表示されます。**新しいものをダウンロード** で新しいものや更新されたものを取得し、進み具合が表示されます。**停止** で安全に一時停止し、次回続きから再開します。**アップデートを確認**(**アップデート** 内)は、ダウンロードした後にクリエイターが追加・変更したものを、何もダウンロードせずに一覧にします。そのあと1つずつ **アップデート** するか、**すべてアップデート** します。**中身を見る**(商品のファイル一覧で `.unitypackage` や `.zip` の横)は、何も展開せずに、中のファイルをフォルダーごとに、Unityが保存しているプレビューとともに表示します。`.zip` なら、中の各Unityパッケージの中身も見られます。**必要なもの**(商品の詳細)には、そのパッケージが使っていて中に入っていないものが表示されます。lilToon、Poiyomi、Modular Avatarなどのシェーダーやツールと、ほかの商品(素体など)のファイルも使っているかどうかです。アップデートでファイルが置き換わると、古いものは残ります(**以前のバージョン**、**元に戻す** で戻せます)。**セット** で一緒に使う商品(素体、衣装、シェーダー)をまとめると、Hoard for Unityでまとめてインポートできます。
- **バックアップ**(**設定** 内)は、設定、タグ、セット、選んだ内容、ライブラリの一覧(サインインやキーは入りません)を1つのファイルに保存し、保管や別のコンピューターへの引っ越しに使えます。そこから戻すこともできます。
- **Payhip** は一覧表示のみで、ダウンロードはしません。Payhipで買ったものすべてを、各商品のダウンロードページとともに表示します。ファイルはPayhipでご自身でダウンロードしてください。Payhipは購入品を、購入したショップごとに1つのライブラリページで保管しています。いちばん簡単なのは、各ショップのライブラリページ(全ページ)を保存してまとめて取り込む方法です。まだ追加していないショップは、確認すると追加されます。または **設定** の **Payhipのショップ** にショップを追加して(アドレスは購入時のメールに載っています)更新してください。Payhipは自動操作のブラウザーを確認するため、確認を済ませられるウィンドウが開きます。
- **itch.io** は、itch.io公式アプリと同じく、パスワードの代わりにAPIキーでサインインします(itch.ioのWebサイトは自動操作のブラウザーでのサインインを許可していません)。**ストア** のitch.ioの行で **APIキーを追加** を選ぶと、Hoardがキーの作り方を案内し、itch.ioで確認して、OSで保護して保存します。そのあと、itch.ioのライブラリにあるもの(購入したもの、バンドルや「価格は自由」のページで受け取ったもの)をすべて読み込んでダウンロードし、各ファイルをitch.ioのチェックサムと照合します。2.5.0より前にHoardを設定した場合は、先に **設定** でitch.ioをオンにしてください。ゲームのビルド(クリエイターがWindows、macOS、Linux、Android用としたファイル)は、**設定** でゲームのビルドのスキップをオフにしない限りスキップされるので、ゲームの入ったライブラリでもドライブがいっぱいになりません。
- **保存したパスワードなしでサインインする:** Hoardのウィンドウは専用のブラウザーなので、いつものブラウザーに保存したパスワードは使えません。アシスタントが、Chrome、Edge、Firefox、Safari、パスワードマネージャーでパスワードを見つけてコピーする方法を案内します。ストアからサインインや確認のリンクがメールで届いたら、クリックせずにアシスタントに貼り付けると、Hoardのウィンドウで開きます。
- **アーカイブ、削除済み、非表示**(左側):商品を開くか、**選択** で複数選んで、じゃまな古い商品を **アーカイブ**(Gumroadでアーカイブした購入品もここから始まります)、関係ないものを **削除**(更新してもライブラリに戻りません。**削除済み** から完全に削除できます)、またはPINで守って **非表示** にできます。非表示のものは、そのブラウザーでロックを解除するまで、ダウンロードも含めどこにも表示されません。これはプライバシー用の目隠しで、暗号化ではありません。ディスク上のファイルは普通のファイルのままです。PINを決めると、Hoardが6つの復元ワードを一度だけ表示します。書き留めておいてください。非表示のものを失わずにPINをリセットするために必要です。
- **設定** では、ダウンロードの保存先(選ばなければドキュメント内の `Hoard` フォルダー)、含めるストア、ストアのサインインに使うブラウザー(選ばなければMicrosoft Edge)、表示する言語を選べます。
- **タグ** はどちらの画面でも同じように使えます。下の[タグ](#tags)をご覧ください。

<a id="hoard-in-unity"></a>
## UnityでHoardを使う

**Hoard for Unity** は、HoardがダウンロードしたものをUnityエディターに持ち込みます。**Hoard › Open Hoard**(Unityのメニューバーにある専用のメニュー)を開くと、サムネイルつきでダウンロードを検索し、開いているプロジェクトにすでに入っている商品を確認し(各 `.unitypackage` 内のアセットのGUIDから読み取ります)、Unity自身のインポート画面で **Import** できます。もう一度ダウンロードする必要はありません。商品が `.zip` に入っている場合(Boothの商品によくあります)も、その `.zip` の下に表示され、**Import** でそのパッケージだけを展開して同じ画面を開きます。そのプロジェクトにないもの(シェーダーやツール)が必要な商品は、それを表示し、**Import** の前に確認します。Hoardのカタログを読むだけで、Hoardの封印を確認し、エディター専用なので、アップロードするものには何も入りません。(Hoard for Unityの画面は今のところ英語です。)

VRChat Creator Companionで追加するには、[HoardのWebサイト](https://hoard.furryup.link/#unity)を開いて **Add to VCC** を選ぶか、**Settings › Packages › Add Repository** を開いて `https://hoard.furryup.link/index.json` を貼り付けます。そのあと、プロジェクトに **Hoard** を追加します。VCCを使わない場合は、[Releases](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases?q=unity-v&expanded=true)ページのリリース(「Hoard for Unity ...」、タグ `unity-v...`)から `.unitypackage` をインポートしてください。詳しくは[Packages/soloflighter.hoard/README.md](Packages/soloflighter.hoard/README.md)(英語)をご覧ください。

スクリプトやデスクトップのないコンピューター向けに、すべての機能はコマンドラインからも使えます:[docs/COMMAND-LINE.md](docs/COMMAND-LINE.md)(英語)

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

各ストアには、Hoard専用のブラウザーウィンドウ(いつものブラウザーではありません)で一度だけサインインします。ライブラリとダウンロードで共有するので、サインインは一度で済みます。ストアごとに1つのフォルダーで、ここに保存されます:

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
