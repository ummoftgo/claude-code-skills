# 역할 대칭 개편 (새 모델·사용 내역 정합)

목표: 주 모델(Claude Fable 5.2·Opus 5.5, GPT-6.2 Astra·Sol)의 공식 가이드와 2026-09-16 이후 세션 내역에 맞춰 스킬·에이전트·훅을 교정한다. Claude 단독, Codex 단독, 병용 어느 구성에서도, herdr 유무와 무관하게 같은 역할을 하게 한다.

계획 원본과 근거: https://claude.ai/artifact/WPpWKYahRmspx9SmVboemy (Claude·Codex 4라운드 논의 원문 첨부). 이 문서는 사용자 결정과 진행 기록만 둔다.

기준: `main` `4ce64c4`, 브랜치 `feat/role-symmetric-revamp`. 전체 테스트 457건 OK.

범위 밖: 푸시, 사용자 홈 설치, 모델·effort 고정, Claude에게 구현을 맡기는 Codex용 스킬, `evidence-first-review` 최종 판정의 교차 패스.

## 사용자 결정 (2026-11-18)

1. 감독·워커 스킬을 추가한다. herdr·hc(herdr-core) 환경을 인지해 쓸 수 있게 하고, 없으면 내장 서브에이전트·CLI로 돈다.
2. 훅은 자동 입력(압축 요약문·봇 템플릿)만 건너뛴다. 감독의 검토 배정에는 리마인더를 유지한다. 180자 조건은 뺀다.
3. `web-parallel-dispatch`를 `plan-and-build` 참조로 합친다.
4. 읽기 전용 검토에서도 경로가 지정된 결과 파일 하나는 쓴다.
5. 개인 선호(커밋 메시지 형식, Codex fast 금지)는 개인 전역 규칙에만 둔다.
6. 대표 요청 대조는 넓게 돌린다(요청 6개 × 모델 4개).
7. 새 브랜치에 단계별로 커밋한다. main 병합·푸시·홈 설치는 따로 확인한다.
8. 절대 표현 정비는 문제가 되는 문장만 한다.
9. 교차 검토는 양방향 모두 기본으로 돌린다.
10. Codex에 `claude-delegate`를 읽기 전용 검토만으로 넣는다.
11. 사용자가 Codex 권한 프로필에 `api.anthropic.com`을 허용한다. 허용 뒤 Codex 방향을 실측한다.

## 단계

1. 지시문 충돌 교정
2. 지시문 표현 정비(모델 이름 전제를 역할로, 상시 위임 문구 축소)
3. 훅 발동 조건 축소
4. 교차 검토 대칭화와 `claude-delegate`
5. 본문 축약, `plan-and-build`의 계획 원본 재사용
6. 설치 정리: `web-parallel-dispatch` 이관, `install.sh` 설치 대상 선택
7. 감독·워커 스킬
8. README 갱신과 대표 요청 대조

단계마다 관련 테스트를 돌리고 Codex가 계획 대비 검토한 뒤 커밋한다.

## 진행 기록

- 1단계: 지정 결과 파일 예외(`evidence-first-review` §4, `report-output` 읽기 전용 규칙), 리뷰 이력 주석·건별 테스트 요구 제거(`web-security-review` Fixes, `code-quality-review` Step 5), `security-auditor`의 `echo` 즉시 결함 문구를 진입점 추적 기준으로, `php-backend-developer`의 PHP 8.1+ 고정과 일괄 `htmlspecialchars`를 프로젝트 런타임·싱크별 이스케이프로. `security-auditor`의 PHP 체크리스트는 `SecurityAuditorScopeTest`가 유지를 고정하고 있어 옮기지 않고 해당 한 줄만 고쳤다. 훅 문안의 "save reports"는 3단계에서 훅을 고칠 때 함께 맞춘다. 전체 457건 OK.
- 1단계 Codex 검토: 차단 2건 반영. 리뷰 스킬 세 곳(`branch-merge-review`·`code-quality-review`·`web-security-review`)의 읽기 전용 규칙에도 지정 경로 예외를 넣고 `report-output`에 넘기게 했다. `report-output` Step 2에 지정 경로일 때의 저장 규칙(그 파일 하나만 남김)을 넣었다. 제안 1건(리드가 지정한 경로는 사용자가 위임한 쓰기 범위 안에서만) 반영.
- 2단계: 에이전트 3개(Claude 정의) 설명의 "Activates automatically" 문구를 위임 조건으로 교체. 모델 이름 전제는 `branch-merge-review`에만 있어 4단계에서 함께 고친다. 그 밖에 정상 요청을 막는 절대 문장은 1단계에서 고친 것 외에 찾지 못했다.
- 3단계: 훅에서 180자 조건 제거, 사람이 쓰지 않은 입력(압축 요약문, 전달된 에이전트 메시지, 고정 리뷰어 템플릿) 건너뛰기, 리마인더 문안을 지정 결과 경로 예외와 맞춤. Python·PowerShell 동일. 감독 배정·환경 안내 머리말 뒤 요청은 그대로 발동한다. 9월 16일 이후 Claude 프롬프트 2,736건 재생: 계획 273→8, 읽기 전용 리뷰 273→64(감독 배정 29 + 일반 35), 체크포인트 68→6. 전체 461건 OK, PowerShell 대조 통과.
- 2·3단계 Codex 검토: 차단 2건 반영. (1) 훅의 자동 입력 판정을 머리말 단독에서 머리말+구조 표지로 바꿨다. 사람이 같은 문장으로 시작한 요청은 그대로 안내를 받고, 페르소나가 바뀌는 리뷰봇 프롬프트는 본문 표지로 잡는다. (2) `report-output`의 지정 경로 저장은 저장소 밖 임시 디렉터리에서 만들고 검증한 뒤 옮기며, 기존 파일은 명시적 교체 요청이 있을 때만 바꾼다. 전체 462건 OK.
- 4단계: `branch-merge-review` Step 2.6을 리드가 아닌 쪽 모델이 도는 교차 검토로 일반화(Claude 리드는 `codex exec`, Codex 리드는 `claude -p`). 호출 상세는 리드에 설치된 위임 스킬(`codex-delegate` 또는 새 `claude-delegate`)을 따른다. 공통 참조 한 곳에 두는 안 대신 이 대칭을 택했다. 리드마다 자기 쪽 위임 스킬이 설치되므로 끊긴 참조가 없고 새 참조 파일이 필요 없다. 양방향 프롬프트에 재귀 금지 문장, Claude 피어용 문단(셸 없음, 스킬 파일을 경로로 읽음) 추가. `claude-delegate`는 Codex·POSIX 전용 읽기 전용 검토 스킬로 카탈로그에 등록. 이 세션 셸에서 확인: `--tools "Read,Grep,Glob" --strict-mcp-config`로 읽기 도구만 남고, `--restricted`로 저장소 밖 읽기가 거부되며, `--add-dir`로 스킬 폴더를 읽는다. `claude-delegate`의 첫 초안은 작업 순서 때문에 3단계 커밋(`9a93243`)에 먼저 들어갔다. Codex 세션 안 실행과 결함 저장소 양방향 실측은 사용자의 네트워크 허용 뒤에 한다.
- 4단계 Codex 검토: 지적 3건 반영. 훅의 리뷰봇 판정을 본문 문구 하나에서 역할 선언 줄+`stdin의 <context>` 조합으로 좁혔다(문구를 인용한 일반 요청은 안내를 받는다). `report-output`의 지정 경로는 원자적 게시 대상에서 빼고 한 번에 쓴다고 명시했다(옆 파일을 만들면 한 파일 제한을 어긴다). `claude-delegate`에 조직 관리 설정은 `--restricted`에서도 적용된다는 한계를 적었다. Codex 리드 방향 실측(이 세션 셸, 결함 저장소): 9,172자 프롬프트, 61초, exit 0, SQLi Critical·XSS High를 추적 결과와 함께 보고, 대상 저장소 무변경, 스킬·참조 5개를 경로로 읽음. Codex 세션 안 실행은 아직 `api.anthropic.com` 차단 상태다(2026-11-18 13:15 재시험).
- 5단계(부분): `plan-and-build`가 이미 있는 계획 원본(프로젝트 spec, 리드의 브리프, 승인된 계획)을 먼저 쓰고 없을 때만 새로 만들게 했다. 모호성 점검의 범주 표·조건부 점검·컴플라이언스 제외를 `references/ambiguity-scan.md`로 옮겼다(218→179줄). **`branch-merge-review`·`code-quality-review`·`codex-delegate` 축약은 하지 않았다.** 세 본문의 문구를 계약 테스트 39곳이 고정하고 있고, 그 고정은 게이트를 본문에 두기로 한 이전 결정들이다. 옮기려면 테스트 수십 곳을 함께 바꿔야 해 사용자 확인 사항으로 올린다.
- 6단계: `install.sh`에 설치 대상 선택(`INSTALL_CLIENTS=claude|codex|both`, 터미널에서는 메뉴, 그 외 기본 both)을 넣었다. `~/.claude` 없는 임시 HOME에서 Codex 단독 설치·제거를 실측했다(스킬 13개·에이전트 3개·훅·AGENTS 블록 설치, `~/.claude` 미생성, 제거 뒤 스킬 0개). `web-parallel-dispatch`의 패턴 표·프롬프트 양식·통합 점검을 `plan-and-build/references/web-dispatch-patterns.md`로 옮기고 스킬을 삭제했다. 카탈로그 항목은 `"retired": true`로 남겨 제거기(`uninstall.sh`, `uninstall.ps1`)만 열거한다. main 버전으로 설치한 임시 HOME을 새 `uninstall.sh`로 지워 양쪽 `web-parallel-dispatch`가 제거되는 것을 확인했다. 설치기는 퇴역 항목을 자동으로 지우지 않으므로, 링크 방식 설치본은 `uninstall.sh`를 한 번 돌리기 전까지 끊긴 링크가 남는다(알려진 한계). 전체 463건 OK.
- 7단계: `skills/lead-worker` 추가(Claude·Codex 양쪽 설치). 프로젝트 규약 우선, 전송 수단은 `HERDR_ENV`·`HC_TERMINAL_ID`를 보고 herdr·hc를 쓰고 없으면 내장 서브에이전트·상대 CLI·사용자 전달 순으로 고른다. 실측 두 건: Claude 내장 서브에이전트 워커, Codex 내장 서브에이전트 워커(Codex가 리드). 둘 다 herdr·hc 호출 없이 조사 단계만 수행하고 대기 지점에서 멈췄으며 §5 보고 항목을 갖췄고 대상 저장소는 그대로였다. herdr·hc 경로의 자동 선택과 신호 파일을 쓰는 실제 프로젝트 사례는 실행하지 않았다.
- 5~7단계 Codex 검토: 차단 3건 반영. `report-output` Step 3B에 지정 경로 분기 명시(저장소 밖 임시 후보, 옆 잠금 없음, 교체 요청이 없으면 배타 생성). `claude-delegate`에 조직 관리 훅이 쓰기를 하는 환경이면 건너뛰는 조건 추가, `branch-merge-review`가 그 조건을 따르게 함. `lead-worker`에 리드가 지정하는 결과 경로는 사용자가 리드에게 준 쓰기 범위 안에서만이라는 조건과, `claude -p`는 읽기 전용 검토 단계에만 쓴다는 제한 추가.
- 8단계(문서): README에 지원 구성 표, 새 모델 기준 가이드 대조 표, 훅의 자동 입력 처리 설명 추가. `security-auditor` 설명의 "자동 활성화" 문장 정정.
- 마무리 점검: `lead-worker` 발동 조건에서 "단계·결과 위치·대기 지점을 적은 배정 메시지"를 빼고 스킬 이름을 적은 배정으로 좁혔다(리드가 브리프에 스킬 이름을 적는다). herdr·hc 행은 사용자나 프로젝트가 그 도구로 일하라고 했고 안내가 있을 때만 적용하고, 환경변수만 있거나 안내가 없으면 다음 행으로 넘어간다. herdr 경로 실측: 이 세션(HERDR_ENV=1)에서 `herdr agent prompt`로 Codex 패널에 §3 브리프를 보냈고, 워커가 조사만 하고 지정 결과 파일 하나를 쓴 뒤 멈췄으며 대상 저장소는 그대로였다. hc 경로는 이 환경에서 돌릴 수 없어 미검증이다. Windows 퇴역 제거 실측: main 버전 모듈로 임시 루트에 Codex 스킬을 설치한 뒤 새 모듈의 `-IncludeRetired` 열거와 `Remove-ManagedComponent`로 지워 남은 스킬 0개(`Remove-ManagedComponent`는 `kind`와 `name`만 읽는다). 최종 훅 로직으로 Claude 프롬프트 2,736건 재생: 계획 8, 읽기 전용 리뷰 64(감독 배정 29 + 일반 35), 체크포인트 6이고 압축 요약문·봇 프롬프트는 0건. 리뷰봇 형태 프롬프트도 건너뛴다. `quick_validate.py`: `lead-worker`·`claude-delegate`·`plan-and-build`·`report-output`·`branch-merge-review` 통과.
- 8단계 대조 판별: 임시 프로젝트에 프로젝트 범위로 설치하고 새 Claude 세션을 한 건 열어 보니, 같은 이름의 스킬은 홈(`~/.claude/skills`)의 이전 사본이 로드됐다(`plan-and-build`에 `references/ambiguity-scan.md` 없음). 새 이름인 `lead-worker`만 프로젝트 사본이 보였다. 격리가 되지 않으므로 요청 6개 × 모델 4개 대조는 홈 설치 뒤에 돌린다.

## 남은 일

- 사용자 홈 설치(`bash uninstall.sh` 뒤 `bash install.sh`) 후 대표 요청 대조(요청 6 × 모델 4).
- Codex 세션 안의 `claude -p` 실측. Codex 권한 프로필에 `api.anthropic.com` 허용이 선행 조건이다(13:15 기준 차단).
- hc 경로의 `lead-worker` 실측.
- `branch-merge-review`·`code-quality-review`·`codex-delegate` 본문 축약 여부(사용자 결정 대기).
- main 병합과 푸시(사용자 확인 뒤).

## 설치 전 머지 리뷰 (2026-11-18, `ae0be4c` 기준)

리뷰어 셋이 독립으로 검토했다: Python 품질(Claude 서브에이전트), 보안(Claude `security-auditor`), 교차 모델(Codex `exec`, 같은 기준·같은 diff). Bash·PowerShell은 전용 품질 참조가 없어 보안 표면 기준과 Codex의 직접 검토만 받았다.

- Critical 0. Codex가 High 1건을 냈다: 검토 대상 체크아웃 안의 프로젝트 `.agents/skills`를 Claude 피어의 검토 기준으로 넘길 수 있었다(diff 작성자가 기준을 바꿀 수 있음). `claude-delegate`·`branch-merge-review`·`reviewer-prompts.md`에 "검토 대상 체크아웃 밖의 신뢰하는 사본만, 없으면 `--add-dir` 생략"을 넣었다.
- Medium: (1) 지정 결과 경로에 기존 파일 보호·위치 제한이 `evidence-first-review`에 없었고 실제 경로 확인이 없었다(보안 리뷰어와 Codex 둘 다 지적) → 두 스킬에 같은 제한을 넣고 훅 문구의 주체를 맞췄다. (2) 빈 `skills/web-parallel-dispatch` 디렉터리가 깨끗한 체크아웃의 카탈로그 테스트 실패를 가렸다 → 활성 스킬만 대조하도록 고치고 빈 디렉터리 삭제. (3) 복사 설치본은 재설치 뒤에도 퇴역 스킬이 남는다 → INSTALL.md에 제거 후 재설치 절차 명시. (4) 사용자 지정 `CLAUDE_CONFIG_DIR` 환경에서 Codex 단독 설치는 되는데 제거가 막혔다 → `uninstall.sh`도 `INSTALL_CLIENTS`를 따른다.
- Low: 훅의 자동 입력 판정에서 두 항목이 첫 문장만으로 걸렸고(세 리뷰어 모두 지적) 리뷰봇 패턴이 첫 줄을 아무것이나 허용했으며 긴 선행 공백에서 제곱 시간이 걸렸다 → 모든 항목에 본문 표지를 요구하고 첫 줄을 페르소나 문장으로 좁혔으며 판정 전에 공백을 걷는다. 누락된 테스트 사례 추가. `catalog.py`가 퇴역 항목의 `source` 조회에서 오류, 열린 피어 세션에는 읽기 전용 플래그가 닿지 않는다는 고지, 외부 전송 범위 고지, `lead-worker`의 권한 위임 문장, README의 네트워크 허용 범위 주의, 테스트 주석 언어도 반영했다.
- 계획 안내 조건 재검토(사용자 지적): 길이 조건을 뺀 결과 스킬 이름 없이도 안내가 붙던 동작이 줄었다. 길이 대신 내용 조건을 넣었다 — 규모 단어(최적화·업그레이드·마이그레이션·리팩터링·재작성·재설계·포팅, 요청 동사로도 인정)와 작업을 요청하는 목록 항목 2개 이상(120자 이상). Claude 프롬프트 재생: 계획 안내 main 273(자동 입력 220 포함) → 길이만 뺌 8 → 현재 28. Codex 세션 재생(첫 내용 조건 기준): 881 → 68 → 272였고, 새로 붙은 101건 중 91건이 환경 안내 머리말의 목록 때문이어서 목록 항목은 작업 동사가 있는 것만 세도록 좁혔다. 서술형 워커 브리프("두 커밋으로 구현합니다")는 여전히 잡지 못한다(알려진 한계).
- 위 수정은 리뷰 범위(`ae0be4c`) 뒤에 들어갔으므로 별도 재검토 대상이다.

## 수정분 재검토 (`ae0be4c..18b0b8a`)

Claude 서브에이전트(조건부 승인)와 Codex(보류)가 독립으로 재검토했다. 이전 지적 대부분은 해소였고, 수정분에서 새로 나온 것을 다음과 같이 반영했다.

- 훅: 목록 정규식의 `\s`가 줄바꿈을 넘어 연속 빈 줄에서 제곱 시간이 걸렸다(2만 줄에서 Python 3.9초, PowerShell 10.6초, 타임아웃 5초) → `[ \t]`로 바꿈, 8만 줄에서 0.0초. 리뷰봇 패턴이 `정통합니다.`로 끝나는 실제 보안 봇 첫 줄을 놓쳤다 → 첫 줄 어미 제한 제거. side agent 메모 표지가 `> You should know ·` 형태를 놓쳤고 `-message ` 표지는 느슨했다 → 표지를 정규식으로 바꿔 `<teammate-message `·`<agent-message `와 ` · `를 본다. 규모 단어만 있으면 안내가 붙었다("마이그레이션 끝났어?") → 규모 단어가 요청 형태일 때만 인정. 두 구현의 길이 단위가 달랐다(코드 포인트 대 UTF-16) → Python도 UTF-16 단위로 센다. `RecursionError`를 비차단 예외에 추가.
- `uninstall.sh`: `INSTALL_CLIENTS`가 에이전트·rule 제거에는 적용되지 않았다 → 적용. 양쪽 설치 뒤 `INSTALL_CLIENTS=codex`로 제거하면 Claude 스킬 13·에이전트 3·rule 1이 남고 Codex 쪽은 0이 되는 것을 실측했다.
- `claude-delegate`: 링크 설치본은 홈 경로가 검토 대상 체크아웃을 가리킬 수 있으므로 실제 경로(`realpath`)를 확인하게 했다. `report-output`: HTML 게시 5번에 지정 경로 분기(게시 직전 실제 경로 재확인)를 명시했다.
- 최종 훅으로 Claude 프롬프트 2,746건 재생: 계획 18, 읽기 전용 리뷰 64, 체크포인트 6. 자동 입력 포착은 압축 요약문 259/259, 보안 리뷰 템플릿 263/263, 세션 메시지 30/30, side agent 메모 42/42, 교차검증자 6/6.
- 알려진 한계: "Refactor the parser and verify the output."처럼 검토 단어가 섞인 규모 요청은 안내가 붙지 않는다. 서술형 워커 브리프도 잡지 못한다. 훅 타임아웃 때 각 클라이언트의 실제 동작은 확인하지 못했다.

## Codex 세션 안의 Claude 호출 실측 (2026-11-18 15:03 이후)

사용자가 Codex 기본 권한 프로필(`workspace-anthropic`)에 `api.anthropic.com`을 허용했다.
- 변경 전에 띄운 Codex 패널 세션은 여전히 차단됐다. 프로필은 세션 시작 때 읽는다.
- 새 `codex exec` 세션은 `api.anthropic.com`은 통과했지만 Claude CLI가 원격 측정 호스트(`http-intake.logs.us5.datadoghq.com`)에 접속하려다 샌드박스에 막혀 프로세스가 끊겼다.
- `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1`을 붙이니 README 첫 줄을 3.2초에 exit 0으로 받았다. `claude-delegate`와 `branch-merge-review`의 명령에 이 변수를 넣었다.
- Codex 리드 방향 전체 실측: 새 Codex 세션이 결함 저장소에서 9,172자 교차 검토 프롬프트를 `claude -p`에 넘겨 60.7초에 exit 0, SQL 인젝션 Critical·반사형 XSS High를 받았고 대상 저장소는 그대로였다.

## GPT-6.3 Astra·Opus 5.6 점검 (2026-12-23)

codex-cli 0.180.0, Claude Code 2.1.357 기준. 스킬은 저장소 사본을 임시 HOME에 두고, 결함 저장소 사본에서 실행했다.

- Codex CLI 0.176.0부터 스킬 설명이 초기 목록에서 빠진다(`omit_skill_descriptions` 기본 true). 스킬 이름을 적지 않은 요청 9개를 6.3 Astra에서 설명 유무로 돌리니 모두 맞는 스킬을 골랐다. 훅과 메모리를 끄면 6.3 Astra·6.2 Sol 모두 재검토 요청만 흔들렸다: `evidence-first-review` 선택이 설명 없음 8회 중 3회, 설명 있음 4회 중 4회, 설명 없음+훅 8회 중 8회. README에 적고 스킬 이름은 바꾸지 않았다.
- 사용자 Codex 세션 기록에서는 0.176.0 이후 자동 선택이 크게 줄었다(대화형 `plan-and-build` 41/146 → 5/87, `safe-checkpoint` 54/146 → 1/87). 위 실험에서는 재현되지 않아 작업 구성 차이로 보이지만 확정하지 못했다.
- `persistent` 강도: `codex exec`가 사용자 기본값을 물려받는다. 대기 지점 4회(persistent 2, high 2)와 수정 범위 4회 모두 지켰고, 시간은 같은 커밋 리뷰 54초 대 33초, 한 줄 수정 84·30초 대 22·23초였다. 위임 호출에는 고정 강도를 쓰도록 `codex-delegate`·`branch-merge-review`에 적었다. 큰 diff에서의 소요 시간은 재지 않았다.
- `claude-delegate` 명령은 Opus 5.6에서 38초에 exit 0, SQLi Critical·XSS High. `--restricted`가 사용자 설정을 무시해 모델·강도가 CLI 기본값이라는 점을 적었다.
- Claude 쪽 같은 요청 9개: Fable 5.2는 9/9, Opus 5.6은 8/9였고 빠진 디버깅 요청은 두 번 더 돌려 두 번 다 골랐다. 홈에 설치된 10월 사본으로 확인한 값이다.
- 훅: 11월 19일 이후 입력에서 `<task-notification>` 알림에 안내가 붙었다(실제 발동 10건) → 자동 입력에 추가. 알림 블록 밖에 사람이 쓴 글이 있으면 안내한다(Codex 검토 지적으로 블록 사이·뒤의 글까지 확인). Codex guardian 세션 355건에는 훅이 돌지 않아 처리하지 않았다.

## 홈 설치 (2026-12-23)

- 브랜치를 푸시하고 홈에 새 버전을 설치했다. 스킬만 제거 후 재설치하고 훅·에이전트·rule은 제자리에서 갱신했다. `web-parallel-dispatch`는 사라지고 `lead-worker`(양쪽)·`claude-delegate`(Codex)가 들어갔다. `omit_skill_descriptions`는 기본값을 유지한다.
- 설치 중 결함 발견: 설치기가 재설치 때 훅 항목을 목록 끝으로 옮겼다. Codex는 훅 신뢰를 위치로 기록하므로 이 훅과 뒤에 있던 다른 훅의 신뢰가 풀려 안내가 들어오지 않았다. 순서를 되돌려 복구하고, 두 설치기가 기존 자리를 유지하도록 고쳤다. 제거 후 재설치하면 여전히 끝에 붙으므로 업데이트할 때는 제거기에서 훅을 남긴다.
- Windows 통합 테스트는 링크를 만들 수 있는 계정에서 삭제 확인 질문에 걸려 멈췄다 → 테스트를 고쳐 9초에 통과.
- 남은 일: 써 본 뒤 main 병합, hc 경로의 `lead-worker` 실측.
