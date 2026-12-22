#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""YouTube Data API v3 업로드 스크립트 (분양 숏츠용).

기능
  - 기본 비공개(private) 업로드, --publish-at 으로 예약 발행 (RFC 3339, 시간대 포함)
  - --paid-promotion: 설명에 유료 광고 고지 문구가 없으면 자동 추가
  - selfDeclaredMadeForKids=False 고정 (아동용 아님)
  - --dry-run: 실제 업로드 없이 입력·게이트·정책 검사만
  - --project: 같은 현장의 check_gate.py 검사를 먼저 통과해야 업로드 (금지 번호·12시간·잔여 수·날짜)
  - --log-csv: 업로드 성공 시 upload_log.csv에 한 줄 추가

준비
  python3 -m pip install -r scripts/requirements.txt
  .env.local (또는 환경 변수)에 YOUTUBE_CLIENT_SECRETS_FILE, YOUTUBE_TOKEN_FILE 지정

사용 예
  python3 scripts/youtube_upload.py --dry-run --project projects/_template --episode ep01 \\
    --video out/ep01.mp4 --title "예시 아파트 퍼스트시티 잔여 1세대 | 역세권 바로 옆" \\
    --description-file out/ep01_description.txt --publish-at 2026-12-23T19:30:00+09:00 --paid-promotion

  python3 scripts/youtube_upload.py --project projects/example-apartment --episode ep01 --category 입지 \\
    --video out/ep01.mp4 --title "..." --description-file out/ep01_description.txt \\
    --publish-at 2026-12-23T19:30:00+09:00 --paid-promotion \\
    --log-csv projects/example-apartment/upload_log.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

SEOUL = timezone(timedelta(hours=9))
REPO_ROOT = Path(__file__).resolve().parent.parent
UPLOAD_SCOPE = "https://www.googleapis.com/auth/youtube.upload"
PAID_DISCLOSURE = (
    "본 영상은 분양 홍보를 위한 유료 광고를 포함합니다. "
    "이미지는 CG로 실제와 다를 수 있습니다."
)
LOG_HEADER = [
    "업로드일",
    "편",
    "카테고리",
    "파일",
    "업로드 시점 잔여 세대",
    "잔여 확인 시각",
    "확인한 사람",
    "제목",
    "유료 프로모션 표시",
    "영상 주소",
    "메모",
]


class UploadError(Exception):
    """사용자 입력·정책 위반 (종료 코드 2)."""


# ---------------------------------------------------------------------------
# 환경 변수(.env.local) 읽기
# ---------------------------------------------------------------------------

def load_env_file(path: Path) -> None:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        if key and key not in os.environ:
            os.environ[key] = value


def load_env_files() -> None:
    seen: set[Path] = set()
    for base in (Path.cwd(), REPO_ROOT):
        for name in (".env.local", ".env"):
            path = (base / name).resolve()
            if path not in seen and path.is_file():
                seen.add(path)
                load_env_file(path)


def resolve_input_path(value: str) -> Path:
    """상대 경로는 현재 폴더 → 저장소 루트 순으로 찾는다."""
    p = Path(value).expanduser()
    if p.is_absolute() or p.exists():
        return p
    alt = REPO_ROOT / p
    if alt.exists():
        return alt
    return p


# ---------------------------------------------------------------------------
# 입력·정책 검사
# ---------------------------------------------------------------------------

def parse_aware_datetime(value: str) -> datetime:
    s = value.strip()
    if s.endswith(("Z", "z")):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
    except ValueError as exc:
        raise UploadError(
            f"--publish-at 형식을 해석할 수 없습니다: {value!r} (예: 2026-12-23T19:30:00+09:00)"
        ) from exc
    if dt.tzinfo is None:
        raise UploadError(
            f"--publish-at에는 시간대가 필요합니다: {value!r} (예: 2026-12-23T19:30:00+09:00)"
        )
    return dt


def format_kst(dt: datetime) -> str:
    return dt.astimezone(SEOUL).isoformat()


def build_status(
    privacy: str,
    publish_at: str | None,
    made_for_kids: bool,
    now: datetime,
) -> tuple[dict[str, Any], str | None]:
    """YouTube videos.insert status 본문과 안내 문구를 만든다."""
    status: dict[str, Any] = {
        "privacyStatus": privacy,
        "selfDeclaredMadeForKids": bool(made_for_kids),
    }
    note: str | None = None
    if publish_at:
        publish_dt = parse_aware_datetime(publish_at)
        if publish_dt <= now:
            raise UploadError(
                f"--publish-at 시각이 이미 지났습니다: {publish_at} (현재 {format_kst(now)})"
            )
        if privacy != "private":
            raise UploadError(
                "예약 발행은 privacyStatus=private일 때만 동작합니다. --privacy를 private로 두거나 "
                "--publish-at을 빼세요."
            )
        # YouTube API는 RFC 3339(시간대 포함) 형식을 요구한다
        status["privacyStatus"] = "private"
        status["publishAt"] = publish_dt.isoformat(timespec="seconds")
        note = "예약 발행: 업로드 직후에는 비공개이고 지정 시각에 자동 공개됩니다."
    return status, note


def add_paid_disclosure(description: str) -> tuple[str, bool]:
    """유료 광고 고지 문구가 없으면 설명 끝에 추가한다."""
    if PAID_DISCLOSURE in description:
        return description, False
    if "유료 광고" in description and "포함" in description:
        return description, False
    text = description.rstrip()
    if text:
        return text + "\n\n" + PAID_DISCLOSURE, True
    return PAID_DISCLOSURE, True


def validate_snippet(
    title: str,
    description: str,
    tags: list[str],
) -> None:
    if not title.strip():
        raise UploadError("제목(--title)이 비어 있습니다.")
    if len(title) > 100:
        raise UploadError(f"제목이 YouTube 최대 길이(100자)를 넘습니다: {len(title)}자")
    if "<" in title or ">" in title:
        raise UploadError("제목에 '<' 또는 '>' 문자를 쓸 수 없습니다(YouTube 규칙).")
    if len(description) > 5000:
        raise UploadError(f"설명이 YouTube 최대 길이(5000자)를 넘습니다: {len(description)}자")
    if "<" in description or ">" in description:
        raise UploadError("설명에 '<' 또는 '>' 문자를 쓸 수 없습니다(YouTube 규칙).")
    if tags:
        if any("," in t for t in tags):
            raise UploadError("태그 하나 안에 쉼표(,)를 넣지 마세요. --tags에서 쉼표로 구분합니다.")
        if sum(len(t) + 1 for t in tags) > 500:
            raise UploadError("태그 전체 길이가 500자를 넘습니다.")
        if any(len(t) > 100 for t in tags):
            raise UploadError("태그 하나가 100자를 넘습니다.")


def load_project(project_dir: Path) -> dict[str, Any]:
    path = project_dir / "project.json"
    if not path.is_file():
        raise UploadError(f"project.json을 찾을 수 없습니다: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise UploadError(f"project.json JSON 형식 오류: {exc}") from exc
    if not isinstance(data, dict):
        raise UploadError("project.json 최상위가 JSON 객체가 아닙니다.")
    return data


def read_inventory(project_dir: Path) -> dict[str, Any]:
    path = project_dir / "inventory.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise UploadError(f"inventory.json JSON 형식 오류: {exc}") from exc
    return data if isinstance(data, dict) else {}


def check_text_banned_phones(
    project: dict[str, Any],
    title: str,
    description: str,
    tags: list[str],
) -> None:
    """CLI로 직접 넘긴 제목·설명·태그에도 금지 번호가 없는지 검사한다."""
    script_dir = str(Path(__file__).resolve().parent)
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    try:
        import check_gate  # type: ignore
    except Exception as exc:  # pragma: no cover
        raise UploadError(f"check_gate.py를 불러오지 못했습니다: {exc}") from exc

    banned = check_gate.collect_banned_phones(project)
    for label, text in (("제목", title), ("설명", description), ("태그", " ".join(tags))):
        if not text:
            continue
        for phone in banned:
            if check_gate.phone_in_text(text, phone):
                raise UploadError(
                    f"{label}에 금지 번호 '{phone}'이(가) 들어 있습니다. 문의번호로 바꾸세요."
                )


def run_gate_precheck(
    project_dir: Path,
    episode: str | None,
    now: datetime,
) -> None:
    """check_gate.py를 같은 폴더에서 불러와 게이트를 통과해야만 진행한다."""
    script_dir = str(Path(__file__).resolve().parent)
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    try:
        import check_gate  # type: ignore
    except Exception as exc:  # pragma: no cover
        raise UploadError(f"check_gate.py를 불러오지 못했습니다: {exc}") from exc

    report = check_gate.Report()
    try:
        check_gate.run_gate(project_dir, episode, now, report)
    except check_gate.GateInputError as exc:
        raise UploadError(str(exc)) from exc

    if report.failed:
        lines = ["업로드 전 게이트(check_gate.py)를 통과하지 못했습니다:"]
        for item in report.items:
            if item["status"] == "FAIL":
                detail = f" — {item['detail']}" if item["detail"] else ""
                lines.append(f"  [FAIL] {item['title']}{detail}")
        lines.append("게이트를 통과한 뒤 다시 실행하세요: python3 scripts/check_gate.py --project "
                     f"{project_dir}" + (f" --episode {episode}" if episode else ""))
        raise UploadError("\n".join(lines))


# ---------------------------------------------------------------------------
# 업로드 로그
# ---------------------------------------------------------------------------

def build_log_row(
    args: argparse.Namespace,
    inventory: dict[str, Any],
    title: str,
    video_url: str,
    now: datetime,
) -> list[str]:
    return [
        now.astimezone(SEOUL).strftime("%Y-%m-%d"),
        args.episode or "",
        args.category or "",
        str(args.video or ""),
        "" if inventory.get("remaining") is None else str(inventory.get("remaining")),
        str(inventory.get("confirmedAt") or ""),
        str(inventory.get("confirmedBy") or ""),
        title,
        "O" if args.paid_promotion else "X",
        video_url,
        args.memo or "",
    ]


def append_upload_log(log_path: Path, row: list[str]) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    has_content = log_path.exists() and log_path.stat().st_size > 0
    with log_path.open("a", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        if not has_content:
            writer.writerow(LOG_HEADER)
        writer.writerow(row)


# ---------------------------------------------------------------------------
# 실제 업로드 (google-api-python-client, google-auth-oauthlib)
# ---------------------------------------------------------------------------

def get_credentials(client_secrets_path: Path, token_path: Path) -> Any:
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
    except ImportError as exc:
        raise UploadError(
            "업로드에 필요한 패키지가 없습니다. 먼저 실행하세요: "
            "python3 -m pip install -r scripts/requirements.txt"
        ) from exc

    creds = None
    if token_path.is_file():
        try:
            creds = Credentials.from_authorized_user_file(str(token_path), [UPLOAD_SCOPE])
        except Exception:
            creds = None
    if creds and creds.valid:
        return creds
    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
        except Exception:
            creds = None
    if not creds or not creds.valid:
        if not client_secrets_path.is_file():
            raise UploadError(
                f"OAuth 클라이언트 파일을 찾을 수 없습니다: {client_secrets_path}. "
                "Google Cloud Console에서 OAuth 클라이언트 ID(데스크톱 앱) JSON을 받아 "
                "client_secret.json으로 두세요."
            )
        flow = InstalledAppFlow.from_client_secrets_file(str(client_secrets_path), [UPLOAD_SCOPE])
        creds = flow.run_local_server(port=0, prompt="consent")
    try:
        token_path.write_text(creds.to_json(), encoding="utf-8")
        try:
            os.chmod(token_path, 0o600)
        except OSError:
            pass
    except OSError:
        pass
    return creds


def do_upload(
    video_path: Path,
    body: dict[str, Any],
    thumbnail_path: Path | None,
    client_secrets_path: Path,
    token_path: Path,
) -> str:
    try:
        from googleapiclient.discovery import build
        from googleapiclient.errors import HttpError
        from googleapiclient.http import MediaFileUpload
    except ImportError as exc:
        raise UploadError(
            "업로드에 필요한 패키지가 없습니다. 먼저 실행하세요: "
            "python3 -m pip install -r scripts/requirements.txt"
        ) from exc

    creds = get_credentials(client_secrets_path, token_path)
    youtube = build("youtube", "v3", credentials=creds, cache_discovery=False)

    media = MediaFileUpload(str(video_path), chunksize=8 * 1024 * 1024, resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    response = None
    try:
        while response is None:
            status, response = request.next_chunk()
            if status is not None:
                print(f"  업로드 진행: {int(status.progress() * 100)}%", flush=True)
    except HttpError as exc:
        raise UploadError(_http_error_message(exc)) from exc

    video_id = response.get("id") if isinstance(response, dict) else None
    if not video_id:
        raise UploadError(f"업로드 응답에 영상 id가 없습니다: {response!r}")

    if thumbnail_path is not None:
        try:
            youtube.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(str(thumbnail_path)),
            ).execute()
            print("  썸네일 업로드 완료")
        except Exception as exc:  # 썸네일 실패는 업로드 자체를 취소하지 않는다
            print(f"  [WARN] 썸네일 업로드 실패(채널 맞춤 썸네일 권한 확인): {exc}", file=sys.stderr)

    return f"https://youtu.be/{video_id}"


def _http_error_message(exc: Any) -> str:
    status = None
    reason = ""
    message = str(exc)
    try:
        status = exc.resp.status
        content = json.loads(exc.content.decode("utf-8"))
        err = content.get("error", {})
        message = err.get("message", message)
        reasons = [e.get("reason", "") for e in err.get("errors", []) if isinstance(e, dict)]
        reason = ", ".join(r for r in reasons if r)
    except Exception:
        pass
    hint = ""
    if status == 403 and reason in ("quotaExceeded", "dailyLimitExceeded", "uploadLimitExceeded"):
        hint = " — 할당량 초과입니다. YouTube Data API v3 할당량 화면을 확인하세요(업로드 전용 하루 100건)."
    elif reason == "youtubeSignupRequired":
        hint = " — 이 Google 계정에 YouTube 채널이 없습니다. 먼저 YouTube 채널을 만드세요."
    return f"YouTube API 오류(HTTP {status}, {reason}): {message}{hint}"


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="YouTube Data API v3 업로드 스크립트 (분양 숏츠용, 기본 비공개·예약 발행 지원)"
    )
    p.add_argument("--video", help="업로드할 mp4 파일 경로")
    p.add_argument("--title", help="영상 제목 (100자 이내)")
    p.add_argument("--description", default=None, help="영상 설명 본문")
    p.add_argument("--description-file", default=None, help="영상 설명 본문이 든 텍스트 파일 (UTF-8)")
    p.add_argument("--tags", default=None, help="태그, 쉼표 구분 (예: \"예시,분양,숏츠\")")
    p.add_argument("--category-id", default=None, help="YouTube 카테고리 ID (기본: project.json 값 또는 22)")
    p.add_argument(
        "--privacy",
        choices=["private", "unlisted", "public"],
        default=None,
        help="공개 상태 (기본: project.json 값 또는 private). --publish-at을 쓰면 private만 가능",
    )
    p.add_argument(
        "--publish-at",
        default=None,
        help="예약 발행 시각 (RFC 3339, 시간대 포함. 예: 2026-12-23T19:30:00+09:00)",
    )
    p.add_argument(
        "--made-for-kids",
        action="store_true",
        help="아동용 영상으로 표시 (기본값은 False — selfDeclaredMadeForKids=False)",
    )
    p.add_argument(
        "--paid-promotion",
        action="store_true",
        help="설명에 유료 광고 고지 문구가 없으면 자동 추가 (분양 숏츠는 항상 켜기 권장)",
    )
    p.add_argument("--thumbnail", default=None, help="썸네일 이미지 경로 (선택)")
    p.add_argument("--dry-run", action="store_true", help="실제 업로드 없이 검사·본문 출력만")
    p.add_argument(
        "--project",
        default=None,
        help="현장 폴더. 주면 check_gate.py 검사를 먼저 통과해야 업로드하고, 금지 번호·로그 값을 자동으로 채움",
    )
    p.add_argument("--episode", default=None, help="편 이름 (예: ep01). --project와 함께 쓰면 해당 편 게이트 검사")
    p.add_argument("--category", default=None, help="upload_log.csv에 적을 카테고리 (예: 입지)")
    p.add_argument("--log-csv", default=None, help="업로드 성공 시 한 줄을 추가할 upload_log.csv 경로")
    p.add_argument("--memo", default=None, help="upload_log.csv 메모")
    p.add_argument("--client-secrets", default=None, help="OAuth 클라이언트 JSON 경로 (기본: YOUTUBE_CLIENT_SECRETS_FILE)")
    p.add_argument("--token-file", default=None, help="OAuth 토큰 저장 경로 (기본: YOUTUBE_TOKEN_FILE)")
    p.add_argument(
        "--now",
        default=None,
        help="기준 시각 (ISO 8601). 테스트·재현용. 생략하면 현재 시각",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    load_env_files()
    args = build_parser().parse_args(argv)

    try:
        return run(args)
    except UploadError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2


def run(args: argparse.Namespace) -> int:
    if args.now:
        now = parse_aware_datetime(args.now)
    else:
        now = datetime.now(SEOUL)

    project: dict[str, Any] = {}
    inventory: dict[str, Any] = {}
    project_dir: Path | None = None
    if args.project:
        project_dir = Path(args.project).expanduser()
        if not project_dir.is_dir():
            alt = REPO_ROOT / args.project
            if alt.is_dir():
                project_dir = alt
        if not project_dir.is_dir():
            raise UploadError(f"현장 폴더를 찾을 수 없습니다: {args.project}")
        project = load_project(project_dir)
        inventory = read_inventory(project_dir)

    # 1) 게이트 사전 검사 (--project를 준 경우 필수)
    if project_dir is not None:
        print(f"게이트 사전 검사: {project_dir}")
        run_gate_precheck(project_dir, args.episode, now)
        print("게이트 통과\n")

    # 2) 제목·설명·태그
    title = (args.title or "").strip()
    if not title:
        raise UploadError("제목(--title)을 넣어 주세요.")

    description = ""
    if args.description is not None:
        description = args.description
    if args.description_file:
        desc_path = resolve_input_path(args.description_file)
        if not desc_path.is_file():
            raise UploadError(f"설명 파일을 찾을 수 없습니다: {args.description_file}")
        description = desc_path.read_text(encoding="utf-8-sig")

    if args.paid_promotion:
        description, added = add_paid_disclosure(description)
        if added:
            print("유료 광고 고지 문구를 설명 끝에 추가했습니다.\n")

    tags: list[str] = []
    if args.tags:
        tags = [t.strip() for t in args.tags.split(",") if t.strip()]
    elif isinstance(project.get("hashtags"), list):
        # 해시태그(#...)는 YouTube 태그가 아니라 설명에 쓰는 값이므로 --tags로 명시한 경우만 쓴다
        tags = []

    validate_snippet(title, description, tags)
    if project_dir is not None:
        check_text_banned_phones(project, title, description, tags)

    # 3) 상태(공개·예약) 결정
    youtube_cfg = project.get("youtube") if isinstance(project.get("youtube"), dict) else {}
    privacy = args.privacy or youtube_cfg.get("defaultPrivacy") or "private"
    if privacy not in ("private", "unlisted", "public"):
        raise UploadError(f"privacy 값이 올바르지 않습니다: {privacy!r}")
    status, schedule_note = build_status(privacy, args.publish_at, args.made_for_kids, now)
    category_id = str(
        args.category_id or youtube_cfg.get("categoryId") or "22"
    )

    snippet: dict[str, Any] = {
        "title": title,
        "description": description,
        "categoryId": category_id,
    }
    if tags:
        snippet["tags"] = tags

    body = {"snippet": snippet, "status": status}

    # 4) 파일 확인
    video_path: Path | None = None
    file_note = ""
    if args.video:
        video_path = resolve_input_path(args.video)
    if args.dry_run:
        if video_path is None:
            file_note = "영상 파일 미지정 (--video 없음)"
        elif video_path.is_file():
            file_note = f"영상 파일 있음: {video_path} ({video_path.stat().st_size:,} bytes)"
        else:
            file_note = f"[WARN] 영상 파일 없음: {video_path}"
    else:
        if video_path is None:
            raise UploadError("업로드할 영상 파일(--video)을 지정하세요.")
        if not video_path.is_file():
            raise UploadError(f"영상 파일을 찾을 수 없습니다: {video_path}")

    thumbnail_path: Path | None = None
    if args.thumbnail:
        thumbnail_path = resolve_input_path(args.thumbnail)
        if not thumbnail_path.is_file():
            if args.dry_run:
                print(f"[WARN] 썸네일 파일 없음: {thumbnail_path}")
                thumbnail_path = None
            else:
                raise UploadError(f"썸네일 파일을 찾을 수 없습니다: {thumbnail_path}")

    # 5) 출력 / DRY-RUN
    if args.dry_run:
        print("=== YouTube 업로드 설정 검사 (DRY-RUN) ===")
        print(f"기준 시각: {format_kst(now)}")
        if file_note:
            print(file_note)
        print(f"제목 ({len(title)}자, 최대 100): {title}")
        desc_lines = description.splitlines()
        first_line = desc_lines[0] if desc_lines else ""
        print(f"설명 ({len(description)}자, 최대 5000) — 첫 줄: {first_line}")
        print(f"태그 ({len(tags)}개): {', '.join(tags) if tags else '(없음)'}")
        print(f"카테고리 ID: {category_id}")
        print(f"공개 상태: {status['privacyStatus']}")
        if "publishAt" in status:
            print(f"예약 발행: {status['publishAt']} ({schedule_note})")
        print(f"selfDeclaredMadeForKids: {status['selfDeclaredMadeForKids']}")
        print(f"유료 광고 고지: {'켜짐' if args.paid_promotion else '꺼짐(권장: --paid-promotion)'}")
        if project_dir is not None:
            print("게이트·금지 번호 검사: 통과")
            if inventory:
                print(
                    "업로드 기록 예정: "
                    f"잔여 {inventory.get('remaining')}세대 · "
                    f"확인 {inventory.get('confirmedAt')} · "
                    f"확인자 {inventory.get('confirmedBy')}"
                )
        print("\nAPI 요청 본문:")
        print(json.dumps(body, ensure_ascii=False, indent=2))
        if args.log_csv:
            row = build_log_row(args, inventory, title, "(DRY-RUN)", now)
            print("\nupload_log.csv에 추가될 행 (DRY-RUN이라 실제 기록 안 함):")
            print("  " + " | ".join(row))
        print("\n결과: DRY-RUN 통과 — 실제 업로드하지 않았습니다.")
        return 0

    # 6) 실제 업로드
    assert video_path is not None
    client_secrets_value = args.client_secrets or os.environ.get(
        "YOUTUBE_CLIENT_SECRETS_FILE", "client_secret.json"
    )
    token_value = args.token_file or os.environ.get("YOUTUBE_TOKEN_FILE", "token.json")
    client_secrets_path = resolve_input_path(client_secrets_value)
    token_path = resolve_input_path(token_value)

    print("YouTube 업로드 시작...")
    print(f"  제목: {title}")
    print(f"  공개 상태: {status['privacyStatus']}" + (f" / 예약 {status['publishAt']}" if "publishAt" in status else ""))
    print(f"  영상: {video_path}")
    video_url = do_upload(video_path, body, thumbnail_path, client_secrets_path, token_path)
    print(f"\n업로드 완료: {video_url}")
    if schedule_note:
        print(f"  {schedule_note}")

    if args.log_csv:
        log_path = resolve_input_path(args.log_csv)
        row = build_log_row(args, inventory, title, video_url, now)
        append_upload_log(log_path, row)
        print(f"업로드 기록 추가: {log_path}")
    else:
        print("참고: --log-csv를 주지 않아 upload_log.csv에 기록하지 않았습니다.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
