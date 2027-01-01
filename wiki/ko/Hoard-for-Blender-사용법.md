<!-- Translated from Hoard-for-Blender (English 3eabc4a11cd4). When the English page changes: python3 scripts/wiki_translations.py --diff -->
<p><sub><a href="Hoard-for-Blender">English</a> · <a href="Hoard-for-Blenderの使い方">日本語</a> · <b>한국어</b> · <a href="Como-usar-o-Hoard-for-Blender">Português (Brasil)</a> · AI의 도움을 받아 영어판에서 번역한 페이지예요. 영어판과 내용이 다르면 영어판이 맞는 정보예요. 이상한 번역을 찾으면 <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml">번역 수정</a>으로 알려 주세요.</sub></p>

**Hoard for Blender**는 Hoard가 다운로드한 것을 Blender로 가져와요. 파일을 찾거나, 압축을 풀거나, 다시 다운로드하지 않고 모델을 가져올 수 있어요. Blender 4.0 이상에서 쓸 수 있어요.

이 페이지는 간단히 보는 곳이에요. [Hoard for Blender 자세한 안내](Hoard-for-Blender-자세한-안내)는 할 수 있는 일을 하나씩 설명해요. [버전마다 새로 생긴 것](Hoard-for-Blender-업데이트-소식)은 따로 있는 페이지에 있어요.

## 할 수 있는 일

3D 뷰의 사이드바를 열고(**N** 키) **Hoard** 탭을 고르세요.

![3D 뷰 옆의 Hoard 탭과 가져온 마스코트](https://hoard.furryup.link/img/docs/blender-tab-ko.webp)

1. 보여 줄 것: 다운로드한 것이나 Unity 프로젝트.
2. 이름, 제작자, 스토어, 태그로 검색해요.
3. 큰 그림이나 목록, 그리고 그림의 크기.
4. 상품의 이름을 눌러 골라요.
5. Blender에서 쓸 것이 들어 있지 않은 상품을 숨겨요.

- **[상품 찾기](Hoard-for-Blender-자세한-안내#hoard-탭).** Hoard가 다운로드한 모든 것이 그림과 함께 나와요. 이름, 제작자, 스토어, 태그로 검색하거나, [세트](세트) 하나만 볼 수 있어요.
- **가져오기 전에 [안에 든 것 보기](Hoard-for-Blender-자세한-안내#다운로드-안-보기).** 아바타, 모델, 머티리얼, 이미지가 나와요. `.zip`이나 `.unitypackage`에 든 것도 나와요. 보기만 할 때는 아무것도 풀지 않아요.
- **[모델 가져오기](Hoard-for-Blender-자세한-안내#모델-가져오기).** 텍스처도 함께 들어와요. [여러 개를 한꺼번에](Hoard-for-Blender-자세한-안내#여러-모델을-한-번에) 가져올 수도 있어요.
- **[아바타를 통째로](Hoard-for-Blender-자세한-안내#프리팹), Unity에서의 모습 그대로.** 모델, 머티리얼, 셰이프 키가 모두 들어오고, 의상은 아바타 자신의 본에 붙어요.
- **[메뉴 쓰기](Hoard-for-Blender-자세한-안내#토글).** VRChat에 있는 토글과 슬라이더예요.
- **[포즈 잡기](Hoard-for-Blender-자세한-안내#포즈-컨트롤).** 손, 발, 머리, 골반, 꼬리로 움직여요(IK와 FK).
- **[Unity 머티리얼을 Blender 머티리얼로](Hoard-for-Blender-자세한-안내#unity-머티리얼).** [파츠로 끌어다 놓을](Hoard-for-Blender-자세한-안내#머티리얼을-파츠로-끌어다-놓기) 수도 있어요.
- **[파티클 재생](Hoard-for-Blender-자세한-안내#파티클).** [씬을 통째로](Hoard-for-Blender-자세한-안내#씬), 구워 둔 라이팅 그대로 가져올 수도 있어요.
- **[Unity 프로젝트 쓰기](Hoard-for-Blender-자세한-안내#unity-프로젝트).** 거기서 가져오거나, [모델을 보낼](Hoard-for-Blender-자세한-안내#unity로-보내기) 수 있어요.
- **[제작자 밝히기](Hoard-for-Blender-자세한-안내#이-파일에서-쓰는-것과-크레딧).** 파일에 쓴 것의 목록을 만들어 줘요.

화면은 Blender의 언어에 맞춰 영어, 일본어, 한국어, 브라질 포르투갈어로 나와요.

## 필요한 것

- Blender 4.0 이상.
- Hoard 앱(2.3.1 이상)과 다운로드한 것. Hoard가 켜져 있지 않아도 돼요.
- `.vrm` 아바타에는 [VRM 애드온](https://extensions.blender.org/add-ons/vrm/)이 있으면 좋아요. 표정, 흔들림, 머티리얼도 함께 가져와요. 없어도 모델, 본, 텍스처는 가져와요.

## 설치

**Blender 4.2 이상**(Blender가 업데이트를 알려 줘요):

1. **편집 › 환경 설정 › 확장 프로그램 받기**에서 **리포지토리**를 열고, **+ › 원격 저장소 추가...** 를 고른 다음 `https://hoard.furryup.link/blender/index.json`을 붙여 넣으세요. ([Hoard 웹사이트](https://hoard.furryup.link/ko/#blender)의 **Hoard for Blender 받기** 버튼 자체를 Blender 창으로 끌어다 놓아도 돼요. **리포지토리 추가...** 를 고른 다음, 다시 끌어다 놓고 **OK**를 누르세요.)
2. 그 목록에서 **Hoard**를 설치하세요. 처음에는 온라인에 연결해도 되는지 물어봐요. **온라인 액세스 허용**을 누르세요.

그러면 새 버전이 다른 확장 프로그램의 업데이트와 함께 나와요. 지금 확인하려면 **확장 프로그램 받기**에서 **업데이트 확인**을 누르세요.

**Blender 4.0과 4.1:** **Hoard for Blender 받기**로 `hoard-for-blender-<version>.zip`을 받고(압축은 풀지 마세요), **편집 › 환경 설정 › 애드온 › 설치...** 에서 `.zip`을 고른 다음 **Hoard**에 체크하세요. 새 버전도 같은 방법으로 설치해요.

라이브러리의 위치는 앱과 같은 방법으로 찾아요. 다른 곳에 있다면 애드온의 환경 설정에서 폴더를 고르세요.

## 안전을 위해

- **라이브러리는 읽기만 해요.** 바꾸거나, 옮기거나, 지우지 않아요. 더하는 것은 [내 파일의 그림](Hoard-for-Blender-자세한-안내#내-파일의-그림)뿐이고, Hoard가 그 상품용으로 둔 폴더에 넣어요. Unity 프로젝트에 쓰는 것은 [내가 보낸 모델](Hoard-for-Blender-자세한-안내#unity로-보내기)뿐이에요. 압축 파일에서 꺼낸 것은 Blender의 임시 폴더에 두었다가 가져오기가 끝나면 지워요. 이미지는 여러분의 `.blend` 파일 안에 저장되므로, 파일을 공유해도 이미지가 빠지지 않아요.
- **스크립트를 실행하지 않아요.** `.blend` 파일에는 스크립트가 들어 있을 수 있어요. 애드온은 그렇다고 알려 줄 뿐, Blender의 **Python 스크립트 자동 실행**을 켜지 않아요. Unity 패키지 안의 스크립트를 가져오거나 실행하지도 않아요. 시작하는 프로그램은 그림을 만드는 Blender 자신뿐이고, 거기서도 스크립트는 꺼 둬요.
- **Hoard의 봉인을 확인해요.** Hoard는 카탈로그를 봉인해요. Hoard가 아닌 무언가가 바꿨다면, Hoard가 다시 쓸 때까지 가져오기가 멈추고 스토어 링크도 숨겨져요. Hoard에서 **동기화**를 누른 다음 Blender에서 **다시 불러오기**를 누르세요.
- **꺼내는 파일을 모두 확인해요.** 폴더 밖을 가리키는 이름이나, 있을 수 없는 크기라고 하는 패키지는 받아들이지 않아요. Hoard의 **내용 보기**와 같은 코드를 써요.
- **라이브러리는 여러분만의 것이에요.** `.blend` 파일에는 크레딧을 위해 가져온 상품의 이름, 제작자, 스토어, 공개 페이지만 남고, 라이브러리의 다른 내용은 남지 않아요. 다만 `.blend` 파일에서 가져오거나 `.abc`·`.usd` 애니메이션을 가져오면, 늘 그렇듯 Blender가 그 파일이 컴퓨터 어디에 있는지 기록해요. 애드온은 어디와도 통신하지 않아요.
