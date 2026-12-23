import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / "hooks" / "workflow-reminder.py"
POWERSHELL_HOOK = ROOT / "hooks" / "workflow-reminder.ps1"
MIXED_SCOPE_PROMPTS = (
    "API 코드는 수정하지 말고 검토해줘. 새 UI 기능은 구현해줘.",
    "새 UI 기능은 구현해줘. API 코드는 읽기 전용으로 검토해줘.",
    "Review the API without changing code. Then implement a new UI feature.",
    "Implement a new UI feature; review the API in read-only mode.",
)


def run_hook(
    prompt: str,
    *,
    prompt_field: str = "user_prompt",
    raw_input: str | None = None,
) -> subprocess.CompletedProcess[str]:
    payload = raw_input if raw_input is not None else json.dumps({prompt_field: prompt})
    return subprocess.run(
        [sys.executable, str(HOOK)],
        input=payload,
        text=True,
        capture_output=True,
        check=False,
    )


class WorkflowReminderTest(unittest.TestCase):
    def reminder_context(self, prompt: str, *, prompt_field: str = "user_prompt") -> str:
        result = run_hook(prompt, prompt_field=prompt_field)
        self.assertEqual(result.returncode, 0, result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual(
            output["hookSpecificOutput"]["hookEventName"],
            "UserPromptSubmit",
        )
        return output["hookSpecificOutput"]["additionalContext"]

    def assert_reminds(self, prompt: str) -> None:
        context = self.reminder_context(prompt)
        self.assertIn(
            "plan-and-build",
            context,
        )

    def assert_silent(self, prompt: str) -> None:
        result = run_hook(prompt)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")

    def assert_only_workflow(self, prompt: str, expected: str) -> str:
        context = self.reminder_context(prompt)
        for workflow in (
            "plan-and-build",
            "evidence-first-review",
            "safe-checkpoint",
        ):
            if workflow == expected:
                self.assertIn(workflow, context)
            else:
                self.assertNotIn(workflow, context)
        return context

    def test_reminds_for_new_feature(self) -> None:
        self.assert_reminds("새 사용자 인증 기능을 구현해줘")

    def test_reminds_for_codex_prompt_field(self) -> None:
        context = self.reminder_context(
            "새 사용자 인증 기능을 구현해줘",
            prompt_field="prompt",
        )
        self.assertIn(
            "plan-and-build",
            context,
        )

    def test_reminds_for_new_project_with_multiple_scopes(self) -> None:
        self.assert_reminds("새 프로젝트를 만들고 API와 프론트엔드를 구현해줘")

    def test_reminds_when_new_project_wording_places_new_after_project(self) -> None:
        self.assert_reminds("프로젝트를 새로 작성해줘")

    def test_reminds_for_new_code_in_existing_tdd_project(self) -> None:
        self.assert_reminds("기존 TDD 프로젝트에 결제 기능 코드를 작성해줘")

    def test_reminds_for_multiple_independent_pages(self) -> None:
        self.assert_reminds("독립적인 페이지 3개를 각각 작성해줘")

    def test_skips_read_only_explanation(self) -> None:
        self.assert_silent("이 함수가 어떻게 동작하는지 설명해줘")

    def test_skips_review_of_an_existing_implementation(self) -> None:
        self.assert_silent("기존 인증 기능 구현을 검토해줘")

    def test_skips_ordinary_security_and_branch_reviews(self) -> None:
        for prompt in (
            "보안 검토해줘",
            "브랜치 리뷰해줘",
            "머지 전에 브랜치 리뷰해줘",
            "Review this pull request.",
        ):
            with self.subTest(prompt=prompt):
                self.assert_silent(prompt)

    def test_read_only_branch_review_is_routed_to_branch_merge_review(self) -> None:
        for prompt in (
            "수정하지 말고 브랜치 리뷰해줘",
            "머지 전에 브랜치 리뷰해줘. 파일은 수정하지 마.",
            "read-only branch review please",
            "Review this pull request with no changes to any files.",
        ):
            with self.subTest(prompt=prompt):
                context = self.assert_only_workflow(prompt, "evidence-first-review")
                self.assertIn("branch-merge-review", context)
                self.assertIn("do not modify", context)

    def test_reminds_for_korean_explicit_read_only_review(self) -> None:
        context = self.assert_only_workflow(
            "컨텍스트 문서를 먼저 읽고 현재 파일과 원본 JSON을 읽기 전용으로 "
            "검토해줘. 수정하지 말고 반례도 확인해줘.",
            "evidence-first-review",
        )
        self.assertIn("do not modify", context)

    def test_reminds_for_english_explicit_read_only_review(self) -> None:
        context = self.assert_only_workflow(
            "Review how to implement a new authentication feature in read-only mode "
            "with no changes to any files.",
            "evidence-first-review",
        )
        self.assertIn("raw data", context)

    def test_reminds_for_english_without_changing_code_constraint(self) -> None:
        self.assert_only_workflow(
            "Review this implementation without changing any code.",
            "evidence-first-review",
        )

    def test_explicit_read_only_constraint_suppresses_plan_and_build(self) -> None:
        self.assert_only_workflow(
            "새 인증 기능 구현 계획을 검토해줘. 파일 수정 금지.",
            "evidence-first-review",
        )

    def test_reminds_when_review_also_requests_new_implementation(self) -> None:
        self.assert_reminds("현재 구조를 검토하고 새 인증 기능을 구현해줘")

    def test_combines_scoped_review_and_implementation(self) -> None:
        for prompt in MIXED_SCOPE_PROMPTS:
            with self.subTest(prompt=prompt):
                context = self.reminder_context(prompt)
                self.assertLess(
                    context.index("plan-and-build"),
                    context.index("evidence-first-review"),
                )
                self.assertNotIn("safe-checkpoint", context)

    def test_no_change_constraint_without_separate_review_stays_silent(self) -> None:
        for prompt in (
            "새 인증 기능을 구현해줘. 파일 수정 금지.",
            "Do not modify any files. Implement a new authentication feature.",
        ):
            with self.subTest(prompt=prompt):
                self.assert_silent(prompt)

    def test_reminds_when_english_review_requests_follow_up_implementation(self) -> None:
        self.assert_reminds(
            "Review the current structure, then implement a new authentication feature."
        )

    def test_skips_small_localized_edit(self) -> None:
        self.assert_silent("버튼 문구의 오타 한 글자만 수정해줘")

    def test_reminds_for_selective_commit_and_push(self) -> None:
        context = self.assert_only_workflow(
            "이번 요청에 해당하는 변경만 커밋하고 푸시해줘.",
            "safe-checkpoint",
        )
        self.assertIn("authorization", context)

    def test_reminds_for_natural_selective_commit_variants(self) -> None:
        for prompt in (
            "이 변경만 커밋해줘.",
            "src/a.py만 커밋해줘.",
            "Commit these changes only.",
            "Commit only src/a.py.",
        ):
            with self.subTest(prompt=prompt):
                self.assert_only_workflow(prompt, "safe-checkpoint")

    def test_skips_plain_commit_request_without_checkpoint_intent(self) -> None:
        self.assert_silent("변경사항을 커밋해줘.")

    def test_reminds_for_handoff_and_resume_request(self) -> None:
        self.assert_only_workflow(
            "퇴근 전 체크포인트를 남기고 집에서 이어서 할 수 있도록 "
            "인수인계 문서를 갱신해줘.",
            "safe-checkpoint",
        )

    def test_reminds_for_english_checkpoint_request(self) -> None:
        self.assert_only_workflow(
            "Create a safe checkpoint and handoff so I can resume this work tomorrow.",
            "safe-checkpoint",
        )

    def test_skips_simple_leaving_message(self) -> None:
        self.assert_silent("오늘은 퇴근합니다.")

    def test_skips_checkpoint_and_handoff_explanations(self) -> None:
        for prompt in (
            "체크포인트가 무엇인지 설명해줘.",
            "인수인계 문서의 의미를 설명해줘.",
            "How does a checkpoint work? Just explain it.",
            "What does handoff mean?",
        ):
            with self.subTest(prompt=prompt):
                self.assert_silent(prompt)

    def test_combines_implementation_then_checkpoint_in_execution_order(self) -> None:
        context = self.reminder_context(
            "새 인증 기능을 구현하고 검증한 다음 해당 변경만 커밋하고 "
            "집에서 이어서 할 인수인계를 남겨줘."
        )
        plan = context.index("plan-and-build")
        checkpoint = context.index("safe-checkpoint")
        self.assertLess(plan, checkpoint)
        self.assertNotIn("evidence-first-review", context)

    def test_skips_prompts_no_person_typed(self) -> None:
        for prompt in (
            "This session is being continued from a previous conversation that ran out of "
            "context. The summary below covers the earlier portion of the conversation.\n\n"
            "The user asked to implement a new authentication feature and to review the API "
            "without changing code.",
            "You are an independent second-opinion reviewer from a different model family, "
            "conducting a read-only quality and security review of this branch.\n\n"
            "TRUST AND WRITE STATE — export READ_ONLY=1. Do not modify files.",
            "Review this change for security vulnerabilities.\n\n"
            "Changed files (you may Read these and any other file in the repo):\n  - src/api.php\n"
            "Do not modify files; return the findings list.",
            '당신은 OWASP Top 10 전문 보안 전문가입니다.\n당신은 "보안" 역할로 코드 리뷰를 수행합니다.\n'
            "stdin의 <context> 블록에 스코프·diff가 있습니다. 파일을 수정하지 말고 검토하세요.",
            "당신은 OWASP Top 10 전문 웹 애플리케이션 보안 전문가로, 공격면에 정통합니다.\n"
            '당신은 "보안" 역할로 코드 리뷰를 수행합니다.\n'
            "stdin의 <context> 블록을 근거로 파일을 수정하지 말고 검토하세요.",
            "Here is a note offered by a side agent:\n\n> You should know · 새 기능 구현에서 "
            "검토 없이 파일을 수정하지 말라는 제약이 빠졌습니다.",
            '당신은 "보안"의 2차(누락 점검) 리뷰어입니다.\n'
            "stdin의 <context>를 근거로 파일을 수정하지 말고 놓친 결함만 찾으세요.",
            "당신은 코드리뷰 findings의 교차검증자입니다. 파일을 수정하지 말고 검증하세요.\n"
            "stdin의 <FINDINGS>와 <DIFF>를 근거로 판정하세요.",
            'Another Claude session sent a message:\n<teammate-message teammate_id="a">\n'
            "수정하지 말고 검토한 결과를 보고합니다.\n</teammate-message>",
            'Another Claude session sent a message:\n<agent-message from="a1">\n'
            "새 기능 구현 계획을 수정 없이 검토했습니다.\n</agent-message>",
            "Here is a note offered by a side agent:\n\n> Heads up · 새 기능을 구현하면서 "
            "검토 없이 파일을 수정하지 말라는 제약이 빠졌습니다.",
            "<task-notification>\n<task-id>b1</task-id>\n<summary>파일을 수정하지 말고 검토 "
            "completed</summary>\n</task-notification>",
            "<task-notification>\n<summary>Security review found an issue</summary>\n"
            "</task-notification>\n<system-reminder>\nReview it. Do not modify files.\n"
            "</system-reminder>",
        ):
            with self.subTest(prompt=prompt[:40]):
                self.assert_silent(prompt)

    def test_a_person_opening_like_a_template_is_still_heard(self) -> None:
        for prompt in (
            "Review this change for security vulnerabilities. Do not modify files.",
            "<task-notification>\n<summary>done</summary>\n</task-notification>\n"
            "이 결과를 수정하지 말고 검토해줘.",
            "<task-notification>\n<summary>done</summary>\n</task-notification>\n"
            "<system-reminder>\nReview it.\n</system-reminder>\n이 결과를 수정하지 말고 검토해줘.",
            "<task-notification>\na\n</task-notification>\n수정하지 말고 검토해줘.\n"
            "<task-notification>\nb\n</task-notification>",
            "리뷰봇 프롬프트의 'stdin의 <context> 블록' 문구가 맞는지 수정하지 말고 검토해줘.",
            "This session is being continued from a previous conversation that ran out of "
            "context. 그 요약을 수정하지 말고 검토해줘.",
            '아래 리뷰봇 프롬프트를 수정하지 말고 검토해줘.\n당신은 "보안" 역할로 코드 리뷰를 '
            "수행합니다.\nstdin의 <context> 블록을 근거로 리뷰하세요.",
        ):
            with self.subTest(prompt=prompt[:30]):
                self.assert_only_workflow(prompt, "evidence-first-review")

    def test_long_whitespace_does_not_stall_the_hook(self) -> None:
        self.assert_reminds(" " * 60000 + "새 사용자 인증 기능을 구현해줘")
        self.assert_reminds("새 사용자 인증 기능을 구현해줘" + "\n" * 30000 + " \n" * 30000)

    def test_a_scale_word_that_is_not_the_request_stays_silent(self) -> None:
        for prompt in (
            "마이그레이션 끝났어?",
            "업그레이드 후에 에러가 나는데 왜 그럴까",
            "pip install --upgrade pip 가 실패해",
            "what does the rewrite_rules function do in migrations/0001.py",
            "작은 리팩터링 하나만 해줘",
            "디비 마이그레이션 파일은 유산으로 취급해.",
        ):
            with self.subTest(prompt=prompt):
                self.assert_silent(prompt)

    def test_a_lead_assignment_to_a_worker_still_gets_the_review_reminder(self) -> None:
        self.assert_only_workflow(
            "감독: r17/review_p577.md(P577 검토, 읽기 전용)를 진행해 주세요. "
            "결과 r17/review_p577_result.md, 신호 signals/w2-review-p577.done.",
            "evidence-first-review",
        )

    def test_a_request_after_an_environment_preamble_is_still_read(self) -> None:
        self.assert_reminds(
            "[Windows 환경 안내 — 반드시 준수]\n경로는 E: 드라이브 기준이다.\n\n"
            "새 사용자 인증 기능을 구현해줘"
        )

    def test_scale_shows_in_the_request_without_a_new_feature_phrase(self) -> None:
        for prompt in (
            "이 프로젝트의 코드를 최적화 하고 실행 속도를 높이고자 한다. 언어를 바꾸는 것도 "
            "고려할 수 있으니 계획을 만들어줘.",
            "요청만으로 오류·트레이스가 보이는 기존 문제를 고치자.\n"
            "- 쿼리 파라미터로 display_errors 켜기 -> is_office_ip 추가로 사내에서만 가능하게\n"
            "- 특정 요청 헤더로 개발 모드 켜기 -> is_office_ip 사용해서 사내에서만 가능하도록\n"
            "- 쿼리 파라미터로 라우트 오류 추적 출력 -> 사내에서만 볼 수 있게 추가",
        ):
            with self.subTest(prompt=prompt[:30]):
                self.assert_reminds(prompt)

    def test_a_scale_verb_is_a_request_on_its_own(self) -> None:
        for prompt in (
            "PHP 7.4에서 8.5로 업그레이드해 줘",
            "Refactor the parser and preserve the public API",
        ):
            with self.subTest(prompt=prompt):
                self.assert_reminds(prompt)

    def test_a_short_list_or_a_status_report_stays_silent(self) -> None:
        for prompt in (
            "[Windows 환경 안내 — 반드시 준수]\n- 경로는 E: 드라이브 기준이다\n"
            "- 셸은 PowerShell 5.1이다\n- 인코딩은 UTF-8이다\n\n"
            "worker2: 소환 목록의 실제 소비 메서드와 질의 위치를 읽고 결과만 보고해 주세요. "
            "파일은 바꾸지 않습니다.",
            "- 푸쉬해\n- 확인이 필요한 건 정리해서 만들어.",
            "감독: D-go14 허가 — P576 후속 b806ac11를 main 8145f1ee 위에 병합(재생성 없이). "
            "지시 원문은 data/_logs/orchestrator/r17/integ_r17e.md 의 D-go14 줄, 결과는 "
            "signals/w1-integ-r17e.go14. 병합만 하고 추가 작업은 하지 않습니다.",
        ):
            with self.subTest(prompt=prompt[:30]):
                self.assert_silent(prompt)

    def test_length_alone_does_not_select_plan_and_build(self) -> None:
        self.assert_silent(
            "이 함수에 로그를 추가해줘. " + "배경 설명은 다음과 같다. " * 20
        )

    def test_malformed_input_is_non_blocking(self) -> None:
        result = run_hook("", raw_input="not-json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")

    def test_non_object_json_inputs_are_non_blocking(self) -> None:
        for raw_input in ("[]", '"prompt"', "null"):
            with self.subTest(raw_input=raw_input):
                result = run_hook("", raw_input=raw_input)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, "")

    def test_non_string_prompts_are_non_blocking(self) -> None:
        for prompt in ([], {}, 42, True):
            with self.subTest(prompt=prompt):
                result = run_hook(
                    "",
                    raw_input=json.dumps({"user_prompt": prompt}),
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, "")

    def test_powershell_hook_matches_python_fixtures_when_available(self) -> None:
        executable = shutil.which("pwsh") or shutil.which("powershell.exe")
        if executable is None:
            self.skipTest("PowerShell runtime is not available in this environment")

        fixtures = (
            {"user_prompt": "새 사용자 인증 기능을 구현해줘"},
            {"prompt": "Review the existing implementation without changing code."},
            {"user_prompt": "이 변경만 커밋해줘."},
            {
                "user_prompt": "새 인증 기능을 구현하고 해당 변경만 커밋할 "
                "체크포인트를 남겨줘."
            },
            {"user_prompt": "버튼 문구의 오타 한 글자만 수정해줘"},
            {"user_prompt": "체크포인트가 무엇인지 설명해줘."},
            {"user_prompt": "수정하지 말고 브랜치 리뷰해줘"},
            {"prompt": "read-only branch review please"},
            {"user_prompt": "머지 전에 브랜치 리뷰해줘"},
            *({"user_prompt": prompt} for prompt in MIXED_SCOPE_PROMPTS),
            {"user_prompt": "새 인증 기능 구현 계획을 검토해줘. 파일 수정 금지."},
            {"user_prompt": "새 인증 기능을 구현해줘. 파일 수정 금지."},
            {
                "user_prompt": "This session is being continued from a previous conversation "
                "that ran out of context. The summary below covers the earlier portion of the "
                "conversation. 새 인증 기능을 구현해줘."
            },
            {
                "user_prompt": "This session is being continued from a previous conversation "
                "that ran out of context. 그 요약을 수정하지 말고 검토해줘."
            },
            {
                "user_prompt": '아래 프롬프트를 수정하지 말고 검토해줘.\n당신은 "보안" 역할로 '
                "코드 리뷰를 수행합니다.\nstdin의 <context> 블록을 근거로 리뷰하세요."
            },
            {"user_prompt": "감독: review_p577.md(P577 검토, 읽기 전용)를 진행해 주세요."},
            {"user_prompt": "Review this change for security vulnerabilities. Do not modify files."},
            {"user_prompt": "리뷰봇의 'stdin의 <context> 블록' 문구를 수정하지 말고 검토해줘."},
            {
                "user_prompt": "당신은 OWASP 전문가입니다.\n"
                '당신은 "보안" 역할로 코드 리뷰를 수행합니다.\n'
                "stdin의 <context> 블록을 근거로 파일을 수정하지 말고 검토하세요."
            },
            {
                "user_prompt": '당신은 "보안" 역할로 코드 리뷰를 수행합니다. '
                "stdin의 <context> 블록을 근거로 파일을 수정하지 말고 검토하세요."
            },
            {"user_prompt": "이 함수에 로그를 추가해줘. " + "배경 설명은 다음과 같다. " * 20},
            {"user_prompt": "이 모듈을 리팩터링해서 구조를 정리해줘."},
            {
                "user_prompt": "기존 문제를 고치자. 배경은 아래와 같고 세 군데를 각각 바꿔야 한다.\n"
                "- 첫째 경로에 사내 IP 확인을 추가\n- 둘째 경로에도 같은 확인을 추가\n"
                "- 셋째 경로의 출력을 사내에서만 보이게 추가"
            },
            {"user_prompt": "- 푸쉬해\n- 확인이 필요한 건 정리해서 만들어."},
            {"user_prompt": "PHP 7.4에서 8.5로 업그레이드해 줘"},
            {"user_prompt": "업그레이드 후에 에러가 나는데 왜 그럴까"},
            {
                "user_prompt": "🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀 두 군데를 바꾸자. 배경은 아래와 같다.\n"
                "- 첫째 경로에 사내 IP 확인을 추가 🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀\n"
                "- 둘째 경로에도 같은 확인을 추가 🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀"
            },
            {"user_prompt": "Refactor the parser and preserve the public API"},
            {"user_prompt": "새 사용자 인증 기능을 구현해줘" + "\n" * 3000},
            {
                "user_prompt": "[환경 안내]\n- 경로는 E: 드라이브 기준이다\n- 셸은 PowerShell이다\n"
                "- 인코딩은 UTF-8이다\n\n소환 목록의 소비 위치를 읽고 결과만 보고해 주세요. "
                "배경은 다음과 같고 파일은 바꾸지 않습니다. 근거가 되는 위치를 정리해 주세요."
            },
        )
        for fixture in fixtures:
            with self.subTest(fixture=fixture):
                payload = json.dumps(fixture, ensure_ascii=False)
                python_result = subprocess.run(
                    [sys.executable, str(HOOK)], input=payload, text=True,
                    capture_output=True, check=False,
                )
                powershell_result = subprocess.run(
                    [executable, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(POWERSHELL_HOOK)],
                    input=payload, text=True, capture_output=True, check=False,
                )
                self.assertEqual(powershell_result.returncode, 0, powershell_result.stderr)
                self.assertEqual(
                    json.loads(powershell_result.stdout) if powershell_result.stdout else None,
                    json.loads(python_result.stdout) if python_result.stdout else None,
                )


if __name__ == "__main__":
    unittest.main()
