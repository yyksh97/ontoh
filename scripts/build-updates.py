#!/usr/bin/env python3
"""LOOKAT 업데이트 내역 페이지(updates.html)의 버전 목록을 data/lookat-updates.json 에서 다시 만든다.

사용:
  python3 scripts/build-updates.py           updates.html 의 목록 부분을 새로 쓴다
  python3 scripts/build-updates.py --check   데이터 검사만 하고, 페이지가 데이터와 다르면 실패한다

새 버전을 올릴 때는 data/lookat-updates.json 맨 위에 항목 하나를 더하고 이 스크립트를 돌린 뒤
두 파일을 같이 커밋한다. 페이지는 누구나 볼 수 있으므로 일반적인 기능 설명만 적는다.
고객사·현장·카메라·장치·사람 이름, 주소(IP, URL, 이메일), 내부 서버 구성과 쓰는 제품 이름, 보안 문제의 구체 내용은
적지 않는다. 아래 검사는 형식과 주소 모양, 보안 낱말만 걸러 준다. 이름과 내부 구성은 사람이 직접 확인해야 한다.

표준 라이브러리만 쓴다.
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "lookat-updates.json"
PAGE = ROOT / "updates.html"
START, END = "<!-- UPDATES:START -->", "<!-- UPDATES:END -->"
COUNT = re.compile(r'(<p[^>]*data-updates-count[^>]*>)[^<]*(</p>)')

KEYS = {"version", "date", "summary", "added", "improved", "fixed"}
GROUPS = (("added", "추가", "is-added"), ("improved", "개선", "is-improved"), ("fixed", "수정", "is-fixed"))
LIMIT = 120   # 한 문장의 최대 글자 수
MOST = 10     # 묶음 하나의 최대 항목 수

# 공개 문구에 나오면 안 되는 모양. 걸리면 문장을 일반적인 기능 설명으로 다시 쓴다.
ADDRESS = re.compile(
    r"\b\d{1,3}(?:\.\d{1,3}){3}\b|https?://|[\w.+-]+@[\w-]+\.[\w.]+|\b[a-z0-9-]+\.(?:co\.kr|kr|com|net|io)\b"
    r"|(?<![\w.])/[A-Za-z][\w./-]*|:\d{2,5}\b", re.I)
SECURITY = ("cve-", "취약점", "exploit", "우회", "탈취", "인증 없이", "권한 상승", "injection", "xss")


def problems(notes):
    """데이터의 문제를 사람이 읽는 줄로 돌려준다. 비어 있으면 통과."""
    found = []
    if not isinstance(notes, list) or not notes:
        return ["목록이 비어 있거나 배열이 아닙니다."]
    seen = set()
    for place, note in enumerate(notes):
        where = f"{place + 1}번째 항목"
        if not isinstance(note, dict) or set(note) != KEYS:
            found.append(f"{where}: 키는 {', '.join(sorted(KEYS))} 만 씁니다.")
            continue
        version, date = note["version"], note["date"]
        where = f"v{version}"
        if not isinstance(version, str) or not re.fullmatch(r"\d+\.\d+\.\d+", version):
            found.append(f"{where}: version 은 0.0.0 모양이어야 합니다.")
        if version in seen:
            found.append(f"{where}: 같은 버전이 두 번 있습니다.")
        seen.add(version)
        if not isinstance(date, str) or not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])(-(0[1-9]|[12]\d|3[01]))?", date):
            found.append(f"{where}: date 는 YYYY-MM-DD 또는 YYYY-MM 입니다.")
        lines = [("summary", note["summary"])]
        for key, _, _ in GROUPS:
            items = note[key]
            if not isinstance(items, list) or len(items) > MOST:
                found.append(f"{where}: {key} 는 {MOST}개 이하의 배열입니다.")
                continue
            lines += [(key, item) for item in items]
        if not any(note[key] for key, _, _ in GROUPS if isinstance(note[key], list)):
            found.append(f"{where}: 추가·개선·수정이 모두 비어 있습니다.")
        for key, text in lines:
            if not isinstance(text, str) or not text.strip() or len(text) > LIMIT or "\n" in text:
                found.append(f"{where} {key}: 한 문장, {LIMIT}자 이하로 씁니다.")
                continue
            low = text.lower()
            if ADDRESS.search(text):
                found.append(f"{where} {key}: 주소처럼 보이는 글자가 있습니다. \"{text}\"")
            if any(word in low for word in SECURITY):
                found.append(f"{where} {key}: 보안 관련 문구는 구체 내용 없이 씁니다. \"{text}\"")
    return found


def shown_date(date):
    return date.replace("-", ".")


def render(notes):
    """버전 목록의 HTML. 들여쓰기는 updates.html 의 자리에 맞춘다."""
    pad = " " * 8
    out = [f'{pad}<ol class="upd-list border-t-2 border-ink" reversed>']
    for place, note in enumerate(notes):
        version, date = note["version"], note["date"]
        anchor = "v" + version.replace(".", "-")
        newest = ' <span class="upd-kind is-latest">최신</span>' if place == 0 else ""
        out += [
            f'{pad}  <li id="{anchor}" class="upd-item border-b border-hair">',
            f'{pad}    <article class="grid md:grid-cols-[220px_1fr] gap-x-10 gap-y-5 px-2 md:px-4 py-10 md:py-12" aria-labelledby="{anchor}-title">',
            f'{pad}      <div>',
            f'{pad}        <h3 id="{anchor}-title" class="upd-ver stat-num flex flex-wrap items-center gap-3"><span>v{html.escape(version)}</span>{newest}</h3>',
            f'{pad}        <p class="mt-2 text-body-base text-sub"><time datetime="{html.escape(date)}">{html.escape(shown_date(date))}</time></p>',
            f'{pad}      </div>',
            f'{pad}      <div class="min-w-0">',
            f'{pad}        <p class="text-body-md md:text-body-lg font-bold text-ink">{html.escape(note["summary"])}</p>',
        ]
        for key, label, kind in GROUPS:
            if not note[key]:
                continue
            out += [
                f'{pad}        <section class="upd-group" aria-labelledby="{anchor}-{key}">',
                f'{pad}          <h4 id="{anchor}-{key}" class="upd-kind {kind}">{label}</h4>',
                f'{pad}          <ul class="upd-points">',
                *[f'{pad}            <li>{html.escape(item)}</li>' for item in note[key]],
                f'{pad}          </ul>',
                f'{pad}        </section>',
            ]
        out += [f'{pad}      </div>', f'{pad}    </article>', f'{pad}  </li>']
    out.append(f'{pad}</ol>')
    return "\n".join(out)


def built(page, notes):
    if page.count(START) != 1 or page.count(END) != 1 or not COUNT.search(page):
        raise SystemExit("updates.html 에 목록 자리 표시(UPDATES:START/END, data-updates-count)가 없습니다.")
    head, rest = page.split(START)
    _, tail = rest.split(END)
    page = f"{head}{START}\n{render(notes)}\n        {END}{tail}"
    return COUNT.sub(lambda m: f"{m.group(1)}총 {len(notes)}개 버전{m.group(2)}", page, count=1)


def main(argv):
    check = "--check" in argv
    notes = json.loads(DATA.read_text(encoding="utf-8"))
    wrong = problems(notes)
    if wrong:
        print("data/lookat-updates.json 을 고쳐 주세요:")
        print("\n".join("  - " + line for line in wrong))
        return 1
    page = PAGE.read_text(encoding="utf-8")
    new = built(page, notes)
    if check:
        if new != page:
            print("updates.html 이 데이터와 다릅니다. python3 scripts/build-updates.py 를 돌려 주세요.")
            return 1
        print(f"통과: {len(notes)}개 버전")
        return 0
    if new != page:
        PAGE.write_text(new, encoding="utf-8")
    print(f"updates.html: {len(notes)}개 버전")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
