<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="brand/logo-dark.svg">
    <img src="brand/logo-light.svg" alt="Hoard" width="300">
  </picture>
</p>

<p align="center"><a href="README.md">English</a> · <a href="README.ja.md">日本語</a> · <b>한국어</b> · <a href="README.pt-BR.md">Português (Brasil)</a></p>

<p align="center">
  <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest"><img src="https://img.shields.io/github/v/release/Soloflighter1010/Hoard-Asset-Manager?style=for-the-badge&logo=github" alt="최신 릴리스"></a>
  <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases"><img src="https://img.shields.io/github/downloads/Soloflighter1010/Hoard-Asset-Manager/total?style=for-the-badge&color=blue" alt="다운로드 수"></a>
  <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/stargazers"><img src="https://img.shields.io/github/stars/Soloflighter1010/Hoard-Asset-Manager?style=for-the-badge&color=yellow" alt="스타"></a>
  <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues"><img src="https://img.shields.io/github/issues/Soloflighter1010/Hoard-Asset-Manager?style=for-the-badge&color=orange" alt="이슈"></a>
  <a href="https://hoard.furryup.link/"><img src="https://img.shields.io/badge/VCC-Supported-00a896?style=for-the-badge&logo=unity" alt="VCC 지원"></a>
  <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/LICENSE"><img src="https://img.shields.io/github/license/Soloflighter1010/Hoard-Asset-Manager?style=for-the-badge" alt="라이선스"></a>
</p>

<p align="center"><b>가진 아바타 에셋을 모두, 찾기 쉬운 한 무더기로.</b><br>
늘 쓰던 폴더를 Hoard에 알려 주기만 하세요. 안에 든 것을 그림, 검색, 태그가 있는 라이브러리 하나로 보여 주고, 그걸 쓰는 Unity 프로젝트도 나란히 관리해요. 파일은 지금 있는 곳에 그대로 있어요.</p>

그 후드티, 분명히 어딘가에 있죠. 어느 드라이브의, 어느 폴더의, 어느 zip 안에요. 몇 버전이죠? 어떤 아바타용이었죠?
Hoard가 있으면 폴더를 다섯 개나 열지 않아도 답을 알 수 있어요.

> **이 페이지와 Hoard의 한국어 번역은 AI의 도움을 받아 만들었어요.** 어색한 표현이나 잘못된 곳이 있을 수 있어요. 찾으면 [번역 수정](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml)으로 알려 주세요.
>
> 이 페이지는 영어 [README](README.md)의 번역이에요. 내용이 다르면 영어판이 맞는 정보예요. Hoard 앱도 한국어로 쓸 수 있어요(**설정 › 모양 › 언어**, 또는 처음 설정할 때 첫 화면에서 고를 수 있어요).

- **로컬:** 이미 가진 폴더와 파일을 추가하세요. Hoard는 지금 있는 곳 그대로 목록에 올려요. 원하면 Hoard가 사본을 가지고 있게 할 수도 있어요. 그림, 만든 사람, 메모를 붙이고 폴더로 정리하세요.
- **동기화 폴더:** 넣기만 하면 Hoard에 들어와요. 컴퓨터의 오른쪽 클릭 메뉴에도 **Hoard에 추가**가 생겨요.
- **바로 찾기:** 이름, 제작자, 태그, 파일 이름으로 검색해요. `.unitypackage`나 `.zip`은 풀지 않고도 안을 볼 수 있어요.
- **프로젝트:** Creator Companion, ALCOM과 같은 목록의 내 Unity 프로젝트. 패키지, 백업, Git 기록까지 관리해요. [Hoard for Unity](#hoard-in-unity)와 [Hoard for Blender](#hoard-in-blender)로 두 에디터 안에서도 내 파일을 쓸 수 있어요.
- **스토어는 쓰고 싶을 때만:** Booth, Gumroad, Payhip, itch.io에서 산 것을 목록으로 보고, 다운로드하고, 최신으로 유지할 수도 있어요. 어디에도 로그인하지 않아도 Hoard를 쓸 수 있어요.

무료 오픈 소스이고, 내 컴퓨터에서 돌아가며, 오프라인에서도 돼요.

<p align="center">
<picture>
  <source srcset="site/img/local-folders-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/local-folders-dark.webp" width="99%" alt="Hoard의 로컬: 아바타, 의상, 월드처럼 직접 만든 폴더가 안에 든 상품 그림이 담긴 큰 타일로 나오고, 옆에 다른 상품이 제작자 이름과 함께 있어요.">
</picture>
<picture>
  <source srcset="site/img/local-add-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/local-add-dark.webp" width="49%" alt="내 것 추가: 폴더를 고른 모습. Hoard가 안에서 무엇을 찾았는지 알려 주고, 파일을 지금 있는 곳에 그대로 둘지 Hoard로 복사할지 고를 수 있어요.">
</picture>
<picture>
  <source srcset="site/img/inside-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/inside-dark.webp" width="49%" alt="Unity 패키지 내용 보기: 풀지 않고 읽은 폴더와 파일.">
</picture>
<picture>
  <source srcset="site/img/library-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/library-dark.webp" width="49%" alt="Hoard 라이브러리: 여러 스토어의 상품이 이미지 타일로 나오고, 스토어 탭, 검색, 종류별로 묶인 태그가 있어요.">
</picture>
<picture>
  <source srcset="site/img/downloads-details-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/downloads-details-dark.webp" width="49%" alt="타일 옆에 열린 상품 상세: 스토어, 이 상품을 쓰는 Unity 프로젝트, 폴더를 여는 버튼과 편집용 사본을 만드는 버튼.">
</picture>
<picture>
  <source srcset="site/img/project-manage-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/project-manage-dark.webp" width="49%" alt="Hoard에서 Unity 프로젝트 관리: VRChat 패키지와 그 업데이트, 라이브러리에서 넣은 상품과 각각 추가한 폴더.">
</picture>
<picture>
  <source srcset="site/img/sets-light.webp" media="(prefers-color-scheme: light)">
  <img src="site/img/sets-dark.webp" width="49%" alt="세트 탭: 상품 그림으로 된 큰 타일의 세트와, Booth와 Gumroad에서 읽은 위시리스트.">
</picture>
</p>

<sub>로컬, 내 것 추가, 내용 보기, 라이브러리, 상품 상세, Unity 프로젝트, 세트예요. 관리자 본인의 라이브러리에 있는 실제 상품이고, 그림은 제작자의 것이에요. <a href="https://hoard.furryup.link/ko/credits.html">누가 만들었고 어디서 구할 수 있는지</a>. 만들어 주셔서 고마워요.</sub>

설치부터 문제 해결까지 모든 안내는 **[위키](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/홈)**에 있어요(한국어).

---

## 📖 목차
- [설치 (Windows)](#install-windows)
- [설치 (macOS, Linux)](#install-macos-linux)
- [Hoard 사용법](#using-hoard)
  - [이미 가진 것 추가하기](#add-yours)
  - [동기화 폴더와 Hoard에 추가](#sync-folder)
  - [다시 찾기](#find)
  - [산 것도 가져오기](#stores)
- [Unity에서 Hoard 쓰기](#hoard-in-unity)
- [Blender에서 Hoard 쓰기](#hoard-in-blender)
- [에셋 매니페스트](#asset-manifests)
  - [매니페스트가 있는 것 추가하기](#manifest-add)
  - [매니페스트 만들기](#manifest-make)
  - [브라우저 확장 프로그램](#extension)
- [Jinxxy: 바뀐 점과 목록 되돌리기](#jinxxy)
- [백업](#backups)
- [Hoard가 나를 지키는 방법](#keeping-you-safe)
- [로그인 정보](#sign-ins)
- [태그](#tags)
- [오프라인](#offline)
- [알아 두면 좋은 것](#things-to-know)
- [문제 신고와 기여](#reporting)
- [개발자용](#developers)
- [법적 정보](#legal)

---

**먼저 브라우저에서 써 보기:** [Hoard 써 보기](https://hoard.furryup.link/demo/ko/)에서는 실제 상품이 든 라이브러리와 가짜 로그인으로 Hoard의 화면을 그대로 써 볼 수 있어요. 거기서 한 일은 브라우저 밖으로 나가지 않아요.

이 페이지는 최신 릴리스에 대한 설명이에요. **6.0 베타**라고 적힌 것은 지금은 [6.0 베타](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases)에만 있어요.

<a id="install-windows"></a>
**먼저 브라우저에서 써 보세요:** [Hoard 체험](https://hoard.furryup.link/demo/ko/)에서는 실제 상품 라이브러리와 가짜 로그인으로 Hoard의 화면을 그대로 써 볼 수 있어요. 거기서 무엇을 해도 브라우저 밖으로 나가지 않아요.

## 설치 (Windows)

Hoard 5.1이나 beta 6보다 앞선 5.2.0 beta에서 옮겨 오나요? 그 Hoard는 다른 방식으로 만들어져서 이 Hoard로 스스로 업데이트할 수 없어요. 먼저 제거하세요(방법은 [Hoard 설치](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Hoard-설치#새-hoard로-옮기기)에 있어요). 라이브러리, 설정, 로그인은 그대로 남아요. 그보다 새로운 Hoard를 쓰고 있다면 업데이트만 하면 돼요(아래 참고).

1. [최신 릴리스](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest)에서 **`Hoard-<버전>-windows-setup.exe`**를 다운로드해서 실행하세요. 내 계정에만 설치되고, 관리자 확인 창은 뜨지 않아요. 시작 메뉴에 Hoard가 추가돼요.
2. 릴리스 직후에는 한동안 **"Windows의 PC 보호"** 창이 뜰 수 있어요. Hoard는 코드 서명이 되어 있지만(**추가 정보**를 고르면 게시자로 Hoard 관리자가 나와요), 새 게시자는 먼저 Microsoft의 신뢰를 쌓아야 해요. [CODE_SIGNING.md](CODE_SIGNING.md)(영어)를 보세요. **실행**을 고르세요. 다운로드한 파일이 이 프로젝트의 GitHub 빌드에서 왔는지 확인하려면: `gh attestation verify Hoard-<버전>-windows-setup.exe -R Soloflighter1010/Hoard-Asset-Manager`
3. 시작 메뉴에서 **Hoard**를 여세요. 전용 창에서 열려요. 짧은 설정 도우미가 언어, 쓰기 쉽게 하는 설정(글자 크기, 난독증용 글꼴, 간격, 색, 움직임), 파일 저장 위치, 쓰는 스토어(있다면)를 차례로 안내해요. **설정**의 **Hoard 다시 설정**에서 언제든 다시 할 수 있어요. 짧은 둘러보기가 내 것으로 그 밖에 할 수 있는 것을 보여 줘요(**설정**의 **둘러보기**에서 언제든).

**업데이트:** **설정**의 **Hoard 업데이트**에서 **지금 확인**을 고르고, 새 버전으로 **업데이트**를 고르세요. Hoard가 닫히고, 창이 새 버전을 다운로드해서 Hoard 자신의 키로 서명된 경우에만 남기고, 설치한 뒤 Hoard를 다시 열어요. (**업데이트 자동 확인**으로 새 버전이 나왔을 때 알려줘요.) 새 설치 파일을 직접 지금의 Hoard 위에 실행해도 돼요. 설정, 라이브러리, 로그인, 태그는 `%LOCALAPPDATA%\Hoard`에, 다운로드는 다운로드 폴더에 있어요. 설치, 업데이트, 제거는 프로그램 자신의 파일만 건드려요.

Hoard 창은 Microsoft Edge WebView2를 써요(Windows 11에 포함되어 있고, Windows 10에서도 자동으로 최신으로 유지돼요).

<a id="install-macos-linux"></a>
## 설치 (macOS, Linux)

- **macOS 11 이상:** [Releases](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases)에서 `Hoard-<버전>-macos-apple-silicon.dmg`(M 시리즈 Mac) 또는 `Hoard-<버전>-macos-intel.dmg`를 다운로드해서 열고, Hoard를 **응용 프로그램**으로 끌어다 놓으세요. 아직 Apple 서명이 없어서 처음에는 열리지 않아요. **완료**를 고른 뒤 **시스템 설정 › 개인정보 보호 및 보안 › 그래도 열기**를 고르세요.
- **Linux (x86_64):** AppImage(`Hoard-<버전>-linux-x86_64.AppImage`: 실행할 수 있게 만든 뒤 여세요), Debian과 Ubuntu용 `.deb`(`Hoard-<버전>-linux-amd64.deb`), 또는 Flatpak(`Hoard-<버전>-linux-x86_64.flatpak`: 소프트웨어 센터로 열거나 `flatpak install --user Hoard-<버전>-linux-x86_64.flatpak`을 실행하세요. [Flathub](https://flathub.org/setup)의 GNOME 런타임을 쓰고, 예전 Hoard의 Flatpak 위에 덮어 설치돼요).

모두 Hoard 전용 창에서 열려요. Mac 앱, AppImage, .deb는 Windows처럼 스스로 업데이트해요. Flatpak은 새 `.flatpak`을 같은 방법으로 설치해서 업데이트해요(어떤 파일인지는 **설정 › Hoard 업데이트**에 나와요). 자세한 내용: [Hoard 설치](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Hoard-설치)

**소스에서 (어떤 OS든):** [Python 3.10 이상](https://www.python.org/downloads/)을 설치하고, `Hoard-<버전>.zip`을 다운로드해서 압축을 푼 뒤 `Hoard.bat`(Windows) 또는 `./run.sh`를 실행하세요. 전용 Python 환경을 만들고(모든 패키지를 미리 기록된 지문과 맞춰 봐요) Hoard를 열어요.

**Hoard 1.x에서 옮겨 오나요?** 로그인과 태그는 자동으로 넘어와요. 라이브러리 목록과 다운로드 폴더는 설정 도우미에서 1.x를 실행하던 폴더를 고르면 옮겨져요.

<a id="using-hoard"></a>
## Hoard 사용법

<a id="add-yours"></a>
### 이미 가진 것 추가하기

1. 위쪽 막대에서 **로컬**을 열고 **내 것 추가**를 고르세요.
2. 폴더나 파일을 고르거나, Hoard 창에 끌어다 놓으세요(폴더 끌어다 놓기는 **6.0 베타**).
3. 무엇인지 고르세요. 상품 하나인지, 안에 든 폴더마다 상품 하나씩인지요. 제작자별 폴더 안에 상품을 넣어 두었다면 제작자 이름도 거기서 가져와요.
4. 파일을 지금 있는 곳에 그대로 둘지, Hoard가 사본을 가지고 있게 할지 고르세요. 그대로 두면 Hoard는 읽기만 해요. 폴더 안의 무엇도 옮기거나, 이름을 바꾸거나, 고치지 않아요.

상품마다 안에 든 그림이나 직접 고른 그림이 타일에 나와요. **편집...**에서 이름, 만든 사람, 메모, 스토어 페이지를 바꿀 수 있어요. 여러 개를 골라 오른쪽 클릭하면 로컬의 **폴더**(예를 들어 아바타마다 하나씩)에 넣을 수 있어요.

추가한 폴더의 내용을 바꾸면 몇 분 뒤 저절로 반영돼요(**6.0 베타**. 그전 버전에서는 상세에서 **다시 검사**를 고르세요).

다른 도구에서 옮겨 오나요? **설정**에서 [KonoAsset](https://github.com/siloneco/KonoAsset)이나 [BB's Library Manager](https://github.com/BunBnnuy/BBLM)에 있는 것을 태그, 그림과 함께 가져올 수 있어요. Hoard는 그 폴더를 읽기만 해요.

<a id="sync-folder"></a>
### 동기화 폴더와 Hoard에 추가

동기화 폴더는 Hoard가 지켜보는 폴더예요. 거기에 넣은 것은 저절로 로컬에 추가돼요. 폴더는 지금 있는 곳 그대로 목록에 오르고, 파일은 복사돼요.

- **만들기:** 로컬에서 **동기화 폴더 설정**을 고르거나(**6.0 베타**), **설정**의 **로컬 동기화 폴더**에서 폴더를 고르세요. Hoard가 켜져 있는 동안 몇 분마다 안을 봐요. 로컬의 **동기화 폴더 새로 고침**을 누르면 바로 봐요(**6.0 베타**).
- **Hoard에 추가:** 동기화 폴더가 있으면 컴퓨터의 어떤 파일이나 폴더든 오른쪽 클릭해서 **Hoard에 추가**를 고를 수 있어요. Windows 11에서는 **추가 옵션 표시** 안에, Mac에서는 **빠른 동작** 안에 있어요. Linux에서는 GNOME 파일(**스크립트** 안), Dolphin, Nemo에서 돼요. 설정에서 끌 수 있어요.

자세한 내용은 위키의 [내 패키지](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/내-패키지)에 있어요.

<a id="find"></a>
### 다시 찾기

- **검색**은 이름, 제작자, 태그, 상품 안의 파일 이름으로 찾아요. 왼쪽 필터는 함께 쓸 수 있어요.
- **내용 보기**는 `.unitypackage`나 `.zip` 안을 풀지 않고 폴더별로, Unity가 저장해 둔 미리보기와 함께 보여 줘요.
- **필요한 것**에는 상품의 패키지가 쓰지만 안에 들어 있지 않은 것이 나와요. lilToon, Poiyomi, Modular Avatar 같은 셰이더와 도구, 아바타 본체처럼 다른 상품에 있는 파일이에요.
- **[태그](#tags)**는 직접 만들어요. 상품 이름에서 뽑은 추천도 있어요.
- **세트**는 아바타, 의상, 셰이더처럼 함께 쓰는 것을 묶어요. Hoard for Unity에서 한 번에 가져올 수 있고, 무엇이 들었고 어디서 사는지 보여 주는 짧은 링크로 공유할 수도 있어요.
- **디스크 공간**은 자리를 많이 차지하는 것과 두 번 가진 것을 보여 줘요.
- **보관**, **삭제**, **숨기기**로 방해되는 것을 치울 수 있어요. **숨기기**는 PIN으로 가리지만, 사생활 가리개일 뿐 암호화가 아니에요. PIN을 정하면 Hoard가 복구 단어 6개를 한 번만 보여 줘요. 잊어버린 PIN을 재설정하는 방법이니 꼭 적어 두세요.

자세한 내용은 위키의 [라이브러리](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/라이브러리), [다운로드](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/다운로드), [세트](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/세트), [프로젝트](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/프로젝트)에 있어요.

<a id="stores"></a>
### 산 것도 가져오기

이 부분은 쓰고 싶을 때만 하면 돼요. Booth, Gumroad, Payhip, itch.io에서 산다면 Hoard가 구매한 것을 **라이브러리**에 목록으로 보여 주고, `<스토어>/<제작자>/<상품>`으로 깔끔하게 정리된 폴더에 사본을 저장할 수 있어요.

1. **스토어**를 열고, 쓰는 스토어마다 전용 브라우저 창에서 한 번만 로그인하세요.
2. **동기화**를 고르세요. 가진 것을 읽은 다음 새로운 것을 다운로드해요. **중지**로 안전하게 멈출 수 있어요.
3. **업데이트 확인**은 다운로드한 뒤 제작자가 바꾼 것을 목록으로 보여 주고, **업데이트**로 받아요. 바뀐 파일의 이전 것은 **이전 버전**에 남아요.

| 스토어 | Hoard가 하는 일 |
|---|---|
| **Booth**, **Gumroad** | 가진 것을 목록으로 보여 주고, 다운로드하고, 업데이트가 있으면 알려 줘요 |
| **itch.io** | 똑같아요. 비밀번호 대신 API 키를 써요. **스토어**의 **API 키 추가**가 만드는 곳을 알려 줘요 |
| **Payhip** | 가진 것을 상품마다 다운로드 페이지와 함께 목록으로 보여 줘요. 파일은 Payhip에서 직접 다운로드하세요 |
| **Jinxxy** | 5.2.1부터 아무것도 하지 않아요. Jinxxy가 허용하지 않기 때문이에요. 평소 브라우저로 다운로드해서 [로컬에 추가](#add-yours)하세요 |

- **로그인하고 싶지 않다면** 평소 브라우저에서 라이브러리 페이지를 저장(Ctrl+S, "웹페이지, 단일 파일")해서 Hoard에 끌어다 놓거나, **스토어**의 **페이지 가져오기**를 쓰세요.
- **저장해 둔 비밀번호**는 Hoard 전용 브라우저 창에는 없어요. 로그인 도우미가 Chrome, Edge, Firefox, Safari, 비밀번호 관리자에서 찾는 방법을 알려 줘요.

자세한 내용은 위키의 [스토어](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/스토어)에 있어요.

나머지는 **설정**에 있어요. 파일 저장 위치, 테마, 글자 크기, 난독증 친화 글꼴, 언어(English, 日本語, 한국어, 6.0 베타에서는 Português도) 같은 것들이에요. 스크립트나 데스크톱이 없는 컴퓨터를 위해 모든 기능을 명령줄에서도 쓸 수 있어요: [docs/COMMAND-LINE.md](docs/COMMAND-LINE.md)(영어)

<a id="hoard-in-unity"></a>
## Unity에서 Hoard 쓰기

**Hoard for Unity**는 Hoard가 다운로드한 것을 Unity 에디터로 가져와요. **Hoard › Open Hoard**(Unity 메뉴 막대에 있는 전용 메뉴)를 열면 썸네일과 함께 다운로드를 검색하고, 열린 프로젝트에 이미 들어 있는 상품을 확인하고(각 `.unitypackage` 안의 에셋 GUID로 읽어요), Unity 자체 가져오기 창으로 **Import**할 수 있어요. 다시 다운로드할 필요가 없어요. 상품이 `.zip`에 들어 있어도(Booth 상품에 많아요) 그 `.zip` 아래에 나오고, **Import**는 그 패키지만 풀어서 같은 창을 열어요. 이 프로젝트에 없는 것(셰이더나 도구)이 필요한 상품은 그걸 알려 주고, **Import** 전에 물어봐요. Hoard의 카탈로그를 읽기만 하고, Hoard의 봉인을 확인하며, 에디터 전용이라 업로드하는 것에는 아무것도 들어가지 않아요. (Hoard for Unity 화면은 아직 영어예요.)

VRChat Creator Companion에서 추가하려면 [Hoard 웹사이트](https://hoard.furryup.link/ko/#unity)를 열고 **VCC에 추가**를 고르거나, **Settings › Packages › Add Repository**에서 `https://hoard.furryup.link/index.json`을 붙여 넣으세요. 그다음 프로젝트에 **Hoard**를 추가하세요. VCC 없이 쓰려면 [Releases](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases?q=unity-v&expanded=true) 페이지의 릴리스("Hoard for Unity ...", 태그 `unity-v...`)에서 `.unitypackage`를 가져오세요. 자세한 내용은 [Packages/soloflighter.hoard/README.md](Packages/soloflighter.hoard/README.md)(영어)에 있어요.

<a id="hoard-in-blender"></a>
## Blender에서 Hoard 쓰기

**Hoard for Blender**는 Blender 4.0 이상용 애드온이에요. 3D 뷰의 사이드바(**N**)에 있는 **Hoard** 탭에 다운로드한 것이 그림과 함께 나와요. 상품을 고르면 `.zip`이나 `.unitypackage` 안까지 포함해 모델, `.blend` 파일, 이미지가 보이고, **가져오기**로 그것만, 또는 체크한 모델을 한꺼번에 꺼낼 수 있어요. Unity 패키지의 모델은 Unity 머티리얼이 쓰는 텍스처와 함께 들어와요.

[Hoard 웹사이트](https://hoard.furryup.link/ko/#blender)에서 **Hoard for Blender 받기**를 고르고, `.zip`을 Blender로 끌어다 놓으세요. 쓰는 방법과 업데이트하는 방법은 [Hoard for Blender 사용법](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Hoard-for-Blender-사용법)에 있어요.

<a id="asset-manifests"></a>
## 에셋 매니페스트

에셋 매니페스트는 제작자가 파는 폴더나 zip의 맨 위에 넣는 `asset-manifest.json`이라는 작은 파일이에요. 상품의 이름, 만든 사람, 버전, 맞는 아바타, 필요한 것이 적혀 있어요. Hoard가 그걸 읽으니 아무도 직접 입력하지 않아도 되고, 다른 도구도 같은 파일을 읽을 수 있어요. 형식은 공개되어 있어요: [docs/ASSET-MANIFEST.md](docs/ASSET-MANIFEST.md)(영어)

<a id="manifest-add"></a>
### 매니페스트가 있는 것 추가하기

Hoard는 **6.0 베타**부터 에셋 매니페스트를 읽어요.

1. **로컬**에서 **내 것 추가**를 고르고, 상품의 폴더나 zip을 고르세요. (창에 끌어다 놓거나 동기화 폴더에 넣어도 돼요.)
2. 이름, 만든 사람, 그림, 태그, 스토어 페이지 링크가 매니페스트에서 채워져요. 직접 입력한 것이 있으면 그게 먼저예요.
3. 상세에 **Hoard ready**가 나오고, 버전과 필요한 것, 그중 이미 가진 것을 알려 줘요.

잘못된 곳이 있는 매니페스트는 쓰지 않고, 상품은 평소처럼 추가돼요. 무엇이 잘못됐는지는 `hoard-server manifest <폴더나 zip>`이 알려 줘요. Hoard는 파일을 내 컴퓨터에서 읽기만 하고, 안에 든 링크를 여는 일은 없어요.

<a id="manifest-make"></a>
### 매니페스트 만들기

팔거나 나눠 주는 것을 위해:

- **웹사이트에서:** [매니페스트 만들기](https://hoard.furryup.link/ko/manifest.html). 폴더나 zip을 고르고, 무엇인지 적고, 파일을 저장하세요. 브라우저 안에서만 돌아가고 아무것도 업로드하지 않아요. 예시 상품에서 시작할 수도 있어요.
- **Hoard에서**(**6.0 베타**): **메뉴**의 **에셋 매니페스트 만들기…**. 폴더에 바로 저장해 줘요.
- **상품 페이지에서:** [브라우저 확장 프로그램](#extension).
- **직접:** 이걸 복사해서 내 상품에 맞게 바꾸세요.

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

`asset-manifest.json`을 폴더나 zip의 맨 위, 안에 적은 파일들 옆에 두고 평소처럼 판매하세요. 검사를 통과하면 웹사이트에서 상품 페이지에 넣을 **Hoard Ready** 배지를 받을 수 있어요.

<a id="extension"></a>
### 브라우저 확장 프로그램

제작자를 위한 거예요. 상품 페이지에서 매니페스트를 시작하니까 페이지에 있는 내용을 다시 입력하지 않아도 돼요. Booth, Gumroad, Payhip, itch.io의 상품 페이지를 열고 도구 모음의 Hoard 버튼을 누르면 옆에 안내가 열려요. 상품 이름, 만든 사람, 링크가 들어 있고, 페이지에 버전이 있으면 그것도 들어 있어요. 파일을 고르고, 확인하고, 저장하세요. 한국어로 쓸 수 있어요.

버튼을 누른 그 페이지만 읽고, 어디에도 아무것도 보내지 않아요. Chrome 웹 스토어나 Firefox 부가 기능 사이트에는 없어서 직접 추가해야 해요.

**Chrome, Edge, Brave, Opera, Vivaldi**

1. [Chrome용 다운로드](https://hoard.furryup.link/extension/hoard-asset-manifest-chrome.zip) 후, 지우지 않고 둘 폴더에 압축을 푸세요.
2. `chrome://extensions`(Edge에서는 `edge://extensions`)를 열고 **개발자 모드**를 켜세요.
3. **압축해제된 확장 프로그램을 로드합니다**를 고르고 그 폴더를 고르세요.
4. 도구 모음의 퍼즐 모양 메뉴에서 **Hoard 에셋 매니페스트**를 고정하세요.

**Firefox**(128 이상)

1. [Firefox용 다운로드](https://hoard.furryup.link/extension/hoard-asset-manifest-firefox.zip) 후, 압축은 풀지 마세요.
2. `about:debugging#/runtime/this-firefox`를 여세요.
3. **임시 부가 기능 로드…**를 고르고 zip을 고르세요. Firefox를 닫을 때까지 쓸 수 있어요.

<a id="jinxxy"></a>
## Jinxxy: 바뀐 점과 목록 되돌리기

> [!IMPORTANT]
> **Jinxxy를 쓰신다면 5.2.2로 업데이트하세요.** 5.2.1부터 Hoard는 Jinxxy에 접근하지 않아요. 그런데 5.2.1에서는 다음에 Hoard를 실행했을 때 Jinxxy 상품이 라이브러리 목록에서 사라졌어요. 다운로드한 파일은 그대로 남아 있어요. 5.2.2에서 이 문제를 고쳤고, 백업에서 목록을 되돌릴 수 있어요. [Jinxxy 목록 되돌리기](#jinxxy-목록-되돌리기)를 보세요.

허락을 구했더니, Jinxxy에서는 앱이 고객 계정에 로그인하거나, 읽거나, 다운로드하는 것을 허용하지 않는다는 답이 왔어요. 그래서 **5.2.1**부터 Hoard는 Jinxxy에 전혀 접근하지 않아요. 로그인도, 인벤토리·선물·위시리스트 읽기도, 이미지나 상품 페이지 읽기도, 다운로드나 업데이트 확인도 하지 않아요. Hoard에 저장된 Jinxxy 로그인은 내 컴퓨터에서 지워져요(그 세션도 끝내고 싶다면 jinxxy.com에서도 로그아웃하세요). Jinxxy에서 받은 것, 그러니까 다운로드한 파일, 내 태그, 세트, 프로젝트는 그대로 남아요. **스토어**에서 Jinxxy 줄에는 **직접 관리**라고 나와요. 새로 받은 것은 평소 쓰는 브라우저로 [jinxxy.com](https://jinxxy.com/my/inventory)에서 다운로드한 다음, 그 파일을 **로컬**에 추가하세요. 자세한 내용은 위키의 [Jinxxy](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/스토어#jinxxy)를 보세요.

**5.2.1에서는 Hoard를 다시 실행했을 때 Jinxxy 목록이 사라졌어요. 5.2.2에서 고쳤어요.** 5.2.1은 처음 실행할 때 계획대로 Jinxxy 로그인을 지웠어요. 다음에 Hoard를 실행했을 때, 예전부터 있던 확인 기능이 사라진 로그인을 로그아웃으로 잘못 알았어요. 그래서 Jinxxy 상품을 Hoard가 저장해 둔 이미지와 함께 모두 라이브러리 목록에서 지웠어요. 다운로드한 파일은 건드리지 않았고, **다운로드**에도 그대로 나와요. 5.2.2에서는 Hoard가 더 이상 읽을 수 없는 스토어의 목록을 지우지 않아요.

### Jinxxy 목록 되돌리기

목록이 사라지기 전에 만든 백업이 필요해요([백업](#backups)을 보세요. 문서 › Hoard backups에 있어요).

1. **5.2.2**로 업데이트하세요: **설정** › **지금 확인**, 또는 [최신 릴리스](https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest)에서.
2. **메뉴** › **스토어**를 여세요. Jinxxy 줄에서 **백업에서 상품 되돌리기…**를 고르고 백업 파일을 고르세요.
3. 백업에 Jinxxy 상품이 몇 개 있는지 보여 주고, 무엇이든 바꾸기 전에 물어봐요.

Jinxxy 상품만 돌아와요. 지금 목록에 있는 것은 그대로 두고, 백업의 다른 내용은 쓰지 않아요. 설정, 태그, 세트도 그대로예요. 다운로드한 상품은 다운로드 폴더에 있는 그 상품의 폴더에서 이미지를 가져와요(Hoard는 Jinxxy에서 이미지를 가져올 수 없으니까요). 다운로드하지 않은 상품은 머리글자로 보이고, **Jinxxy 열기**로 가서 다운로드할 수 있어요.

백업이 없어도 다운로드한 Jinxxy 상품은 디스크와 **다운로드**에 남아 있고, 태그와 세트에도 그대로 들어 있어요. 되돌릴 수 없는 것은 Jinxxy에서 가진 것의 목록뿐이에요. Hoard가 이제 Jinxxy에서 그것을 읽을 수 없으니까요.

<a id="no-liability"></a>
### 스토어가 내 계정에 하는 일에 대한 책임

Hoard는 [MIT 라이선스](LICENSE)의 자유 소프트웨어이며, "있는 그대로", 어떤 보증도 없이 제공돼요. [TERMS.md](TERMS.md)에 적힌 대로, 관리자와 기여자는 스토어가 내 계정에 하는 조치에 책임지지 않아요. Jinxxy나 다른 스토어가 계정을 제한·정지·차단(밴)·삭제하는 경우나, 그로 인해 잃는 것도 포함돼요. Hoard를 내 계정으로 쓸지는 내 선택이고 내 책임이에요. 각 스토어의 약관을 확인하세요. 5.2.2부터 Windows 설치 프로그램과 macOS 디스크 이미지는 라이선스를 보여 주고, 동의해야만 다음으로 넘어가요. Linux 버전에도 같은 [LICENSE](LICENSE)와 [TERMS.md](TERMS.md)가 함께 들어 있어요.

<a id="backups"></a>
## 백업

백업은 Hoard에서 설정한 것을 모은 파일 하나예요. 설정, 태그, 세트, 보관 선택, 라이브러리 목록이 들어가요. 로그인, 키, 다운로드한 파일은 들어가지 않아요. 그것도 남겨 두고 싶다면 다운로드 폴더를 직접 복사하세요. 가끔, 그리고 업데이트하기 전에 만들어 두세요.

- **만들기:** **메뉴** › **설정** › **백업** › **백업 만들기**. 문서 › Hoard backups에 날짜와 시간 이름으로 저장되고, 다른 파일을 덮어쓰지 않아요. 숨긴 상품은 숨긴 라이브러리의 잠금을 풀었을 때만 들어가요.
- **복원하기:** 같은 곳의 **백업에서 되돌리기...**에서 파일을 고르세요. 무엇이 들어 있는지 보여 주고 먼저 물어봐요. 되돌릴 수 있도록 지금 상태를 먼저 백업으로 저장해요. 그다음 설정, 태그, 세트, 선택이 백업의 것으로 바뀌고, 라이브러리 목록은 아직 아무것도 없는 스토어의 것만 채워져요.
- **Jinxxy 목록만:** **스토어**의 Jinxxy 줄에 있는 **백업에서 상품 되돌리기…**(위)는 백업의 Jinxxy 상품만 쓰고, 다른 것은 쓰지 않아요.

<a id="keeping-you-safe"></a>
## Hoard가 나를 지키는 방법

나를 지켜 주는 것들을 쉬운 말로 설명할게요. 기술적인 내용은 [SECURITY.md](SECURITY.md)(영어)에 있어요.

**스토어 계정**
- **Hoard는 비밀번호를 절대 보지 않아요.** 로그인은 스토어 자체 페이지에서 해요. Hoard가 보관하는 건 스토어가 주는 "로그인 상태 유지" 통행증뿐이고, 평소 브라우저가 보관하는 것과 같아요.
- **그 통행증은 내 컴퓨터로 잠겨 있어요.** Windows 계정, Mac의 키체인 또는 Linux 키링으로 암호화되어서, Hoard 파일을 다른 컴퓨터로 복사해도 아무도 쓸 수 없어요.
- **스토어마다 따로 보관해요.** Booth 로그인과 Gumroad 로그인은 절대 섞이지 않아요.
- **로그아웃하면 정말 로그아웃돼요.** Hoard가 스토어에 세션 종료를 요청하고, 저장한 것을 지우고, 남은 게 없는지 확인한 뒤 무엇을 했는지 알려줘요. 그 스토어의 상품도 라이브러리에서 빠져서, 다음에 로그인하는 사람은 내가 산 것을 볼 수 없어요. 다운로드한 파일은 남아요.

**내 컴퓨터**
- **Hoard 페이지는 나만 볼 수 있어요.** Hoard를 실행 중인 컴퓨터에서만 열려요. 다른 기기와 공유하려면 직접 켜야 하고, 그때는 보안 연결과 키가 필요해요.
- **웹사이트가 Hoard를 악용할 수 없어요.** 다른 사이트는 Hoard 페이지를 읽거나, 버튼을 누르거나, 자기 페이지 안에 숨길 수 없어요.
- **스토어에서 온 것은 내 컴퓨터에서 실행되지 않아요.** 스토어의 이름, 링크, 그림은 그냥 텍스트와 평범한 이미지로 보여주고, 코드로 다루지 않아요.
- **다운로드는 정해진 곳에만 가요.** 모든 다운로드와 스토어 요청은 단계마다 확인돼요. 보안 연결만 쓰고, 내 컴퓨터나 집 네트워크로는 절대 가지 않으며, 스토어 로그인 정보는 그 스토어에만 보내고 파일을 호스팅하는 서버로는 보내지 않아요.
- **집 네트워크에는 들어가지 않아요.** 상품 그림은 공개 인터넷에서만 가져오고, 공유기나 NAS, 다른 기기에서는 가져오지 않아요.

**내 파일**
- **있는 곳 그대로 목록에 올린 것은 그대로예요.** Hoard는 읽기만 해요. 폴더 안의 무엇도 옮기거나, 이름을 바꾸거나, 거기에 쓰지 않아요.
- **다운로드는 다운로드 폴더 안에만 저장돼요.** 스토어가 보낸 것도, Hoard 기록에 적힌 것도 다른 곳에 파일을 저장하게 만들 수 없어요.
- **파일 이름으로 다른 것인 척할 수 없어요.** 프로그램 이름을 그림처럼 보이게 하는 숨은 문자(실제 이름이 `Hoodie…exe`인 파일을 `Hoodie…jpg`로 보이게 하는 것)는 지워요.
- **스토어 버튼은 진짜 스토어로만 가요.** **Booth에서 열기** 버튼은 booth.pm만 열 수 있어서, 가짜 로그인 페이지로 바꿔치기할 수 없어요.
- **변조는 알아채요.** Hoard는 쓰는 모든 기록에 봉인을 해요. 다른 프로그램이 바꾸면 Hoard가 알려주고, 확인할 수 있게 사본을 남기며, 바뀐 링크는 믿지 않아요.
- **손상된 파일이 있어도 망가지지 않아요.** 확인할 수 있게 따로 두고, Hoard는 계속 동작해요.

**Hoard 자체**
- **같은 컴퓨터의 다른 사람은 Hoard를 바꿀 수 없어요.** 설치할 때 프로그램 파일은 내 계정만 바꿀 수 있게 해요.
- **설치하는 것은 확인을 거쳐요.** 모든 패키지를 미리 기록된 지문과 맞춰 보기 때문에, 변조된 것은 설치되지 않아요. 브라우저는 공식 배포처에서 정해진 버전으로 받아요.
- **릴리스는 공개적으로 빌드돼요.** GitHub가 소스 코드에서 바로 릴리스를 빌드하고 체크섬과 함께 공개해서, 다운로드한 파일이 진짜인지 확인할 수 있어요.
- **모든 변경은 릴리스 전에 자동으로 보안 테스트를 거쳐요.**

**내 개인정보**
- **직접 고르지 않으면 개발자에게는 아무것도 보내지 않아요.** 계정도, 추적도, 광고도 없고, **익명 집계 공유**를 켜지 않으면 분석도 없어요(켜면 ID 없이 하루에 숫자 세 가지만 보내요). Hoard는 내가 쓰는 스토어와만 통신해요. 보관하는 것과 지우는 방법은 모두 [PRIVACY.md](PRIVACY.md)(영어)에 있어요.
- 새로고침, 로그인, 다운로드를 빼면 **오프라인에서도 돼요**.

**어떤 앱도 막을 수 없는 것**
- **이미 컴퓨터에 있는 악성 코드.** 나로 실행되는 바이러스는 나처럼 로그인된 스토어를 쓸 수 있어요. 컴퓨터를 최신으로 유지하고 검사하세요.
- **내 컴퓨터의 관리자 권한을 가진 사람.**
- **스토어 자체 웹사이트의 문제.**

**스스로 안전하게**
- Hoard는 사용자 폴더 안처럼 나만 쓰는 폴더에 두세요.
- Hoard의 앱 데이터 폴더(아래 참고)는 아무와도 공유하지 마세요. 로그인 정보가 들어 있어요.
- 문제 해결용 파일을 공유하기 전에 내용을 확인하세요. 무엇을 샀는지 보일 수 있어요.
- 새 버전이 나오면 업데이트하세요(**설정**, **업데이트**).

<a id="sign-ins"></a>
## 로그인 정보

스토어를 쓰지 않으면 로그인 정보도 없어요. 쓰는 스토어마다 Hoard 전용 브라우저 창(평소 브라우저가 아니에요)에서 한 번만 로그인해요. 라이브러리와 다운로드가 함께 쓰니까 로그인은 한 번이면 돼요. 스토어마다 폴더 하나씩, 여기에 보관돼요:

| Windows | macOS | Linux |
|---|---|---|
| `%LOCALAPPDATA%\Hoard\sign-ins` | `~/Library/Application Support/Hoard/sign-ins` | `~/.local/share/Hoard/sign-ins` |

- **macOS**에서는 Hoard 브라우저가 키체인을 써도 되는지 한 번 물어봐요. **항상 허용**을 고르세요.
- **Linux**에서는 보호를 위해 키링이 필요해요(GNOME Keyring, Secret Service를 켠 KeePassXC, 또는 KWallet). 없으면 Hoard가 로그인을 저장하지 않아요. NAS처럼 데스크톱이 없는 컴퓨터에서는 Hoard의 `config.json`에 `"allow_unprotected_signins": true`를 설정해 허용할 수 있어요. 그러면 로그인 정보는 내 사용자 계정만 읽을 수 있다는 것으로만 보호돼요.
- **로그아웃:** **스토어**에서 스토어 하나 또는 전부에 대해 할 수 있어요. 그 스토어의 상품은 라이브러리에서 빠지니까(다운로드한 파일은 남아요), 컴퓨터를 같이 써도 두 사람의 구매품이 섞이지 않아요.
- **이전 버전의 로그인 정보**(공유 폴더 하나, 또는 프로그램 옆의 `.browser-profile`)는 처음 실행할 때 자동으로 스토어마다 폴더로 나뉘고, 예전 사본은 지워져요.

**다운로드 폴더 하나를 컴퓨터 두 대에서 쓰려면**(NAS 등): 각 컴퓨터의 Hoard는 자기 키로 기록을 봉인해서, 상대의 변경을 확인되지 않은 것으로 보고 스토어 링크를 다시 가져와요. 폴더를 공유하려면 한 컴퓨터의 Hoard 앱 데이터 폴더에 있는 `integrity.key`를 다른 컴퓨터의 같은 곳에 복사하세요.

<a id="tags"></a>
## 태그

Hoard에는 두 종류의 태그가 있어요:

- **내 태그:** 직접 만들어서 상품에 붙이는 태그.
- **추천 태그:** 여러 상품 이름에 나오는 단어(`FoxyHoodie v2`라면 `foxy`와 `hoodie`). 의미 없는 단어와 버전 번호는 빠져요.

태그를 붙이는 방법:

- **상품 하나:** 상품을 열고 **태그** 아래에 태그를 입력하거나, 추천을 클릭해 추가하세요. 태그 옆의 ×로 뺄 수 있어요. 추가한 태그는 다른 스토어에서 가진 같은 상품의 모든 사본에도 붙어요.
- **여러 상품:** 체크 상자를 체크하거나 Ctrl 클릭·Shift 클릭으로 고른 뒤(터치 화면에서는 **선택**을 고르고 클릭, 제작자 등으로 거른 다음 **보이는 것 모두 선택**도 돼요), 선택 막대의 **태그**나 오른쪽 클릭으로 **태그 추가** 또는 **태그 빼기**를 고르세요.
- **태그 화면**(**태그** 버튼)에는 모든 태그와 추천이 나와요:
  - 추천을 **남기기**하면 그 단어가 이름에 들어간 모든 상품(나중에 살 것도 포함)에 붙는 내 태그가 돼요. **숨기기**하면 더 이상 추천되지 않아요.
  - 태그의 **이름 바꾸기**를 할 수 있어요. 이미 있는 태그 이름으로 바꾸면 둘이 하나로 합쳐져요.
  - **이름 일치**는 어떤 태그에든 이 자동 일치를 붙여요. **삭제**는 태그를 지워요.

태그는 Hoard의 비공개 앱 데이터 폴더(Windows에서는 `%LOCALAPPDATA%\Hoard\tags.json`)에 저장되고, 라이브러리와 다운로드가 함께 써요. 한쪽에서 태그를 붙이면 다른 쪽에서도 붙어 있어요. 사이드바에서 어떤 태그로든 거를 수 있고, 필터는 함께 쓸 수 있어요.

<a id="offline"></a>
## 오프라인

새로고침, 로그인, 다운로드를 빼면 인터넷 연결 없이도 쓸 수 있어요. 새로고침할 때마다 모든 상품 그림을 저장해서 라이브러리 전체와 검색, 그림이 오프라인에서도 되고, 글꼴도 앱에 들어 있어요. 스토어에 연결할 수 없으면 Hoard가 알려주고, 저장된 라이브러리와 다운로드는 그대로 둬요.

<a id="things-to-know"></a>
## 알아 두면 좋은 것

- Hoard는 비공식 도구이고, Booth(pixiv), Gumroad, Jinxxy, Payhip, itch.io와 제휴하거나 승인받지 않았어요. 내 계정의 구매품을 내 로그인으로 읽기만 해요.
- 스토어는 웹사이트를 바꿔요. 바뀌면 그 스토어 읽기가 업데이트될 때까지 동작하지 않을 수 있어요. Payhip은 이미 자동화된 브라우저를 확인해요. Hoard는 내 도움을 받아 이를 해결해요(확인을 마칠 수 있는 보이는 창, 또는 내 브라우저에서 저장한 페이지).
- 다운로드해도 에셋으로 할 수 있는 일은 바뀌지 않아요. 각 제작자의 라이선스와 각 스토어의 약관을 따르세요.

<a id="reporting"></a>
## 문제 신고와 기여

이슈와 토론은 한국어로 써도 괜찮아요.

- **버그와 문제:** 문제를 찾았다면 무엇을 했고 무슨 일이 일어났는지 적어서 [버그 신고](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=bug_report.yml)를 열어 주세요. 스토어가 제대로 읽히지 않으면 **스토어**에서 그 스토어의 문제 옆에 있는 **보고서 만들기**(또는 Hoard 위쪽의 **문제 신고**)를 고르고, 저장된 보고서를 첨부해 주세요. 더 자세히 보려면 `hoard-server debug <스토어>`로 스토어 페이지를 저장할 수 있어요(위치는 [명령줄](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/명령줄)에 있어요. 소스에서는 `Hoard.bat debug <스토어>` 또는 `./run.sh debug <스토어>`). 첨부하기 전에 저장된 내용을 확인하세요. 이 파일에는 구매품이, 스크린숏에는 계정 이름이 보일 수 있어요.
- **기능 요청:** 사용 흐름을 개선할 아이디어가 있다면 [기능 요청](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=feature_request.yml)을 열어 주세요.
- **새 스토어:** 다른 플랫폼도 지원했으면 한다면 [스토어 지원 요청](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=storefront_integration.yml)을 보내 주세요.
- **토론과 지원:** 일반적인 질문은 [Discussions](https://github.com/Soloflighter1010/Hoard-Asset-Manager/discussions)에 글을 올려 주세요.
- **번역:** 한국어 번역은 AI의 도움을 받아 만들었어요. 어색한 곳이 있으면 [번역 수정](https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml)으로 알려 주세요. 번역은 `hoard/web/i18n/ko.json`에 있어요.
- **보안 문제:** [SECURITY.md](SECURITY.md)(영어)에 나온 방법으로 비공개로 신고해 주세요.

## AI로 제작

Hoard의 코드, 디자인, 문서 대부분은 관리자의 지시와 테스트를 거쳐 AI 어시스턴트(Anthropic의 Claude)가 작성했어요. 그게 나에게 무슨 의미인지는 [AI-DISCLOSURE.md](AI-DISCLOSURE.md)(영어)에서 설명해요. 일본어와 한국어 번역도 이 페이지를 포함해 AI의 도움을 받아 만들었어요. Hoard 자체는 AI를 쓰지 않고, 내 데이터가 AI로 가는 일도 없어요.

<a id="developers"></a>
## 개발자용

Hoard가 어떻게 만들어졌는지(스토어 읽기, 로그인, 로컬 서버와 그 안전 규칙, 릴리스 만드는 법)는 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)(영어)에서 설명해요. 테스트와 릴리스 절차는 wiki의 [Development](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Development)와 [Releasing](https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Releasing) 페이지(영어)에 있어요. 개발자용 자세한 내용은 [영어 README](README.md#for-developers)를 보세요.

<a id="legal"></a>
## 법적 정보

- [LICENSE](LICENSE): MIT. Hoard는 있는 그대로, 보증 없이 제공되며, 작성자는 스토어가 내 계정에 하는 일에 책임지지 않아요([위](#no-liability)를 보세요).
- [TERMS.md](TERMS.md): 이용약관
- [PRIVACY.md](PRIVACY.md): 개인정보 처리방침
- [COPYRIGHT.md](COPYRIGHT.md): 저작권, 이름과 로고, 서드파티 소프트웨어와 크레딧
- [SECURITY.md](SECURITY.md): 보안 문제 신고
- [CODE_SIGNING.md](CODE_SIGNING.md): 코드 서명 정책

법적 문서는 영어판이 정식이에요. 로고 파일은 `brand/`에 있어요. 로고는 '더미(Heap)'로, 스토어마다 하나씩인 상자, 프로젝트를 뜻하는 정육면체 상자, 맨 위의 금색 상자로 되어 있고 `hoard/heap.py`가 그려요. 워드마크는 Dela Gothic One을 윤곽선으로 바꾼 것이라 글꼴을 설치할 필요가 없어요.
