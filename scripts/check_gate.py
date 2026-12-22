#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""분양 숏츠 업로드 전 품질 게이트 검사 (Python 3 표준 라이브러리만 사용).

검사 항목
  1. inventory.json의 confirmedAt이 maxAgeHours(기본 12시간) 이내인지
  2. remaining == 0이면 즉시 중단 (분양 완료)
  3. 편 JSON의 audio.narrationRemaining == inventory.remaining 인지
  4. facts.json / 편 JSON의 validUntil(마지막 사용 가능일) 기한 초과 여부
  5. 제목·설명 등 편 JSON 어디에도 project.json의 bannedPhones가 없는지

사용 예
  python3 scripts/check_gate.py --project projects/example-apartment --episode ep01
  python3 scripts/check_gate.py --project projects/_template --now 2026-01-01T10:00:00+09:00
  python3 scripts/check_gate.py --project projects/_template --episode ep01 --json

종료 코드: 0 = PASS / 1 = FAIL(업로드 금지) / 2 = 입력 오류
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterator

SEOUL = timezone(timedelta(hours=9))
DEFAULT_MAX_AGE_HOURS = 12.0
FUTURE_TOLERANCE = timedelta(minutes=5)


class GateInputError(Exception):
    """입력 파일이 없거나 형식이 잘못된 경우 (종료 코드 2)."""


class Report:
    def __init__(self) -> None:
        self.items: list[dict[str, str]] = []

    def add(self, status: str, code: str, title: str, detail: str = "") -> None:
        self.items.append(
            {"status": status, "code": code, "title": title, "detail": detail}
        )

    def ok(self, code: str, title: str, detail: str = "") -> None:
        self.add("PASS", code, title, detail)

    def fail(self, code: str, title: str, detail: str = "") -> None:
        self.add("FAIL", code, title, detail)

    def warn(self, code: str, title: str, detail: str = "") -> None:
        self.add("WARN", code, title, detail)

    @property
    def failed(self) -> bool:
        return any(i["status"] == "FAIL" for i in self.items)

    @property
    def has_warnings(self) -> bool:
        return any(i["status"] == "WARN" for i in self.items)

    @property
    def counts(self) -> dict[str, int]:
        return {
            "pass": sum(1 for i in self.items if i["status"] == "PASS"),
            "warn": sum(1 for i in self.items if i["status"] == "WARN"),
            "fail": sum(1 for i in self.items if i["status"] == "FAIL"),
        }


# ---------------------------------------------------------------------------
# 파싱 도우미
# ---------------------------------------------------------------------------

def parse_datetime(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    s = value.strip()
    if not s:
        return None
    if s.endswith(("Z", "z")):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=SEOUL)
    return dt


def parse_date(value: Any) -> "datetime.date | None":
    if not isinstance(value, str):
        return None
    s = value.strip()
    if len(s) < 10:
        return None
    try:
        return datetime.strptime(s[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def digits_only(value: str) -> str:
    return re.sub(r"\D", "", value or "")


def phone_in_text(text: str, phone: str) -> bool:
    """전화번호 표기(하이픈 유무, 공백 유무)를 모두 잡는다."""
    if not text or not phone:
        return False
    phone_s = str(phone).strip()
    if phone_s and phone_s in text:
        return True
    d = digits_only(phone_s)
    if not d:
        return False
    return d in digits_only(text)


def iter_strings(obj: Any, path: str = "") -> Iterator[tuple[str, str]]:
    if isinstance(obj, str):
        yield path, obj
    elif isinstance(obj, dict):
        for key, value in obj.items():
            child = f"{path}.{key}" if path else str(key)
            yield from iter_strings(value, child)
    elif isinstance(obj, list):
        for idx, value in enumerate(obj):
            yield from iter_strings(value, f"{path}[{idx}]")


def shorten(text: str, n: int = 60) -> str:
    t = " ".join(text.split())
    return t if len(t) <= n else t[: n - 1] + "…"


def load_json(path: Path, label: str) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise GateInputError(f"{label} 파일을 찾을 수 없습니다: {path}")
    except json.JSONDecodeError as exc:
        raise GateInputError(f"{label} JSON 형식 오류: {path} ({exc})")


def resolve_project_dir(value: str) -> Path:
    p = Path(value)
    if p.exists():
        return p
    # 스크립트 위치 기준 저장소 루트에서도 찾아본다
    alt = Path(__file__).resolve().parent.parent / value
    if alt.exists():
        return alt
    return p


def resolve_episode(ep_dir: Path, value: str) -> Path | None:
    p = Path(value)
    if p.is_file():
        return p
    candidates = [
        ep_dir / value,
        ep_dir / f"{value}.json",
        ep_dir / f"{value}.example.json",
        ep_dir / p.name,
        ep_dir / f"{p.name}.json",
    ]
    for cand in candidates:
        if cand.is_file():
            return cand
    return None


def collect_banned_phones(project: dict[str, Any]) -> list[str]:
    out: list[str] = []

    def grab(container: Any, key: str) -> None:
        if not isinstance(container, dict):
            return
        value = container.get(key)
        if isinstance(value, str) and value.strip():
            out.append(value.strip())
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, (str, int)) and str(item).strip():
                    out.append(str(item).strip())

    grab(project, "bannedPhones")
    grab(project.get("contact"), "bannedPhones")
    grab(project.get("gate"), "bannedPhones")
    # 중복 제거(순서 유지)
    seen: set[str] = set()
    unique: list[str] = []
    for phone in out:
        if phone not in seen:
            seen.add(phone)
            unique.append(phone)
    return unique


def first_text(mapping: Any, *keys: str) -> str:
    if not isinstance(mapping, dict):
        return ""
    for key in keys:
        value = mapping.get(key)
        if isinstance(value, str) and value.strip():
            return value
    return ""


# ---------------------------------------------------------------------------
# 검사 본체
# ---------------------------------------------------------------------------

def run_gate(
    project_dir: Path,
    episode_arg: str | None,
    now: datetime,
    report: Report,
) -> list[Path]:
    if not project_dir.is_dir():
        raise GateInputError(f"현장 폴더를 찾을 수 없습니다: {project_dir}")

    project = load_json(project_dir / "project.json", "project.json")
    inventory = load_json(project_dir / "inventory.json", "inventory.json")
    if not isinstance(project, dict):
        raise GateInputError("project.json의 최상위가 JSON 객체가 아닙니다.")
    if not isinstance(inventory, dict):
        raise GateInputError("inventory.json의 최상위가 JSON 객체가 아닙니다.")

    facts_path = project_dir / "facts.json"
    if facts_path.exists():
        facts_doc = load_json(facts_path, "facts.json")
        facts = facts_doc.get("facts", []) if isinstance(facts_doc, dict) else []
        if not isinstance(facts, list):
            facts = []
    else:
        facts = []
        report.warn("facts-missing", "facts.json 없음", "facts.json이 없어 날짜 문구 기한 검사를 건너뜁니다.")

    today = now.astimezone(SEOUL).date() if now.tzinfo else now.date()

    # --- 1) 잔여 세대 수 ---
    remaining = inventory.get("remaining")
    remaining_is_int = isinstance(remaining, int) and not isinstance(remaining, bool)
    if not remaining_is_int:
        report.fail("remaining-invalid", "잔여 세대 수", f"inventory.json의 remaining이 정수가 아닙니다: {remaining!r}")
    elif remaining < 0:
        report.fail("remaining-negative", "잔여 세대 수", f"remaining이 음수입니다: {remaining}")
    elif remaining == 0:
        report.fail(
            "remaining-zero",
            "잔여 0세대",
            "분양 완료 상태입니다. 업로드를 즉시 중단하고, 올라가 있는 잔여 세대 영상을 비공개로 돌릴지 담당자에게 확인하세요.",
        )
    else:
        report.ok("remaining", "잔여 세대", f"{remaining}세대 (0세대 아님)")

    # --- 2) confirmedAt 12시간 게이트 ---
    max_age_hours = inventory.get("maxAgeHours")
    if isinstance(max_age_hours, bool) or not isinstance(max_age_hours, (int, float)) or max_age_hours <= 0:
        gate = project.get("gate")
        fallback = gate.get("maxAgeHours") if isinstance(gate, dict) else None
        if isinstance(fallback, (int, float)) and not isinstance(fallback, bool) and fallback > 0:
            max_age_hours = float(fallback)
        else:
            max_age_hours = DEFAULT_MAX_AGE_HOURS
    max_age_hours = float(max_age_hours)

    confirmed_at = parse_datetime(inventory.get("confirmedAt"))
    if confirmed_at is None:
        report.fail(
            "confirmedAt-missing",
            "잔여 확인 시각",
            f"inventory.json의 confirmedAt이 없거나 ISO 8601 형식이 아닙니다: {inventory.get('confirmedAt')!r}",
        )
    else:
        age = now - confirmed_at
        age_hours = age.total_seconds() / 3600.0
        if age < -FUTURE_TOLERANCE:
            report.fail(
                "confirmedAt-future",
                "잔여 확인 시각",
                f"confirmedAt이 현재보다 미래입니다: {confirmed_at.isoformat()} (기준 {now.isoformat()})",
            )
        elif age_hours > max_age_hours:
            report.fail(
                "confirmedAt-stale",
                "잔여 확인 시각",
                f"확인 후 {age_hours:.1f}시간 경과 (기준 {max_age_hours:g}시간, 확인 시각 {confirmed_at.isoformat()}). "
                "잔여 세대를 다시 확인하고 inventory.json의 confirmedAt을 갱신하세요.",
            )
        else:
            shown_age = max(age_hours, 0.0)
            report.ok(
                "confirmedAt",
                "잔여 확인 시각",
                f"{confirmed_at.isoformat()} ({shown_age:.1f}시간 전, 기준 {max_age_hours:g}시간 이내)",
            )

    confirmed_by = inventory.get("confirmedBy")
    if not (isinstance(confirmed_by, str) and confirmed_by.strip()):
        report.warn("confirmedBy", "확인 출처", "inventory.json의 confirmedBy(누구에게 확인했는지)가 비어 있습니다.")

    # --- 3) 편 검사 ---
    ep_dir = project_dir / "episodes"
    episode_paths: list[Path] = []
    if episode_arg:
        found = resolve_episode(ep_dir, episode_arg)
        if found is None:
            raise GateInputError(
                f"편 파일을 찾을 수 없습니다: {episode_arg!r} (검색 위치: {ep_dir})"
            )
        episode_paths = [found]
    elif ep_dir.is_dir():
        episode_paths = sorted(p for p in ep_dir.glob("*.json") if p.is_file())
        if not episode_paths:
            report.warn(
                "episodes-empty",
                "편 파일",
                "episodes/ 폴더에 검사할 JSON이 없습니다. --episode ep01 처럼 지정하세요. (잔여 세대 게이트만 검사)",
            )
    else:
        report.warn("episodes-missing", "episodes/ 폴더 없음", f"폴더를 찾을 수 없습니다: {ep_dir}")

    banned_phones = collect_banned_phones(project)
    if not banned_phones:
        report.warn("bannedPhones-empty", "금지 번호 목록", "project.json의 bannedPhones가 비어 있습니다. 공고문 번호 등을 추가하세요.")

    for ep_path in episode_paths:
        episode = load_json(ep_path, ep_path.name)
        if not isinstance(episode, dict):
            raise GateInputError(f"{ep_path.name}의 최상위가 JSON 객체가 아닙니다.")
        label = ep_path.stem

        # 3-a) narrationRemaining 일치
        audio = episode.get("audio") if isinstance(episode.get("audio"), dict) else {}
        narration_remaining = audio.get("narrationRemaining")
        if isinstance(narration_remaining, bool) or not isinstance(narration_remaining, int):
            report.fail(
                "narrationRemaining",
                f"{label} 잔여 수 기준",
                "episodes JSON의 audio.narrationRemaining이 없거나 정수가 아닙니다.",
            )
        elif remaining_is_int:
            if narration_remaining != remaining:
                report.fail(
                    "remaining-match",
                    f"{label} 잔여 수 일치",
                    f"영상 기준 narrationRemaining={narration_remaining} / 현재 remaining={remaining}. "
                    "숫자가 다릅니다. 올리지 말고 담당자에게 다시 렌더를 요청하세요.",
                )
            else:
                report.ok(
                    "remaining-match",
                    f"{label} 잔여 수 일치",
                    f"narrationRemaining={narration_remaining} / 현재 remaining={remaining}",
                )

        # 3-b) 금지 번호 검사 (편 JSON 전체 문자열 — 제목·설명 포함)
        hits: list[tuple[str, str, str]] = []
        for phone in banned_phones:
            for path, text in iter_strings(episode):
                if phone_in_text(text, phone):
                    hits.append((phone, path, text))
        if hits:
            for phone, path, text in hits[:20]:
                report.fail(
                    "banned-phone",
                    f"{label} 금지 번호",
                    f"금지 번호 '{phone}'이(가) {path}에 들어 있습니다: \"{shorten(text)}\". 문의번호로 바꾸세요.",
                )
            if len(hits) > 20:
                report.warn("banned-phone-more", f"{label} 금지 번호", f"추가로 {len(hits) - 20}건 더 있습니다.")
        else:
            report.ok(
                "banned-phone",
                f"{label} 금지 번호",
                f"금지 번호 {len(banned_phones)}종 · 검출 0건"
                if banned_phones
                else "검사할 금지 번호 없음",
            )

        # 3-c) 편 JSON의 자체 날짜 기한 (validUntil / expiresAt / expire)
        upload_section = episode.get("upload") if isinstance(episode.get("upload"), dict) else {}
        date_fields: list[tuple[str, Any]] = []
        for container_name, container in (("episode", episode), ("upload", upload_section)):
            for key in ("validUntil", "expiresAt", "expire"):
                if key in container and container[key] not in (None, ""):
                    date_fields.append((f"{container_name}.{key}", container[key]))
        for where, value in date_fields:
            parsed = parse_date(value)
            if parsed is None:
                report.warn(
                    "episode-date-format",
                    f"{label} 날짜 문구 기한",
                    f"{where}={value!r} — 날짜(YYYY-MM-DD)로 해석할 수 없습니다.",
                )
            elif parsed < today:
                report.fail(
                    "episode-expired",
                    f"{label} 날짜 문구 기한",
                    f"{where}={parsed.isoformat()} — 오늘({today.isoformat()}) 기준 기한이 지났습니다. 이 편은 올리지 마세요.",
                )
            elif parsed == today:
                report.warn(
                    "episode-expires-today",
                    f"{label} 날짜 문구 기한",
                    f"{where}={parsed.isoformat()} — 오늘이 마지막 사용일입니다.",
                )
            else:
                report.ok(
                    "episode-date",
                    f"{label} 날짜 문구 기한",
                    f"{where}={parsed.isoformat()} (오늘 {today.isoformat()}, 기한 내)",
                )

        # 3-d) facts.json의 validUntil 검사 (factIds로 참조했거나 본문에 사실 문구가 있는 것)
        fact_ids: set[str] = set()
        for container in (episode, upload_section):
            ids = container.get("factIds")
            if isinstance(ids, list):
                fact_ids.update(str(x).strip() for x in ids if str(x).strip())
        joined_strings = "\n".join(text for _, text in iter_strings(episode))
        used_facts: list[dict[str, Any]] = []
        for fact in facts:
            if not isinstance(fact, dict):
                continue
            fid = str(fact.get("id", "")).strip()
            ftext = str(fact.get("text", "")).strip()
            used = (fid and fid in fact_ids) or (ftext and ftext in joined_strings)
            if used:
                used_facts.append(fact)

        if not facts:
            report.warn("facts-empty", f"{label} 사실 목록", "facts.json에 확인된 사실이 없습니다.")
        elif not used_facts:
            report.warn(
                "facts-unlinked",
                f"{label} 사실 목록",
                "facts.json의 어떤 사실도 이 편과 연결되지 않았습니다 (factIds 또는 본문 문구 일치 없음). 사실 대조를 확인하세요.",
            )
        else:
            for fact in used_facts:
                fid = str(fact.get("id", "?"))
                ftext = shorten(str(fact.get("text", "")), 40)
                valid_until = fact.get("validUntil")
                if valid_until in (None, ""):
                    report.ok(f"fact-{fid}", f"{label} 사실 {fid}", f"\"{ftext}\" — 기한 없음")
                    continue
                parsed = parse_date(valid_until)
                if parsed is None:
                    report.warn(
                        "fact-date-format",
                        f"{label} 사실 {fid}",
                        f"validUntil={valid_until!r} — 날짜(YYYY-MM-DD)로 해석할 수 없습니다.",
                    )
                elif parsed < today:
                    report.fail(
                        "fact-expired",
                        f"{label} 사실 {fid} 기한 만료",
                        f"\"{ftext}\" validUntil={parsed.isoformat()} — 오늘({today.isoformat()}) 기준 기한이 지났습니다. 이 문구를 뺀 편으로 다시 렌더하세요.",
                    )
                elif parsed == today:
                    report.warn(
                        "fact-expires-today",
                        f"{label} 사실 {fid}",
                        f"\"{ftext}\" validUntil={parsed.isoformat()} — 오늘이 마지막 사용일입니다.",
                    )
                else:
                    report.ok(
                        f"fact-{fid}",
                        f"{label} 사실 {fid} 기한",
                        f"\"{ftext}\" validUntil={parsed.isoformat()} (오늘 {today.isoformat()}, 기한 내)",
                    )

        # 3-e) 참고: 제목·설명 기본 점검 (경고만)
        title = first_text(upload_section, "title") or first_text(episode, "title")
        description = first_text(upload_section, "description") or first_text(episode, "description")
        if not title:
            report.warn("title-missing", f"{label} 제목", "upload.title이 비어 있습니다.")
        elif len(title) > 100:
            report.warn("title-long", f"{label} 제목", f"제목이 {len(title)}자입니다 (YouTube 최대 100자).")

        contact = project.get("contact") if isinstance(project.get("contact"), dict) else {}
        allowed_phone = contact.get("phone")
        if description and isinstance(allowed_phone, str) and allowed_phone.strip():
            if not phone_in_text(description, allowed_phone):
                report.warn(
                    "description-phone",
                    f"{label} 설명 문의번호",
                    f"설명에 문의번호({allowed_phone})가 보이지 않습니다.",
                )

    return episode_paths


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="분양 숏츠 업로드 전 품질 게이트 검사 (Python 3 표준 라이브러리만 사용)"
    )
    p.add_argument(
        "--project",
        default="projects/_template",
        help="현장 폴더 (project.json, inventory.json, facts.json, episodes/ 가 있는 폴더). 기본: projects/_template",
    )
    p.add_argument(
        "--episode",
        default=None,
        help="검사할 편 (예: ep01 또는 ep01.example). 생략하면 episodes/의 모든 *.json 검사",
    )
    p.add_argument(
        "--now",
        default=None,
        help="기준 시각 (ISO 8601, 예: 2026-01-01T10:00:00+09:00). 테스트·재현용. 생략하면 현재 시각",
    )
    p.add_argument("--json", action="store_true", help="결과를 JSON으로 출력")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.now:
        now = parse_datetime(args.now)
        if now is None:
            print(f"[ERROR] --now 값을 해석할 수 없습니다: {args.now!r} (예: 2026-01-01T10:00:00+09:00)", file=sys.stderr)
            return 2
    else:
        now = datetime.now(SEOUL)

    project_dir = resolve_project_dir(args.project)
    report = Report()

    try:
        episode_paths = run_gate(project_dir, args.episode, now, report)
    except GateInputError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2

    passed = not report.failed
    exit_code = 0 if passed else 1

    if args.json:
        payload = {
            "ok": passed,
            "project": str(project_dir),
            "episodes": [str(p) for p in episode_paths],
            "checkedAt": now.isoformat(),
            "counts": report.counts,
            "items": report.items,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return exit_code

    print(f"=== 업로드 전 품질 게이트 검사: {project_dir} ===")
    print(f"기준 시각: {now.isoformat()}")
    if episode_paths:
        print("편 파일: " + ", ".join(p.name for p in episode_paths))
    print("")
    for item in report.items:
        icon = item["status"]
        detail = f" — {item['detail']}" if item["detail"] else ""
        print(f"[{icon}] {item['title']}{detail}")
    print("")
    counts = report.counts
    if report.failed:
        print(f"결과: FAIL — 업로드하지 마세요. FAIL {counts['fail']}건을 해결하고 다시 실행하세요.")
    elif report.has_warnings:
        print(f"결과: PASS (경고 {counts['warn']}건) — 업로드 가능. 경고 항목을 확인하세요.")
    else:
        print("결과: PASS — 업로드 가능")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
