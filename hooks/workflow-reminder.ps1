$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2.0

# Inject non-blocking workflow reminders for Claude Code and Codex prompts.
#
# Skill selection principle (invariant): this hook reminds only about workflows whose
# cost of being missed is high — authority, work state, and structural decision
# boundaries (plan-and-build, evidence-first-review, safe-checkpoint). Skills that are
# "how to carry out the work" methodologies, such as systematic-debugging, are left to
# description-based automatic skill selection; their trigger phrasing ("fix this") is
# indistinguishable from ordinary requests, so hooking them produces false positives.
# Adding a workflow here requires clearing that bar, not just being useful.
#
# The regexes below are validated by the true-positive and false-positive cases in
# tests/test_workflow_reminder.py. Do not edit them casually: any change here must be
# accompanied by an update to that suite, which is the authoritative record of the
# coverage rather than a count quoted in this comment.

$utf8 = New-Object System.Text.UTF8Encoding($false)
[Console]::InputEncoding = $utf8
[Console]::OutputEncoding = $utf8

$options = [Text.RegularExpressions.RegexOptions]::IgnoreCase -bor [Text.RegularExpressions.RegexOptions]::Singleline

function New-WorkflowRegex {
    param([string]$Pattern)
    return (New-Object -TypeName Text.RegularExpressions.Regex -ArgumentList @($Pattern, $options))
}

$action = New-WorkflowRegex (
    '구현|개발|만들|작성|추가|생성|구축|도입|' +
    '\b(?:implement|build|create|develop|add|scaffold|introduce|set\s*up)\b|' +
    '\bwrite\b.{0,30}\bcode\b'
)

$substantial = New-WorkflowRegex (
    '새(?:로운)?\s*.{0,30}(?:프로젝트|기능|서비스|앱|애플리케이션|api|페이지|컴포넌트|모듈)|' +
    '(?:프로젝트|서비스|앱|애플리케이션).{0,20}(?:새로|처음부터).{0,20}(?:구현|개발|만들|작성|생성|구축)|' +
    '(?:프로젝트|기능|서비스|api|페이지|컴포넌트|모듈).{0,30}(?:구현|개발|만들|추가|생성|구축)|' +
    '(?:TDD|테스트\s*우선).{0,30}프로젝트.{0,50}(?:기능|코드).{0,30}(?:구현|개발|작성|추가|생성)|' +
    '(?:여러|다수|복수|동시에|병렬|나눠서|각각|독립적인?).{0,50}(?:구현|개발|작성|작업|기능|페이지|컴포넌트)|' +
    '\bnew\s+(?:project|feature|service|app|application|api|page|component|module)\b|' +
    '\b(?:from\s+scratch|multiple|in\s+parallel)\b|' +
    '\b(?:implement|build|create|add)\b.{0,40}\b(?:feature|auth|authentication|api|page|component|module|service|project)\b|' +
    '(?:backend|back-end).{0,50}(?:frontend|front-end)|(?:frontend|front-end).{0,50}(?:backend|back-end)'
)

$smallEdit = New-WorkflowRegex (
    '(?:작은|간단한?|사소한?|한\s*줄|한\s*글자|오타|문구만|색상만)|' +
    '\b(?:tiny|small|trivial|one[- ]line|typo|copy[- ]only)\b'
)

$reviewIntent = New-WorkflowRegex (
    '(?:설명|검토|리뷰|감사|분석|조사|점검|확인|검증|대조|반례|검색|찾아|요약|번역|상태)|' +
    '\b(?:explain|review|audit|analy[sz]e|inspect|investigate|verify|validate|' +
    'check|research|search|summari[sz]e|translate|status)\b'
)

$explicitMutation = New-WorkflowRegex (
    '(?:구현|개발|추가|생성|구축|도입|수정)' +
    '(?:해|해줘|해주세요|하자|해라|하고|한\s*(?:뒤|다음)|해서)|' +
    '코드.{0,20}작성(?:해|해줘|해주세요|하자|해라)|' +
    '만들(?:어|어줘|어주세요|고)|고쳐(?:줘|주세요)?|' +
    '(?:^|[,.!?;:]\s*|\b(?:please|and|then|also|now)\s+|' +
    '\b(?:can|could|would|will)\s+you\s+|' +
    '\b(?:need|want)\s+(?:you\s+)?to\s+)' +
    '(?:implement|build|create|develop|add|scaffold|introduce|fix|change|update)\b'
)

$noChanges = New-WorkflowRegex (
    '읽기\s*전용|무수정|(?:수정|변경)\s*없이|' +
    '(?:파일|코드|내용|작업물)?\s*(?:을|를|은|는)?\s*' +
    '(?:수정|변경|편집)(?:은|는|을|를)?\s*(?:하지\s*말|하지\s*마|금지)|' +
    '(?:파일|코드)\s*(?:생성|작성|수정|변경)\s*금지|' +
    '건드리지\s*마|' +
    '\bread[- ]only\b|\bno\s+changes?\b|' +
    '\bwithout\s+(?:making\s+)?(?:any\s+)?changes?\b|' +
    '\bwithout\s+(?:changing|modifying|editing)\s+(?:any\s+)?(?:code|files?)\b|' +
    '\bdo\s+not\s+(?:modify|edit|change|write)\b|' +
    '\bdo\s+not\s+make\s+(?:any\s+)?changes?\b|' +
    "\bdon['’]t\s+(?:modify|edit|change|write)\b|" +
    "\bdon['’]t\s+make\s+(?:any\s+)?changes?\b|" +
    '\bno\s+(?:file|code)\s+(?:modifications?|edits?|writes?)\b'
)

$evidenceReviewIntent = New-WorkflowRegex (
    '(?:검토|리뷰|감사|분석|조사|점검|확인|검증|대조|반례)|' +
    '\b(?:review|audit|analy[sz]e|inspect|investigate|verify|validate|check)\b'
)

$checkpointOrHandoffAction = New-WorkflowRegex (
    '(?:체크\s*포인트|인수\s*인계).{0,30}' +
    '(?:남기|만들|작성|생성|갱신|업데이트|준비|정리|저장)|' +
    '(?:체크\s*포인트|인수\s*인계)\s*(?:해\s*줘|해주세요|하자|해라)|' +
    '(?:남기|만들|작성|생성|갱신|업데이트|준비|정리|저장).{0,30}' +
    '(?:체크\s*포인트|인수\s*인계)|' +
    '\b(?:create|make|leave|write|update|prepare|record|save|finish)\b' +
    '.{0,50}\b(?:checkpoint|hand[- ]?off|handover)\b|' +
    '\b(?:checkpoint|hand[- ]?off|handover)\b.{0,40}' +
    '\b(?:this|the|my|our)\s+(?:work|changes?|task|project)\b|' +
    '\bWIP\b.{0,20}\b(?:commit|checkpoint)\b|' +
    '(?:WIP|작업\s*중).{0,20}(?:커밋|체크\s*포인트)'
)

$resumeIntent = New-WorkflowRegex (
    '(?:집|다른\s*곳|내일).{0,30}(?:이어|재개)|' +
    '(?:이어|재개).{0,30}(?:집|다른\s*곳|내일)|' +
    '재개\s*(?:지점|명령|방법|할\s*수)|' +
    '\b(?:resume|continue|pick\s+up)\b.{0,40}\b(?:this|the)\s+(?:work|task|project)\b|' +
    '\b(?:tomorrow|later|elsewhere|from\s+home)\b.{0,40}' +
    '\b(?:resume|continue|pick\s+up)\b'
)

$leavingWorkIntent = New-WorkflowRegex (
    '퇴근\s*(?:전|하기\s*전).{0,30}(?:마무리|정리|체크\s*포인트|인수\s*인계|커밋|푸시)|' +
    '(?:마무리|정리|체크\s*포인트|인수\s*인계).{0,30}퇴근'
)

$selectiveGitIntent = New-WorkflowRegex (
    '(?:이|해당|이번|현재|관련|요청한|지정한|선택한).{0,50}' +
    '(?:변경(?:사항)?|파일|내용).{0,12}만.{0,30}(?:커밋|푸시)|' +
    '(?:^|\s)\S+\s*만\s*(?:커밋|푸시)|' +
    '(?:커밋|푸시).{0,30}(?:해당|이번|현재|관련|요청한|지정한|선택한).{0,30}' +
    '(?:변경(?:사항)?|파일|내용).{0,12}만|' +
    '\b(?:commit|push)\s+(?:only\s+)?' +
    '(?:these|those|the|specified|selected|current)\s+(?:changes?|files?)' +
    '(?:\s+only)?\b|' +
    '\b(?:commit|push)\s+only\s+[\w./-]+|' +
    '\b(?:commit|push)\s+[\w./-]+\s+only\b|' +
    '\bonly\s+(?:commit|push)\b.{0,40}\b(?:changes?|files?)\b|' +
    '\b(?:commit|push)\b.{0,30}\b(?:only|specified|selected)\b.{0,30}' +
    '\b(?:changes?|files?)\b'
)

# Prompts no person typed: a compaction summary, a relayed agent message, a fixed reviewer
# template. Each needs its opening line and a marker (a regex) from the template's body, so a person who
# happens to start with the same words is still heard. A lead's assignment to a worker is a
# real task and is not listed here.
$automatedPrompts = @(
    @('This session is being continued from a previous conversation that ran out of context', 'The summary below covers the earlier portion'),
    @('Another Claude session sent a message', '<(?:teammate|agent)-message '),
    # A background task's notice: nothing but such blocks, since any other words are the user's.
    @('<task-notification>', '\A(?:<(task-notification|system-reminder)>(?:(?!</\1>)[\s\S])*</\1>\s*)+\z'),
    @('Here is a note offered by a side agent:\s*> ', ' · '),
    @('You are an independent second-opinion reviewer from a different model family', 'TRUST AND WRITE STATE'),
    @('Review this change for security vulnerabilities\.', 'Changed files \(you may Read these'),
    @('당신은 코드리뷰 findings의 교차검증자입니다', '<FINDINGS>'),
    # The review bot opens with a persona sentence that varies, then a fixed role line.
    @('(?:당신은 [^\n]*\n)?당신은 "[^"\n]+"(?: 역할로 코드 리뷰를 수행합니다|의 2차\(누락 점검\) 리뷰어입니다)', 'stdin의 <context>')
)

function Test-AutomatedPrompt([string]$Prompt) {
    # Trim first: a leading \s* in front of these patterns backtracks on long whitespace.
    $text = $Prompt.TrimStart()
    foreach ($entry in $automatedPrompts) {
        if ([regex]::IsMatch($text, '\A' + $entry[0]) -and [regex]::IsMatch($text, $entry[1])) {
            return $true
        }
    }
    return $false
}

# Work whose size shows in what is asked rather than in a "new feature" phrase.
# The scale word has to be the thing requested: "마이그레이션 끝났어?" and "pip install --upgrade" are not.
$scaleWork = [regex]::new(
    '(?:최적화|업그레이드|마이그레이션|리팩터링|리팩토링|재작성|재설계|포팅)(?:을|를)?\s*' +
    '(?:해|하[자고려면는]|계획|작업)|' +
    '(?:^|[.!?;:]\s*|\b(?:please|and|then|to)\s+)' +
    '(?:refactor|migrate|upgrade|rewrite|redesign)\b(?![-_])',
    [System.Text.RegularExpressions.RegexOptions]::IgnoreCase
)

# A request that enumerates separate changes: two or more list items that each ask for one.
# Items without an action word are context (an environment preamble, a list of paths).
# [ \t] rather than \s: \s crosses newlines and backtracks across runs of blank lines.
$listItem = [regex]::new('(?m)^[ \t]*(?:[-*•]|\d+[.)])[ \t]+(\S[^\r\n]*)')
$multiItemMinLength = 120

$planReminder = 'Inspect the requested scope first. A small, localized edit with an obvious solution ' +
    'proceeds directly; substantial implementation invokes plan-and-build before editing ' +
    'code. Reuse decisions already authorized for this scope; this reminder is not a request ' +
    'for another approval or test pass.'

$evidenceReviewReminder = 'This request may include a read-only review. Route by mode before scope: rechecks, ' +
    'final approval, and verification of specific claims, raw data, or non-Git directories ' +
    'use evidence-first-review even for a PR or branch; a first-time PR/branch review uses ' +
    'branch-merge-review; a narrower review uses the matching quality or security skill. ' +
    'Within the read-only review, do not modify the reviewed files, install tools, or change ' +
    'Git state; write a result file only at a path the user named, or a lead named within the ' +
    'scope the user gave it. A no-change constraint on one scope does not withdraw ' +
    'authorization for separate implementation work.'

$safeCheckpointReminder = 'If the user is requesting a checkpoint or handoff, invoke safe-checkpoint before any ' +
    'Git or handoff write. Handoff writes, staging and commit, remote push, and failed WIP ' +
    'commits each need their own explicit authorization; quoted or hypothetical requests ' +
    'are not authorization.'

try {
    $raw = [Console]::In.ReadToEnd()
    $payload = $raw | ConvertFrom-Json -ErrorAction Stop
    if ($null -eq $payload -or $payload -isnot [pscustomobject]) { exit 0 }

    $prompt = ''
    if ($payload.PSObject.Properties.Name -contains 'user_prompt') { $prompt = $payload.user_prompt }
    elseif ($payload.PSObject.Properties.Name -contains 'prompt') { $prompt = $payload.prompt }
    if ($prompt -isnot [string]) { exit 0 }
    if (Test-AutomatedPrompt $prompt) { exit 0 }

    $text = (($prompt -split '\s+') -join ' ').Trim()
    if ([string]::IsNullOrEmpty($text)) { exit 0 }

    $reminders = @()

    $shouldPlan = $false
    # ponytail: keyword intent only; use explicit scope metadata if routing must decide authority.
    $mixedIntent = $evidenceReviewIntent.IsMatch($text) -and $explicitMutation.IsMatch($text)
    if ((-not $noChanges.IsMatch($text) -or $mixedIntent) -and ($action.IsMatch($text) -or $scaleWork.IsMatch($text))) {
        $actionItems = @($listItem.Matches($prompt) | Where-Object { $action.IsMatch($_.Groups[1].Value) }).Count
        $multiItem = $text.Length -ge $multiItemMinLength -and $actionItems -ge 2
        $isSubstantial = $substantial.IsMatch($text) -or $scaleWork.IsMatch($text) -or $multiItem
        $isSmallOnly = $smallEdit.IsMatch($text) -and -not $isSubstantial
        $isReviewOnly = $reviewIntent.IsMatch($text) -and -not $explicitMutation.IsMatch($text)
        $shouldPlan = -not $isSmallOnly -and -not $isReviewOnly -and $isSubstantial
    }
    if ($shouldPlan) {
        $reminders += $planReminder
    }

    if ($noChanges.IsMatch($text) -and $evidenceReviewIntent.IsMatch($text)) {
        $reminders += $evidenceReviewReminder
    }

    if (
        $checkpointOrHandoffAction.IsMatch($text) -or
        $resumeIntent.IsMatch($text) -or
        $leavingWorkIntent.IsMatch($text) -or
        $selectiveGitIntent.IsMatch($text)
    ) {
        $reminders += $safeCheckpointReminder
    }

    if ($reminders.Count -eq 0) { exit 0 }

    $output = [ordered]@{
        hookSpecificOutput = [ordered]@{
            hookEventName = 'UserPromptSubmit'
            additionalContext = [string]::Join("`n`n", $reminders)
        }
    }
    [Console]::Out.WriteLine(($output | ConvertTo-Json -Depth 5 -Compress))
} catch {
    # Reminder failures must never block a submitted prompt.
    exit 0
}

exit 0
