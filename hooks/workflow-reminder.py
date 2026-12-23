#!/usr/bin/env python3
"""Inject non-blocking workflow reminders for Claude Code and Codex prompts.

Skill selection principle (invariant): this hook reminds only about workflows whose
cost of being missed is high — authority, work state, and structural decision
boundaries (plan-and-build, evidence-first-review, safe-checkpoint). Skills that are
"how to carry out the work" methodologies, such as systematic-debugging, are left to
the client's automatic skill selection; their trigger phrasing ("fix this") is
indistinguishable from ordinary requests, so hooking them produces false positives.
Adding a workflow here requires clearing that bar, not just being useful.

The regexes below are validated by the true-positive and false-positive cases in
tests/test_workflow_reminder.py. Do not edit them casually: any change here must be
accompanied by an update to that suite, which is the authoritative record of the
coverage rather than a count quoted in this comment.
"""

from __future__ import annotations

import json
import re
import sys


ACTION = re.compile(
    r"구현|개발|만들|작성|추가|생성|구축|도입|"
    r"\b(?:implement|build|create|develop|add|scaffold|introduce|set\s*up)\b|"
    r"\bwrite\b.{0,30}\bcode\b",
    re.IGNORECASE | re.DOTALL,
)

SUBSTANTIAL = re.compile(
    r"새(?:로운)?\s*.{0,30}(?:프로젝트|기능|서비스|앱|애플리케이션|api|페이지|컴포넌트|모듈)|"
    r"(?:프로젝트|서비스|앱|애플리케이션).{0,20}(?:새로|처음부터).{0,20}(?:구현|개발|만들|작성|생성|구축)|"
    r"(?:프로젝트|기능|서비스|api|페이지|컴포넌트|모듈).{0,30}(?:구현|개발|만들|추가|생성|구축)|"
    r"(?:TDD|테스트\s*우선).{0,30}프로젝트.{0,50}(?:기능|코드).{0,30}(?:구현|개발|작성|추가|생성)|"
    r"(?:여러|다수|복수|동시에|병렬|나눠서|각각|독립적인?).{0,50}(?:구현|개발|작성|작업|기능|페이지|컴포넌트)|"
    r"\bnew\s+(?:project|feature|service|app|application|api|page|component|module)\b|"
    r"\b(?:from\s+scratch|multiple|in\s+parallel)\b|"
    r"\b(?:implement|build|create|add)\b.{0,40}\b(?:feature|auth|authentication|api|page|component|module|service|project)\b|"
    r"(?:backend|back-end).{0,50}(?:frontend|front-end)|(?:frontend|front-end).{0,50}(?:backend|back-end)",
    re.IGNORECASE | re.DOTALL,
)

# Work whose size shows in what is asked rather than in a "new feature" phrase. The scale word
# has to be the thing requested: "마이그레이션 끝났어?" and "pip install --upgrade" are not.
SCALE_WORK = re.compile(
    r"(?:최적화|업그레이드|마이그레이션|리팩터링|리팩토링|재작성|재설계|포팅)(?:을|를)?\s*"
    r"(?:해|하[자고려면는]|계획|작업)|"
    r"(?:^|[.!?;:]\s*|\b(?:please|and|then|to)\s+)"
    r"(?:refactor|migrate|upgrade|rewrite|redesign)\b(?![-_])",
    re.IGNORECASE,
)

# A request that enumerates separate changes: two or more list items that each ask for one.
# Items without an action word are context (an environment preamble, a list of paths).
# [ \t] rather than \s: \s crosses newlines and backtracks across runs of blank lines.
LIST_ITEM = re.compile(r"(?m)^[ \t]*(?:[-*•]|\d+[.)])[ \t]+(\S.*)$")
MULTI_ITEM_MIN_LENGTH = 120

SMALL_EDIT = re.compile(
    r"(?:작은|간단한?|사소한?|한\s*줄|한\s*글자|오타|문구만|색상만)|"
    r"\b(?:tiny|small|trivial|one[- ]line|typo|copy[- ]only)\b",
    re.IGNORECASE,
)

REVIEW_INTENT = re.compile(
    r"(?:설명|검토|리뷰|감사|분석|조사|점검|확인|검증|대조|반례|검색|찾아|요약|번역|상태)|"
    r"\b(?:explain|review|audit|analy[sz]e|inspect|investigate|verify|validate|"
    r"check|research|search|summari[sz]e|translate|status)\b",
    re.IGNORECASE,
)

EXPLICIT_MUTATION = re.compile(
    r"(?:구현|개발|추가|생성|구축|도입|수정)"
    r"(?:해|해줘|해주세요|하자|해라|하고|한\s*(?:뒤|다음)|해서)|"
    r"코드.{0,20}작성(?:해|해줘|해주세요|하자|해라)|"
    r"만들(?:어|어줘|어주세요|고)|고쳐(?:줘|주세요)?|"
    r"(?:^|[,.!?;:]\s*|\b(?:please|and|then|also|now)\s+|"
    r"\b(?:can|could|would|will)\s+you\s+|"
    r"\b(?:need|want)\s+(?:you\s+)?to\s+)"
    r"(?:implement|build|create|develop|add|scaffold|introduce|fix|change|update)\b",
    re.IGNORECASE,
)

NO_CHANGES = re.compile(
    r"읽기\s*전용|무수정|(?:수정|변경)\s*없이|"
    r"(?:파일|코드|내용|작업물)?\s*(?:을|를|은|는)?\s*"
    r"(?:수정|변경|편집)(?:은|는|을|를)?\s*(?:하지\s*말|하지\s*마|금지)|"
    r"(?:파일|코드)\s*(?:생성|작성|수정|변경)\s*금지|"
    r"건드리지\s*마|"
    r"\bread[- ]only\b|\bno\s+changes?\b|"
    r"\bwithout\s+(?:making\s+)?(?:any\s+)?changes?\b|"
    r"\bwithout\s+(?:changing|modifying|editing)\s+(?:any\s+)?(?:code|files?)\b|"
    r"\bdo\s+not\s+(?:modify|edit|change|write)\b|"
    r"\bdo\s+not\s+make\s+(?:any\s+)?changes?\b|"
    r"\bdon['’]t\s+(?:modify|edit|change|write)\b|"
    r"\bdon['’]t\s+make\s+(?:any\s+)?changes?\b|"
    r"\bno\s+(?:file|code)\s+(?:modifications?|edits?|writes?)\b",
    re.IGNORECASE,
)

EVIDENCE_REVIEW_INTENT = re.compile(
    r"(?:검토|리뷰|감사|분석|조사|점검|확인|검증|대조|반례)|"
    r"\b(?:review|audit|analy[sz]e|inspect|investigate|verify|validate|check)\b",
    re.IGNORECASE,
)

CHECKPOINT_OR_HANDOFF_ACTION = re.compile(
    r"(?:체크\s*포인트|인수\s*인계).{0,30}"
    r"(?:남기|만들|작성|생성|갱신|업데이트|준비|정리|저장)|"
    r"(?:체크\s*포인트|인수\s*인계)\s*(?:해\s*줘|해주세요|하자|해라)|"
    r"(?:남기|만들|작성|생성|갱신|업데이트|준비|정리|저장).{0,30}"
    r"(?:체크\s*포인트|인수\s*인계)|"
    r"\b(?:create|make|leave|write|update|prepare|record|save|finish)\b"
    r".{0,50}\b(?:checkpoint|hand[- ]?off|handover)\b|"
    r"\b(?:checkpoint|hand[- ]?off|handover)\b.{0,40}"
    r"\b(?:this|the|my|our)\s+(?:work|changes?|task|project)\b|"
    r"\bWIP\b.{0,20}\b(?:commit|checkpoint)\b|"
    r"(?:WIP|작업\s*중).{0,20}(?:커밋|체크\s*포인트)",
    re.IGNORECASE,
)

RESUME_INTENT = re.compile(
    r"(?:집|다른\s*곳|내일).{0,30}(?:이어|재개)|"
    r"(?:이어|재개).{0,30}(?:집|다른\s*곳|내일)|"
    r"재개\s*(?:지점|명령|방법|할\s*수)|"
    r"\b(?:resume|continue|pick\s+up)\b.{0,40}\b(?:this|the)\s+(?:work|task|project)\b|"
    r"\b(?:tomorrow|later|elsewhere|from\s+home)\b.{0,40}"
    r"\b(?:resume|continue|pick\s+up)\b",
    re.IGNORECASE,
)

LEAVING_WORK_INTENT = re.compile(
    r"퇴근\s*(?:전|하기\s*전).{0,30}(?:마무리|정리|체크\s*포인트|인수\s*인계|커밋|푸시)|"
    r"(?:마무리|정리|체크\s*포인트|인수\s*인계).{0,30}퇴근",
    re.IGNORECASE,
)

SELECTIVE_GIT_INTENT = re.compile(
    r"(?:이|해당|이번|현재|관련|요청한|지정한|선택한).{0,50}"
    r"(?:변경(?:사항)?|파일|내용).{0,12}만.{0,30}(?:커밋|푸시)|"
    r"(?:^|\s)\S+\s*만\s*(?:커밋|푸시)|"
    r"(?:커밋|푸시).{0,30}(?:해당|이번|현재|관련|요청한|지정한|선택한).{0,30}"
    r"(?:변경(?:사항)?|파일|내용).{0,12}만|"
    r"\b(?:commit|push)\s+(?:only\s+)?"
    r"(?:these|those|the|specified|selected|current)\s+(?:changes?|files?)"
    r"(?:\s+only)?\b|"
    r"\b(?:commit|push)\s+only\s+[\w./-]+|"
    r"\b(?:commit|push)\s+[\w./-]+\s+only\b|"
    r"\bonly\s+(?:commit|push)\b.{0,40}\b(?:changes?|files?)\b|"
    r"\b(?:commit|push)\b.{0,30}\b(?:only|specified|selected)\b.{0,30}"
    r"\b(?:changes?|files?)\b",
    re.IGNORECASE,
)

# Prompts no person typed: a compaction summary, a relayed agent message, a fixed reviewer
# template. Each needs its opening line and a marker (a regex) from the template's body, so a person who
# happens to start with the same words is still heard. A lead's assignment to a worker is a
# real task and is not listed here.
AUTOMATED_PROMPTS = (
    (
        r"This session is being continued from a previous conversation that ran out of context",
        r"The summary below covers the earlier portion",
    ),
    (r"Another Claude session sent a message", r"<(?:teammate|agent)-message "),
    # A background task's notice: nothing but such blocks, since any other words are the user's.
    (
        r"<task-notification>",
        r"\A(?:<(task-notification|system-reminder)>(?:(?!</\1>)[\s\S])*</\1>\s*)+\Z",
    ),
    (r"Here is a note offered by a side agent:\s*> ", " · "),
    (
        r"You are an independent second-opinion reviewer from a different model family",
        r"TRUST AND WRITE STATE",
    ),
    (r"Review this change for security vulnerabilities\.", r"Changed files \(you may Read these"),
    (r"당신은 코드리뷰 findings의 교차검증자입니다", "<FINDINGS>"),
    # The review bot opens with a persona sentence that varies, then a fixed role line.
    (
        r'(?:당신은 [^\n]*\n)?당신은 "[^"\n]+"'
        r"(?: 역할로 코드 리뷰를 수행합니다|의 2차\(누락 점검\) 리뷰어입니다)",
        r"stdin의 <context>",
    ),
)


def is_automated(prompt: str) -> bool:
    # Strip first: a leading \s* in front of these patterns backtracks on long whitespace.
    text = prompt.lstrip()
    return any(
        re.match(opening, text) and re.search(marker, text)
        for opening, marker in AUTOMATED_PROMPTS
    )


PLAN_REMINDER = (
    "Inspect the requested scope first. A small, localized edit with an obvious solution "
    "proceeds directly; substantial implementation invokes plan-and-build before editing "
    "code. Reuse decisions already authorized for this scope; this reminder is not a request "
    "for another approval or test pass."
)

EVIDENCE_REVIEW_REMINDER = (
    "This request may include a read-only review. Route by mode before scope: rechecks, "
    "final approval, and verification of specific claims, raw data, or non-Git directories "
    "use evidence-first-review even for a PR or branch; a first-time PR/branch review uses "
    "branch-merge-review; a narrower review uses the matching quality or security skill. "
    "Within the read-only review, do not modify the reviewed files, install tools, or change "
    "Git state; write a result file only at a path the user named, or a lead named within the "
    "scope the user gave it. A no-change constraint on one scope does not withdraw "
    "authorization for separate implementation work."
)

SAFE_CHECKPOINT_REMINDER = (
    "If the user is requesting a checkpoint or handoff, invoke safe-checkpoint before any "
    "Git or handoff write. Handoff writes, staging and commit, remote push, and failed WIP "
    "commits each need their own explicit authorization; quoted or hypothetical requests "
    "are not authorization."
)


def normalize(prompt: str) -> str:
    return " ".join(prompt.split())


def should_plan_and_build(text: str, *, multi_item: bool = False) -> bool:
    if not text or not (ACTION.search(text) or SCALE_WORK.search(text)):
        return False
    # ponytail: keyword intent only; use explicit scope metadata if routing must decide authority.
    mixed_intent = EVIDENCE_REVIEW_INTENT.search(text) and EXPLICIT_MUTATION.search(text)
    if NO_CHANGES.search(text) and not mixed_intent:
        return False

    substantial = bool(SUBSTANTIAL.search(text) or SCALE_WORK.search(text) or multi_item)
    if SMALL_EDIT.search(text) and not substantial:
        return False
    if REVIEW_INTENT.search(text) and not EXPLICIT_MUTATION.search(text):
        return False

    return substantial


def should_evidence_first_review(text: str) -> bool:
    return bool(
        text
        and NO_CHANGES.search(text)
        and EVIDENCE_REVIEW_INTENT.search(text)
    )


def should_safe_checkpoint(text: str) -> bool:
    return bool(
        text
        and (
            CHECKPOINT_OR_HANDOFF_ACTION.search(text)
            or RESUME_INTENT.search(text)
            or LEAVING_WORK_INTENT.search(text)
            or SELECTIVE_GIT_INTENT.search(text)
        )
    )


def reminders_for(prompt: str) -> list[str]:
    if is_automated(prompt):
        return []
    text = normalize(prompt)
    reminders: list[str] = []
    multi_item = (
        # UTF-16 units, the same count the PowerShell twin's .Length gives.
        len(text.encode("utf-16-le")) // 2 >= MULTI_ITEM_MIN_LENGTH
        and sum(1 for item in LIST_ITEM.findall(prompt) if ACTION.search(item)) >= 2
    )
    if should_plan_and_build(text, multi_item=multi_item):
        reminders.append(PLAN_REMINDER)
    if should_evidence_first_review(text):
        reminders.append(EVIDENCE_REVIEW_REMINDER)
    if should_safe_checkpoint(text):
        reminders.append(SAFE_CHECKPOINT_REMINDER)
    return reminders


def should_remind(prompt: str) -> bool:
    """Return whether any managed workflow should be mentioned."""

    return bool(reminders_for(prompt))


def main() -> int:
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            return 0
        prompt = payload.get("user_prompt")
        if prompt is None:
            prompt = payload.get("prompt", "")
        if not isinstance(prompt, str):
            return 0

        reminders = reminders_for(prompt)
        if not reminders:
            return 0

        output = {
            "hookSpecificOutput": {
                "hookEventName": "UserPromptSubmit",
                "additionalContext": "\n\n".join(reminders),
            }
        }
        json.dump(output, sys.stdout, ensure_ascii=False)
        sys.stdout.write("\n")
    except (json.JSONDecodeError, OSError, RecursionError, TypeError, ValueError):
        # A reminder hook must never prevent the user's prompt from being processed.
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
