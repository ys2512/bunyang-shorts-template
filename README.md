# 분양 숏츠 템플릿 (bunyang-shorts-template)

아파트 분양 숏츠를 **하루 1편씩 제작 → 검증 → 유튜브 업로드**하는 범용 템플릿입니다.
특정 단지에 종속되지 않으므로, 새 분양 현장이 생기면 `projects/_template` 폴더만 복사해 값만 바꾸면 됩니다.

- 나레이션 기본값은 **피클 기본(무료) 나레이션**입니다. Fish Audio는 원하는 사람만 추가로 연결하는 선택 옵션입니다.
- Jitter 디자인 템플릿 **11종**의 모션·용도 정리 (`templates/catalog.json`)
- 매일 반복하는 **잔여 세대·날짜·금지 번호** 안전 검사 스크립트 (`scripts/check_gate.py`)
- 유튜브 자동/예약 업로드 스크립트 (`scripts/youtube_upload.py`)
- 피클·AI 어시스턴트가 참고하는 **제작 스킬 4종** (`skills/`: 훅 문구·이미지 프롬프트·입지 평가·광고 카피)
- AI 어시스턴트(피클 등)에게 그대로 읽혀도 되는 **운영 지침·제작 규칙** (`docs/`)

> ⚠️ **공개 저장소입니다.** API 키, OAuth 토큰, 전화번호, 이메일, 개인 폴더 경로, 비공개 음성 ID는 절대 커밋하지 마세요. 이 저장소의 예시 값은 모두 가짜입니다(`1666-0000`, `1833-0000`, `your-api-key-here`).

---

## 🚀 초보자는 이렇게 시작하세요 (피클에게 맡기기)

프로그램 설치도, 명령어 입력도 필요 없습니다. **피클 앱만 있으면 됩니다.**

1. **피클 앱을 설치합니다.**
2. **이 저장소 주소를 피클에게 주고, 아래처럼 한마디 하세요.**

   > "https://github.com/ys2512/bunyang-shorts-template 이 저장소로 내 분양 숏츠 세팅해 줘."

3. 그러면 피클이 저장소를 읽고, 필요한 파일과 폴더를 만들고, **파이썬·필요한 도구는 알아서 설치·실행**합니다. 직접 하실 일은 피클이 물어볼 때 답해 주시는 것뿐입니다.

피클에게 이어서 부탁하면 좋은 말 (그대로 복사해서 쓰세요):

| 하고 싶은 일 | 피클에게 이렇게 말하세요 |
| --- | --- |
| 내 현장 폴더 만들기 | "이 저장소의 `projects/_template`을 복사해서 내 현장 폴더로 만들어 줘. 단지명은 ○○○, 총 ○○○세대야." |
| 현장 자료 모으기 | "이 아파트 공식 홈페이지(주소)에서 고화질 사진이랑 모집공고 PDF 내려받아서 내 현장 폴더에 정리해 줘." |
| 유튜브 연결 | "이걸로 유튜브 업로드 연결해 줘." (아래 3번에서 받은 JSON 파일을 함께 건네며) |
| 매일 운영 | "매일 아침 잔여 세대를 물어보고, 게이트 검사를 통과한 영상만 예약 발행해 줘." |

아래 1~4번은 피클에게 말로 부탁할 때 참고할 내용입니다. 명령어가 궁금한 개발자분은 맨 아래 **참고: 직접 실행하기 (개발자용)** 로 가세요.

---

## 1. 내 현장 자료 모으기 — 사이트 주소만 알려주세요

현장 사진과 모집공고는 두 가지 방법으로 모읍니다. 둘 다 `projects/<내_현장>/assets/` 아래에 들어갑니다.

| 폴더 | 무엇을 넣나요 | 누가 넣나요 |
| --- | --- | --- |
| `assets/auto/` | 공식 홈페이지 안의 실제 고화질 사진(`.jpg`/`.png` 원본)과 모집공고 PDF | 공식 홈페이지 주소를 알려주면 **피클이 찾아서 내려받음** |
| `assets/manual/` | 직접 찍은 현장 사진, 대행사에서 받은 사진, VR 모델하우스 캡처 등 | 직접(또는 받은 파일을 피클에게 전달) |

- 새 현장 폴더의 `project.json`에는 `"websiteUrl"` 칸이 있습니다. 공식 홈페이지 주소를 거기에 적거나, 피클에게 말로 알려주세요.
- 홈페이지가 `.asp` 같은 형식이어도 피클이 페이지 안에서 진짜 이미지 원본 주소를 찾아 고화질 `.jpg`/`.png`만 내려받습니다. 화면 캡처(저화질)로 대신하지 않습니다.
- 손에 있는 사진(직접 찍은 사진·대행사 제공 사진·VR 캡처)은 `assets/manual/`에 넣고, 편 JSON에서 그 경로를 쓰면 됩니다. 자동으로 받은 사진과 섞지 않아도 됩니다.

**그대로 복사해 쓰는 피클 요청 문장 예시**

> "이 아파트 공식 홈페이지(주소)에서 고화질 사진이랑 모집공고 PDF 내려받아서 내 현장 폴더에 정리해 줘."

> "공식 홈페이지는 https://... 야. `projects/example-apartment/assets/auto/`에 고화질 조감도·배치도·모집공고 PDF를 모아 줘. VR 캡처는 내가 `assets/manual/`에 넣을게."

---

## 2. 나레이션 — 기본은 피클 무료 나레이션

- **기본값: 피클 기본(무료) 나레이션.** 피클 앱에서 바로 만들 수 있고 추가 가입·API 키·비용이 없습니다. 아무것도 설정하지 않으면 이 방식으로 진행됩니다.
- **Fish Audio는 선택 옵션입니다.** "유료 고품질 TTS를 직접 써 보고 싶다"는 분만 추가로 연결하세요. `.env.example`의 `FISH_API_KEY`는 주석 처리되어 있고, 쓸 때만 주석을 풀고 키를 넣으면 됩니다.
  - 상업용 영상에 쓰려면 목소리 사용 권리가 본인에게 있어야 합니다(내 계정에서 만든 목소리 등). 자세한 규칙은 `docs/01_분양숏츠_제작규칙_및_교훈.md` 8절을 보세요.

---

## 3. 유튜브 업로드 연결 — Google Cloud Console 따라 하기 (완전 초보자용)

처음 한 번만 하면 됩니다. 천천히 6단계만 따라 하세요. 헷갈리면 피클에게 "구글 클라우드 콘솔에서 유튜브 API 설정하는 것 같이 해 줘"라고 말해도 됩니다.

### 1) Google Cloud Console 열기
- 브라우저에서 **https://console.cloud.google.com** 를 엽니다.
- 평소 쓰는 **구글 계정으로 로그인**합니다. (유튜브 채널이 있는 계정!)

### 2) 새 프로젝트 만들기
- 맨 위 가운데의 **프로젝트 선택** 버튼(▼)을 누릅니다.
- 오른쪽 위 **`새 프로젝트`**를 누릅니다.
- **프로젝트 이름**에 아무거나 적습니다. 예: `my-shorts`
- **`만들기`**를 누르고 잠깐 기다립니다. 다 만들어지면 맨 위 프로젝트 선택 칸에 방금 만든 프로젝트가 선택되었는지 확인합니다.

### 3) YouTube Data API v3 켜기
- 왼쪽 메뉴 **`API 및 서비스` → `라이브러리`**를 누릅니다. (안 보이면 맨 위 **검색창**에 `YouTube Data API v3`을 검색)
- 결과에서 **`YouTube Data API v3`**를 누르고, **`사용`** 버튼을 누릅니다.

### 4) OAuth 동의 화면 설정 + 테스트 사용자 추가
- 왼쪽 메뉴에서 **`OAuth 동의 화면`**(새 화면에서는 **`Google Auth Platform`**)으로 들어갑니다.
- **`시작하기`**가 보이면 누르고:
  - 앱 정보: **앱 이름** 아무거나(예: `my-shorts`), **사용자 지원 이메일**에 내 이메일
  - 대상: **`외부`** 선택 → 다음
  - 연락처 정보: 내 이메일 적고 → 만들기
- **`테스트 사용자`** 항목에서 **`Add users` / `사용자 추가`**를 눌러 **내 구글 이메일을 꼭 추가**합니다. (이걸 빼먹으면 로그인할 때 "액세스 차단됨"이 나옵니다.)
- 설정이 안 보이면 그대로 저장합니다. 앱 이름·내 이메일만 적고 저장해도 됩니다.

### 5) OAuth 클라이언트 ID 만들고 JSON 다운로드
- 왼쪽 메뉴 **`사용자 인증 정보`**를 누릅니다.
- 맨 위 **`+ 사용자 인증 정보 만들기`** → **`OAuth 클라이언트 ID`**를 누릅니다.
- **애플리케이션 유형**에서 **`데스크톱 앱`**을 고릅니다. 이름은 아무거나(예: `my-shorts-pc`).
- **`만들기`**를 누릅니다.
- 팝업이 뜨면 **`JSON 다운로드`** 버튼을 누릅니다. (닫아 버렸다면 `사용자 인증 정보` 목록에서 방금 만든 클라이언트를 눌러 다시 다운로드)
- 내려받은 파일은 보통 다운로드 폴더에 `client_secret_....json` 저런 이름으로 저장됩니다.

### 6) 피클에게 파일 건네주기
- 내려받은 JSON 파일을 **피클에게 건네주면서** 이렇게 말하세요.

  > "이걸로 유튜브 업로드 연결해 줘."

- 파일 이름을 `client_secret.json`으로 바꾸거나 폴더를 옮기는 것도 **피클에게 맡겨도 됩니다.** 피클이 알맞은 위치에 넣고, 처음 업로드할 때 구글 로그인 창을 띄워 승인을 받습니다.
- 이 파일과 로그인 후 생기는 `token.json`은 `.gitignore`에 들어 있어 실수로 커밋되지 않습니다. **내용을 채팅·스크린샷·이슈에 올리지 마세요.**

> ✅ **최신 정책(2026-11-02 변경)**: 이제 별도의 API 심사 없이도 **공개 · 일부공개 · 예약 발행**이 모두 가능하고, **하루 100건**까지 업로드할 수 있습니다. 하루 1편 올리는 분양 숏츠에는 충분한 양입니다.

---

## 4. 매일 반복되는 일 (피클이 해 줍니다)

1. **아침에 잔여 세대 확인** — 피클이 "오늘 잔여 세대 몇 세대인가요?"라고 물으면, 대행사에 확인한 숫자를 답해 주세요. (확인 후 12시간이 지나면 업로드가 막힙니다.)
2. **게이트 검사** — 피클이 `inventory.json` 갱신과 안전 검사(12시간 이내 확인, 잔여 수 일치, 날짜 문구 기한, 금지 번호)를 알아서 실행합니다. `FAIL`이 나오면 업로드하지 않고 이유를 알려줍니다.
3. **유튜브 업로드** — 통과한 편만 기본 비공개로 올리고, 담당자가 정한 시각에 예약 발행합니다. 유료 광고 고지 문구도 함께 넣습니다.
4. **기록·보고** — `upload_log.csv`에 한 줄 남기고 짧게 보고합니다.

지켜야 할 규칙(잔여 0이면 중단, 금지 번호 사용 금지 등)은 `docs/00_피클_운영지침_템플릿.md`에 있습니다. 피클에게 이 문서를 읽게 하면 그대로 따릅니다.

---

## 피클/에이전트가 참고하는 제작 스킬 4종 (`skills/`)

영상을 만들 때 피클이 필요에 따라 꺼내 보는 참고 자료입니다. **초보자는 따로 읽지 않아도 됩니다.** "훅 문구를 더 세게 써 줘", "AI 배경 이미지 프롬프트 만들어 줘"처럼 부탁하면 피클이 해당 스킬을 꺼내 참고합니다.

| 스킬 | 언제 쓰나 |
| --- | --- |
| `hook-writing` | 첫 3~5초 훅 문구를 짤 때 (15가지 훅 패턴) |
| `image-prompt-engineering` | AI로 보조 이미지·배경을 만들 때 (프롬프트 구조·스타일 일관성) |
| `location-scoring` | 입지 강점을 내부에서 비교·정리할 때 (점수·투자 의견은 영상에 내보내지 않음) |
| `ad-copywriting-formulas` | 카피 구조(AIDA·PAS 등)와 제목·설명·CTA를 짤 때 |

- 자세한 안내: [`skills/README.md`](skills/README.md)
- 출처·라이선스: [`skills/NOTICE.md`](skills/NOTICE.md) (`revfactory/harness-100`, Apache-2.0)
- **어떤 스킬을 쓰든 `3초 이후 하단 상시 번호 띠` · `엔딩 2.5초` · `사실 기반 수치`가 항상 우선**입니다.

---

## 폴더 구조

```
bunyang-shorts-template/
├─ README.md                              ← 지금 보고 있는 파일
├─ .env.example                           ← 환경 변수 예시 (.env.local 로 복사해 사용, FISH_API_KEY는 선택)
├─ .gitignore                             ← .env*, 토큰, mp4, out/ 등 커밋 금지
├─ LICENSE                                ← MIT License
├─ docs/
│  ├─ 00_피클_운영지침_템플릿.md            ← AI 업로드 담당이 매일 따르는 운영 지침
│  └─ 01_분양숏츠_제작규칙_및_교훈.md       ← 제작 규칙 + 핵심 18개 교훈
├─ skills/                                ← 피클/에이전트가 참고하는 제작 스킬 4종
│  ├─ README.md                           ← 언제 어떤 스킬을 꺼내 쓰는지
│  ├─ NOTICE.md                           ← 출처·라이선스 (revfactory/harness-100, Apache-2.0)
│  ├─ hook-writing/SKILL.md               ← 훅 문구 15가지 패턴
│  ├─ image-prompt-engineering/SKILL.md   ← AI 이미지 프롬프트 가이드
│  ├─ location-scoring/SKILL.md           ← 입지 평가 스코어카드 (기획·내부 검토용)
│  └─ ad-copywriting-formulas/SKILL.md    ← 광고 카피 설득 공식
├─ templates/
│  ├─ catalog.json                        ← Jitter 템플릿 11종 해상도/FPS/길이/용도
│  └─ README.md                           ← 템플릿 한눈에 보기
├─ scripts/
│  ├─ check_gate.py                       ← 업로드 전 품질 게이트 (파이썬 표준 라이브러리만)
│  ├─ youtube_upload.py                   ← YouTube Data API v3 업로드/예약
│  └─ requirements.txt                    ← 유튜브 업로드용 파이썬 패키지 2개
└─ projects/
   └─ _template/                          ← 새 현장은 이 폴더를 복사해서 시작
      ├─ project.json                     ← 단지명·총세대수·websiteUrl·문의/금지 번호·해시태그·라운드 테마
      ├─ inventory.json                   ← 잔여 세대 수와 확인 시각 (12시간 게이트)
      ├─ facts.json                       ← 확인된 사실 목록 + validUntil(날짜 문구 만료일)
      ├─ upload_log.csv                   ← 업로드 기록 (헤더만)
      ├─ assets/
      │  ├─ auto/                         ← 공식 홈페이지에서 피클이 자동으로 내려받은 고화질 사진·모집공고 PDF
      │  └─ manual/                       ← 직접 찍은 현장 사진·대행사 제공 사진·VR 캡처 등 수동 자료
      └─ episodes/
         └─ ep01.example.json             ← 편별 예시 JSON (나레이션 기본값: 피클 무료 나레이션)
```

---

## YouTube Data API v3 최신 정책 안내 (2026-11-02 기준)

- **2026-11-02부터 미인증(감사 미통과) 프로젝트에서도 공개·예약 발행 업로드가 가능**합니다.
- 업로드 전용 **하루 100건 할당량**이 적용됩니다(제작·검증·업로드 용도로는 충분합니다).
- 예약 발행은 `privacyStatus=private` + `publishAt`(RFC 3339, 시간대 포함) 조합으로만 동작합니다. `youtube_upload.py --publish-at`이 이 조합을 자동으로 만들고, 이미 지난 시각은 거부합니다.
- 정책과 할당량은 바뀔 수 있으니 업로드가 막히면 Google Cloud Console의 **YouTube Data API v3 → 할당량**과 YouTube 도움말을 먼저 확인하세요.

---

## Jitter 템플릿 11종

| 번호 | key | 이름 | 해상도 | 비율 | FPS | 길이 | 주 용도 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 01 | `flipboard` | 플립보드 훅 | 720×1280 | 9:16 | 30 | 8.8초 | 0~0.6초 썸네일 고정 후 배경·보조 요소 모션, 1씬 기본 훅 |
| 02 | `imageCaption` | 이미지 + 캡션 | 720×1280 | 9:16 | 30 | 4.0초 | 입지도·도면 핵심 영역을 화면 폭 가득(1080) 확대 + Ken Burns |
| 03 | `cards` | 레이어 카드 | 720×1280 | 9:16 | 30 | 3.8초 | 핵심 장점 카드 1~2장, 글자 60px 이상 |
| 04 | `counter` | 초대형 카운터 | **720×900** | **4:5** | 30 | 4.0초 | 전체 세대수 → 잔여 세대 카운트다운 |
| 05 | `progressRing` | 원형 진행률 링 | **720×900** | **4:5** | 30 | 4.0초 | 계약률·공정률 강조 (대행사 확인 근거 있을 때만) |
| 06 | `skyline` | 막대 차트 스카이라인 | 720×1280 | 9:16 | 30 | 4.0초 | 타입별 세대수·블록별 규모 비교 |
| 07 | `route` | 경로 타이포 흐름 | 720×1280 | 9:16 | 30 | 6.0초 | 단지 → 직장·역·고속도로 연결 |
| 08 | `parallax` | 패럴랙스 캐러셀 | 720×1280 | 9:16 | 30 | 7.5초 | 조감도·실내 고화질 사진 2~3장 세로 카드 전환 |
| 09 | `beforeAfter` | 전/후 비교 슬라이더 | 720×1280 | 9:16 | 30 | 10.0초 | 현재 현장 사진 vs 완공 투시도(CG) 비교 |
| 10 | `triptych` | 가로 3분할 스토리 | 720×1280 | 9:16 | 30 | 4.0초 | 안전·에너지·편의 등 3가지 시스템 한 화면 |
| 11 | `fashionStory` | 매거진 커버 스토리 | 720×1280 | 9:16 | 30 | 4.0초 | 입주 예정일·커뮤니티·라이프스타일 감성 컷 |

- **주의: 04_counter·05_progressRing 원본은 720×900(4:5)** 입니다. 최종 출력 9:16(1080×1920)에서는 위아래를 배경으로 채우거나 중앙에 배치해야 합니다.
- 원본 Jitter 영상 파일은 저작물이라 이 저장소에 넣지 않았습니다. 모션을 참고해 Remotion 등으로 직접 재현합니다.
- 자세한 내용과 JSON은 [`templates/catalog.json`](templates/catalog.json), [`templates/README.md`](templates/README.md)을 보세요.

---

## 자주 묻는 질문

- **프로그램이나 파이썬을 따로 설치해야 하나요?** 아니요. 피클에게 맡기면 피클이 알아서 설치·실행합니다.
- **Fish Audio 키가 없어도 되나요?** 네. 나레이션은 **피클 기본(무료) 나레이션**이 기본값입니다. Fish Audio는 원하는 사람만 추가로 연결하는 선택 옵션입니다.
- **사진은 어디에 넣나요?** 공식 홈페이지에서 받은 사진·PDF는 `assets/auto/`, 직접 찍거나 받은 사진은 `assets/manual/`에 둡니다. 공식 홈페이지 주소를 알려주면 피클이 알아서 모아 줍니다.
- **유튜브 로그인 창에서 "액세스 차단됨"이 나와요.** Google Cloud Console의 `OAuth 동의 화면` → `테스트 사용자`에 내 구글 이메일을 추가했는지 확인하세요.
- **잔여 세대 확인 후 12시간이 지났다고 해요.** 대행사에 다시 확인해 숫자를 알려주면 피클이 `inventory.json`을 갱신합니다. 이 검사를 끄거나 우회하지 않습니다.

---

<details>
<summary><b>참고: 직접 실행하기 (개발자용)</b></summary>

> 위 1~4번은 피클에게 맡기면 다 해 줍니다. 아래는 터미널에서 직접 실행하고 싶은 개발자분을 위한 내용입니다.

### 준비물
- **Python 3.10 이상** (Windows/Mac 아무거나). 터미널에서 `python3 --version`으로 확인하세요. Windows에서 `python3`가 없으면 `python`으로 바꿔 실행하면 됩니다.
- (영상 업로드 시) Google 계정과 YouTube 채널, Google Cloud 프로젝트
- (영상 제작 시) PC의 제작 도구(Remotion/Claude Code 등) — 이 저장소에는 영상 제작 코드는 없고, 규칙과 데이터 형식만 있습니다.

### ① ZIP 다운로드
GitHub 페이지 오른쪽 위 초록색 **`Code`** 버튼 → **`Download ZIP`** → 압축을 풀어 `bunyang-shorts-template` 폴더를 원하는 위치(예: 문서 폴더)에 둡니다.
(Git을 쓸 줄 알면 `git clone https://github.com/ys2512/bunyang-shorts-template.git` 도 됩니다.)

### ② `.env.example` → `.env.local` 복사 및 값 입력
같은 폴더에서 `.env.example` 파일을 복사해 이름을 **`.env.local`** 로 바꿉니다.
그 파일을 메모장으로 열어 값을 채웁니다.

```dotenv
# 선택: 유료 고품질 TTS를 직접 쓰고 싶을 때만 입력
# FISH_API_KEY=your-api-key-here
YOUTUBE_CLIENT_SECRETS_FILE=client_secret.json
YOUTUBE_TOKEN_FILE=token.json
```

- `FISH_API_KEY`: **선택 옵션**. Fish Audio TTS를 직접 연결할 때만 주석을 풀고 키를 넣습니다. 기본 나레이션은 피클 기본(무료) 나레이션이라 없어도 됩니다.
- `YOUTUBE_CLIENT_SECRETS_FILE`: 위 3번 Google Cloud Console 안내의 5단계에서 받은 JSON을 `client_secret.json`으로 이름을 바꿔 이 폴더에 둡니다.
- 처음 업로드할 때 브라우저가 열리며 Google 로그인을 물어봅니다. 승인하면 `token.json`이 자동으로 만들어집니다.

> `.env.local`, `client_secret.json`, `token.json`은 `.gitignore`에 들어 있어 실수로 커밋되지 않습니다. **이 파일들의 내용을 채팅·스크린샷·이슈에 절대 올리지 마세요.**

### ③ `projects/_template` 복사해서 내 현장 폴더 만들기
`projects/_template` 폴더를 통째로 복사해 `projects/<내_현장_영문_이름>`으로 이름을 바꿉니다. 예: `projects/example-apartment`.
그 안의 파일을 내 현장 정보로 고칩니다.

| 파일 | 고칠 내용 |
| --- | --- |
| `project.json` | `name`(단지명), `totalHouseholds`(총세대수), `websiteUrl`(공식 홈페이지 주소), `contact.phone`(문의번호), `contact.bannedPhones`(쓰면 안 되는 공고문 번호), `hashtags`, `rounds`(라운드별 테마) |
| `inventory.json` | `remaining`(오늘 잔여 세대), `confirmedAt`(오늘 확인한 시각, ISO 8601), `confirmedBy`(누구에게 확인했는지), `maxAgeHours`는 12 유지 |
| `facts.json` | 확인된 사실만 `text`·`source`로 추가. 날짜가 붙은 문구는 `validUntil`(마지막 사용 가능일, `YYYY-MM-DD`)을 반드시 적음 |
| `episodes/ep01.json` | `ep01.example.json`을 복사해 이름을 `ep01.json`으로 바꾸고 문구·장면·`audio.narrationRemaining`을 채움 |
| `assets/auto/` · `assets/manual/` | 공식 홈페이지에서 내려받은 고화질 사진·모집공고 PDF는 `auto/`, 직접 찍은 사진·대행사 제공 사진·VR 캡처는 `manual/`에 둠 |

### ④ AI 어시스턴트(피클 등)에게 운영 지침 학습시키기
AI 어시스턴트에게 이 저장소를 연결한 뒤, 아래 문서와 내 현장 폴더를 읽게 하세요.

1. `docs/00_피클_운영지침_템플릿.md` — 매일 할 일과 절대 하지 말 것
2. `docs/01_분양숏츠_제작규칙_및_교훈.md` — 영상 제작 규칙과 교훈 18개
3. `skills/README.md` — 피클/에이전트가 참고하는 제작 스킬 4종 (필요할 때 꺼내 보는 참고)
4. `projects/<내_현장>/` 의 파일들

예시 지시문:
> "이 저장소의 `docs/00_피클_운영지침_템플릿.md`와 `docs/01_분양숏츠_제작규칙_및_교훈.md`, `projects/example-apartment/`를 읽고 내 분양 숏츠 업로드를 맡아 줘. 매일 먼저 잔여 세대 수를 물어보고, 게이트 검사를 통과한 영상만 업로드해."

### ⑤ 매일 반복: 잔여 세대 확인 → 게이트 검사 → 유튜브 업로드

**1) 잔여 세대 확인 (매일 아침, 대행사에 확인한 값을 받아서)**
`projects/<내_현장>/inventory.json`을 열어 `remaining`, `confirmedAt`(지금 시각), `confirmedBy`, `confirmedNote`를 고치고 `history`에 한 줄 추가합니다.
확인 후 **12시간이 지나면** 게이트가 업로드를 막습니다.

**2) 게이트 검사 — 통과해야만 업로드**
```bash
# 내 현장의 특정 편 검사 (실제 사용 예)
python3 scripts/check_gate.py --project projects/example-apartment --episode ep01

# 예제 데이터로 동작 확인 (예제 inventory confirmedAt이 2026-01-01 09:00이므로 시각을 맞춰 실행)
python3 scripts/check_gate.py --project projects/_template --now 2026-01-01T10:00:00+09:00
```
결과가 `PASS`이면 다음으로, `FAIL`이 하나라도 있으면 **업로드하지 말고** 실패 사유를 담당자에게 보고합니다.

검사 항목:

| 검사 | 기준 | 실패 시 |
| --- | --- | --- |
| 잔여 세대 0 | `remaining > 0` | 분양 완료 — 업로드 중단, 기존 영상 비공개 전환 여부를 담당자에게 질문 |
| 확인 시각 | `confirmedAt`이 현재부터 `maxAgeHours`(12시간) 이내 | 다시 확인 요청 |
| 숫자 대조 | `epNN.json`의 `audio.narrationRemaining == inventory.remaining` | 다시 렌더 요청 |
| 날짜 문구 | 사용한 사실의 `validUntil`이 오늘 이전이 아님 | 그 문구를 뺀 편으로 다시 렌더 요청 |
| 금지 번호 | 제목·설명·영상 JSON 어디에도 `bannedPhones`가 없음 | 금지 번호를 문의번호로 교체 |

**3) 유튜브 업로드 (기본은 비공개 → 예약 발행)**
```bash
# 먼저 연습(실제 업로드 안 함)
python3 scripts/youtube_upload.py --dry-run \
  --project projects/example-apartment --episode ep01 \
  --video out/ep01.mp4 \
  --title "예시 아파트 퍼스트시티 잔여 1세대 | 역세권 바로 옆" \
  --description-file out/ep01_description.txt \
  --publish-at 2026-12-23T19:30:00+09:00 --paid-promotion

# 실제 업로드 (예약 발행 + 설명 고지 + 업로드 기록 추가)
python3 scripts/youtube_upload.py \
  --project projects/example-apartment --episode ep01 --category 입지 \
  --video out/ep01.mp4 \
  --title "예시 아파트 퍼스트시티 잔여 1세대 | 역세권 바로 옆" \
  --description-file out/ep01_description.txt \
  --publish-at 2026-12-23T19:30:00+09:00 --paid-promotion \
  --log-csv projects/example-apartment/upload_log.csv
```
(업로드용 패키지가 없다면 먼저 `python3 -m pip install -r scripts/requirements.txt`)

주요 옵션:

| 옵션 | 설명 |
| --- | --- |
| `--privacy private\|unlisted\|public` | 기본값 `private`. 예약 발행(`--publish-at`)을 쓰면 자동으로 `private`로 올려 예약 상태가 됨 |
| `--publish-at 2026-12-23T19:30:00+09:00` | 예약 발행 시각. 시간대(+09:00)를 꼭 붙임 |
| `--title`, `--description` / `--description-file` | 제목(100자 이내), 설명(5000자 이내) |
| `--tags "예시,분양,숏츠"` | 선택. 쉼표 구분 |
| `--paid-promotion` | 설명 끝에 유료 광고 고지 문구가 없으면 자동 추가 (권장: 항상 켜기) |
| `--thumbnail thumb.png` | 첫 프레임 썸네일 업로드(채널에서 맞춤 썸네일이 허용될 때만) |
| `--dry-run` | 파일·문구·예약 시각·금지 번호만 검사하고 실제 업로드는 하지 않음 |
| `--project`, `--episode`, `--category`, `--log-csv` | 금지 번호 검사, `upload_log.csv` 자동 한 줄 기록 |

**4) 기록과 보고**
업로드가 끝나면 `upload_log.csv`에 자동으로 한 줄이 추가됩니다(`--log-csv` 지정 시). 담당자에게는 짧게 보고합니다.
> "ep01 업로드 완료 · 잔여 1세대 기준 · 예약 12/23 19:30 · https://youtu.be/xxxx"

### 문제 해결

- **`check_gate.py`가 "확인 후 12시간 초과"로 실패**: 잔여 세대 수를 다시 확인하고 `inventory.json`의 `confirmedAt`을 현재 시각으로 고치세요. 이 검사를 끄거나 우회하지 않습니다.
- **`zsh: command not found: python3`**: `python`으로 실행해 보세요(Windows). 설치가 안 돼 있으면 python.org에서 Python 3를 설치하세요.
- **`youtube_upload.py`에서 `invalid_grant` 오류**: `token.json`을 삭제하고 다시 실행해 브라우저 로그인을 새로 하세요.
- **업로드 할당량 초과**: YouTube Data API v3의 **할당량** 화면에서 남은 양을 확인하세요(업로드 전용 하루 100건).
- **예약 발행이 안 됨**: `--publish-at`에 시간대를 붙였는지(`+09:00`), 시각이 미래인지 확인하세요. 예약 발행은 `privacyStatus=private`일 때만 동작합니다.
- **유료 프로모션 고지**: YouTube API에는 '유료 프로모션' 체크박스를 직접 켜는 필드가 없습니다. `--paid-promotion`으로 설명에 고지 문구를 넣고, 채널에서 필요하면 YouTube Studio 영상 세부정보의 '유료 프로모션' 항목도 함께 확인하세요.

</details>

## 라이선스

[MIT License](LICENSE)
