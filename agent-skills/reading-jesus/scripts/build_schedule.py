#!/usr/bin/env python3
"""리딩지저스 공식 유튜브 재생목록을 읽어 references/schedule.md 를 다시 만듭니다.

사용: python3 scripts/build_schedule.py [--start 2027-01-31] [--skip 2027-07-25 2027-08-01 ...]
  --start  1주차가 시작하는 주일 (기본 2027-01-31, 페낭한인교회)
  --skip   통독을 쉬는 주일 날짜들. 그 주는 건너뛰고 다음 주일부터 이어서 셉니다.

영상이 바뀌거나 교회가 쉬는 주를 정하면 이 스크립트를 다시 돌리면 됩니다.
YouTube 재생목록 HTML의 ytInitialData(lockupViewModel)를 직접 읽습니다.
"""
import argparse, datetime as dt, json, re, time, urllib.request
from pathlib import Path

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"
LECTURE = {1: "PL68UlTaS5lt_sSPn82QlThS3zDY-JrbRR", 2: "PL68UlTaS5lt9L2bTJ2MgN2q9yeniRGfDJ", 3: "PL68UlTaS5lt8TnLXkwLEdBrlfTe0souaZ",
           4: "PL68UlTaS5lt_TgyJYCLq1YFL-mX3xdju4", 5: "PL68UlTaS5lt9rtUI4WkOYKTp_GcxpFRTH", 6: "PL68UlTaS5lt8qnnszSEa5TapJjzlvxEoW"}
AUDIO = {1: "PL68UlTaS5lt-aLqRnEr5CuPs9SzhkzJkr", 2: "PL68UlTaS5lt93jDvE32FIrWzZiBwc9653", 3: "PL68UlTaS5lt-qSwbWEeJSaB2GfwH35Q5x",
         4: "PL68UlTaS5lt9_-ufG6E_oSmdzbn_YOC7f", 5: "PL68UlTaS5lt8KI_BZKitUoAqJCsnPwWH-", 6: "PL68UlTaS5lt_kVGtZ06CYD7MfD9r4-Kyh"}
DOW = "월화수목금토"


def videos(pid):
    for attempt in range(2):  # YouTube가 가끔 다른 페이지를 주므로 한 번 더 시도
        req = urllib.request.Request(f"https://www.youtube.com/playlist?list={pid}", headers={"User-Agent": UA, "Accept-Language": "ko"})
        html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "replace")
        m = re.search(r"ytInitialData\s*=\s*(\{.*?\});\s*</script>", html, re.S)
        if m:
            break
        time.sleep(3)
    else:
        raise SystemExit(f"재생목록 {pid} 를 읽지 못했습니다. 잠시 뒤 다시 실행하세요.")
    data = json.loads(m.group(1))
    out = []

    def walk(n):
        if isinstance(n, dict):
            r = n.get("lockupViewModel")
            if r and r.get("contentId"):
                out.append((r["contentId"], r.get("metadata", {}).get("lockupMetadataViewModel", {}).get("title", {}).get("content", "")))
            for v in n.values():
                walk(v)
        elif isinstance(n, list):
            for v in n:
                walk(v)
    walk(data)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2027-01-31")
    ap.add_argument("--skip", nargs="*", default=[])
    a = ap.parse_args()
    start = dt.date.fromisoformat(a.start)
    skip = {dt.date.fromisoformat(s) for s in a.skip}

    lectures, days = {}, []
    for v in range(1, 7):
        for vid, t in videos(LECTURE[v]):
            m = re.search(r"(\d)권 (도입|(\d)강) \| ([^|]+) \|", t)
            if m:
                lectures[(v, 0 if m.group(2) == "도입" else int(m.group(3)))] = (vid, m.group(4).strip())
        for vid, t in videos(AUDIO[v]):
            m = re.search(r"(\d)권 (\d+)강 (\d+)일차 \| ([^|]+) \|", t)
            if m:
                rng = re.sub(r"([가-힣])(\d)", r"\1 \2", m.group(4).strip())  # 영상 제목 오타(예: 욥기29-35장) 보정
                days.append((int(m.group(1)), int(m.group(2)), int(m.group(3)), rng, vid))
    days.sort()
    if len(days) != 270:
        raise SystemExit(f"매일 오디오가 {len(days)}개입니다 (270개여야 45주 x 6일). 재생목록이 바뀌었는지 확인하세요.")

    sundays, breaks, d = [], {}, start
    while len(sundays) < 45:
        if d in skip:
            breaks.setdefault(len(sundays), []).append(d)  # 이 쉬는 주는 len(sundays)+1 주차 앞에 옴
        else:
            sundays.append(d)
        d += dt.timedelta(weeks=1)

    lines = [
        "# 리딩지저스 45주 통독표 (페낭한인교회)", "",
        f"- 1주차 시작 주일: {start.isoformat()}" + (f", 쉬는 주일: {', '.join(sorted(s.isoformat() for s in skip))}" if skip else ", 쉬는 주 없음"),
        f"- 마지막 날: {(sundays[-1] + dt.timedelta(days=6)).isoformat()}",
        "- 주일: 그 주 강의 영상을 봅니다. 월~토: 하루 분량을 읽거나 오디오로 듣습니다.",
        f"- 1주차 전에 볼 영상: [1권 도입 - 구약개관](https://www.youtube.com/watch?v={lectures[(1, 0)][0]}&list={LECTURE[1]})",
        "- 이 파일은 scripts/build_schedule.py 로 공식 재생목록에서 만든 것입니다. 링크를 손으로 고치지 마세요.", "",
    ]
    for k, sun in enumerate(sundays):
        if k in breaks:
            b = breaks[k]
            lines += [
                f"## 쉬는 주 | {b[0].isoformat()}(주일) ~ {(b[-1] + dt.timedelta(days=6)).isoformat()}(토) | {len(b)}주, 보충읽기", "",
                f"- 이 기간에는 새 분량이 없습니다. 밀린 분량을 마저 읽고, 다음 통독(하반기 선지서 등)을 준비합니다.",
                f"- 다음 통독 시작: {k + 1}주차 {sun.isoformat()}(주일)", "",
            ]
        chunk = days[6 * k:6 * k + 6]
        keys = {(c[0], c[1]) for c in chunk}
        if len(keys) != 1:
            raise SystemExit(f"{k + 1}주차가 두 강에 걸칩니다: {keys}")
        v, l = chunk[0][0], chunk[0][1]
        lvid, ltitle = lectures[(v, l)]
        total = sum(1 for x in days if (x[0], x[1]) == (v, l))
        part = f" ({chunk[0][2] // 6 + 1}/{total // 6}주째)" if total > 6 else ""
        lines += [
            f"## {k + 1}주차 | {sun.isoformat()}(주일) | {v}권 {l}강 {ltitle}{part}", "",
            f"- 강의 영상: [{v}권 {l}강 {ltitle}](https://www.youtube.com/watch?v={lvid}&list={LECTURE[v]})", "",
            "| 요일 | 날짜 | 읽을 범위 | 오디오 |", "|---|---|---|---|",
        ]
        for i, c in enumerate(chunk):
            day = sun + dt.timedelta(days=i + 1)
            lines.append(f"| {DOW[i]} | {day.isoformat()} | {c[3]} | [{v}권 {l}강 {c[2]}일차](https://www.youtube.com/watch?v={c[4]}&list={AUDIO[v]}) |")
        lines.append("")
    out = Path(__file__).resolve().parent.parent / "references" / "schedule.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"{out} 작성: 45주, {sundays[0]} ~ {sundays[-1] + dt.timedelta(days=6)}")


if __name__ == "__main__":
    main()
