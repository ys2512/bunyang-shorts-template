# 제작 스킬 4종 (`skills/`)

피클·AI 에이전트가 분양 숏츠를 기획하고 문구·이미지·입지 강점을 정리할 때 **필요할 때 꺼내 보는 참고 스킬**입니다.
[`revfactory/harness-100`](https://github.com/revfactory/harness-100)(Apache-2.0)의 한국어 스킬 4개를 가져와, 이 템플릿의 규칙에 맞는 안내를 덧붙였습니다. 출처와 변경 내역은 [`NOTICE.md`](NOTICE.md)를 보세요.

> ⚠️ **최우선 규칙 — 모든 스킬보다 이 규칙이 먼저입니다** (`docs/01_분양숏츠_제작규칙_및_교훈.md`)
> 1. **3초 이후 하단 상시 번호 띠**: 3.0초부터 엔딩 직전까지 화면 하단 세이프존 위(`y ≈ 1380~1500`)에 `분양문의 {문의번호}` 띠를 계속 노출합니다.
> 2. **엔딩 2.5초**: 마지막 씬(17.5~20초)은 2.5초 엔딩 카드입니다.
> 3. **사실 기반 수치**: 숫자·사실은 `facts.json`의 "확인된 사실"만 씁니다. 잔여 세대는 `inventory.json`(12시간 확인 게이트), 날짜 문구는 `validUntil` 기한 내에만. 금지 표현·분양가·금지 번호는 쓰지 않습니다.
>
> 스킬 문서 안의 통계·사례·예시 문구는 **패턴을 이해하기 위한 예시**이며, 우리 단지의 사실이 아닙니다. 두 규칙이 부딪히면 항상 `docs/01`과 `scripts/check_gate.py`가 이깁니다.

## 언제 어떤 스킬을 꺼내 쓰나

| 스킬 | 언제 꺼내 쓰나 | 파일 |
| --- | --- | --- |
| **hook-writing** | 첫 3~5초(씬1) 훅 문구가 약할 때. 15가지 훅 패턴과 훅-썸네일-제목 정합성으로 아이디어를 돌릴 때 | [`hook-writing/SKILL.md`](hook-writing/SKILL.md) |
| **image-prompt-engineering** | AI로 보조 배경·분위기 컷·개념 일러스트를 만들 때. 5-Layer 프롬프트 구조, 스타일·구도 키워드, 시리즈 일관성, 네거티브 프롬프트가 필요할 때 | [`image-prompt-engineering/SKILL.md`](image-prompt-engineering/SKILL.md) |
| **location-scoring** | 입지 강점을 정리해 이번 편에서 무엇을 다룰지 고를 때(내부 기획·검토용). 교통·학군·개발 호재를 같은 기준으로 비교할 때 | [`location-scoring/SKILL.md`](location-scoring/SKILL.md) |
| **ad-copywriting-formulas** | 카피 구조(AIDA·PAS·BAB·4Ps·SLAP·FAB)와 CTA·제목·설명 글자수 기준이 필요할 때. 엔딩 문구와 문의 유도를 설계할 때 | [`ad-copywriting-formulas/SKILL.md`](ad-copywriting-formulas/SKILL.md) |

## 편 하나를 만들 때의 흐름

1. `facts.json`의 확인된 사실과 `episodes/epNN.json`의 라운드 계획을 먼저 본다.
2. **hook-writing** + **ad-copywriting-formulas**로 씬1 훅·본문·엔딩 문구를 잡는다 (확인된 사실만, 20초·4씬 분량).
3. 문구를 `facts.json`과 한 줄씩 대조한다(사실 대조).
4. 사진은 `assets/auto`·`assets/manual`의 공식 사진·투시도를 먼저 쓰고, 보조 컷이 필요할 때만 **image-prompt-engineering**으로 프롬프트를 만든다(이미지 안에는 글자를 굽지 않음).
5. 스틸 5장(썸네일 1 · 스틸 4 · 세이프존 가이드 1)으로 승인 게이트를 거친다 → 렌더 → `scripts/check_gate.py` → 업로드.
6. **location-scoring**은 새 현장을 처음 기획할 때나 편별 입지 강점을 고를 때 내부 메모로만 쓰고, 점수·투자 의견을 영상 문구로 내보내지 않는다.

## 출처·라이선스

- 원본: `revfactory/harness-100` (Apache License 2.0, Copyright 2026 Robin), `main` `8e8d35c`
- 원문 라이선스 전문: [`LICENSE-Apache-2.0.txt`](LICENSE-Apache-2.0.txt)
- 가져온 원본과 변경 내역: [`NOTICE.md`](NOTICE.md)
- 각 `SKILL.md` 첫머리에 `Source: revfactory/harness-100 (Apache-2.0)` 표기가 있습니다.
