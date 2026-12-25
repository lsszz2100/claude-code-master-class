# -*- coding: utf-8 -*-
"""
build_course.py
Claude Code 마스터 클래스 — 챕터 마크다운 → 단일 강의 사이트(index.html).
Claude Code 확장 기능 전반을 다루는 자체 집필 강의. 외부 저장소 참조 없음.
- 사이드바 TOC + scroll-spy, 라이트/다크 토글, mermaid(jsDelivr @11 ESM), highlight.js
- 챕터간 링크는 인페이지 앵커로 재작성
"""
import os
import re
import html
import json
import datetime
import markdown

HERE = os.path.dirname(__file__)
SRC = os.path.join(HERE, "content")
OUT = os.path.join(HERE, "index.html")

SITE_URL = "https://claude-code-tutorial-ko.vercel.app"
SITE_NAME = "Claude Code 마스터 클래스"
AUTHOR = "AI_Innovation_Studio"

# 챕터 순서: (파일명, 사이드바 제목)
CHAPTERS = [
    ("01-intro-install.md", "Claude Code란? · 설치"),
    ("02-basics-permissions.md", "첫 세션 · 권한 · 플랜 모드"),
    ("03-models.md", "모델과 성능"),
    ("04-commands.md", "명령어 · 슬래시 커맨드"),
    ("05-claude-md.md", "CLAUDE.md · 프로젝트 지침"),
    ("06-memory.md", "자동 기억 (Agent Memory)"),
    ("07-subagents.md", "서브에이전트"),
    ("08-skills.md", "스킬"),
    ("09-hooks.md", "훅 (Hooks)"),
    ("10-mcp-plugins.md", "MCP · 플러그인 · 확장"),
    ("11-orchestration.md", "오케스트레이션 & 실전 워크플로"),
    ("12-context-engineering.md", "컨텍스트 엔지니어링"),
    ("13-harness-loop.md", "하네스 & 루프 엔지니어링"),
    ("14-prompt-guide.md", "최신 모델 프롬프트 가이드"),
    ("15-platform.md", "터미널 밖의 Claude Code"),
    ("16-playground.md", "플레이그라운드"),
    ("17-appendix.md", "부록 · 알면 좋은 것들"),
    ("18-references.md", "참고 자료 · GitHub 리소스"),
]

# 인페이지 앵커로 유지할 대상 (그 외 #앵커 링크는 굵은 텍스트로 치환)
ANCHOR_KEEP = {"top"} | {f"ch{i}" for i in range(1, len(CHAPTERS) + 1)}

# 챕터별 확인 퀴즈: 각 문항 (질문, [보기...], 정답 인덱스(0-based), 해설)
QUIZZES = {
    4: [
        ("커스텀 명령어(`.claude/commands/`)는 2026년 현재 무엇으로 통합되었나요?",
         ["훅(Hook)", "스킬(Skill)", "서브에이전트", "MCP 서버"], 1,
         "커스텀 명령어는 스킬로 통합됐습니다. 기존 `.claude/commands/` 파일도 계속 작동합니다."),
        ("스킬·명령에서 `` !`git diff` `` 문법은 무엇을 하나요?",
         ["Claude에게 명령을 설명만 함", "Claude가 보기 전에 셸에서 실행해 출력으로 치환", "커밋을 자동 실행", "파일을 삭제"], 1,
         "동적 컨텍스트 주입 — 명령이 먼저 실행되어 실제 출력이 프롬프트에 인라인됩니다."),
        ("무관한 작업으로 넘어갈 때 컨텍스트를 리셋하는 명령은?",
         ["/compact", "/context", "/clear", "/model"], 2,
         "`/clear`는 컨텍스트를 완전히 리셋합니다. 작업 전환 시 습관적으로 쓰세요."),
    ],
    5: [
        ("CLAUDE.md 파일의 권장 최대 길이는?",
         ["50줄", "200줄", "1000줄", "제한 없음"], 1,
         "200줄 이하가 목표입니다. 길수록 컨텍스트를 더 먹고 준수율이 떨어집니다."),
        ("팀과 버전 관리로 공유할 프로젝트 지침은 어디에 두나요?",
         ["~/.claude/CLAUDE.md", "./CLAUDE.md (또는 ./.claude/CLAUDE.md)", "./CLAUDE.local.md", "관리 정책 위치"], 1,
         "프로젝트 루트의 CLAUDE.md는 커밋되어 팀과 공유됩니다. local은 개인용, ~/.claude는 사용자 전역입니다."),
        ("반드시 특정 시점에 강제로 실행돼야 하는 규칙은 어디에 두는 게 맞나요?",
         ["CLAUDE.md에 IMPORTANT로 강조", "훅(Hook)", "자동 기억", "그냥 대화로 지시"], 1,
         "CLAUDE.md는 조언(컨텍스트)일 뿐입니다. 강제가 필요하면 결정론적인 훅을 쓰세요."),
    ],
    7: [
        ("서브에이전트를 쓰는 가장 핵심적인 이유는?",
         ["더 똑똑한 모델을 쓰려고", "독립 컨텍스트로 메인 대화의 컨텍스트를 보호하려고", "권한 프롬프트를 없애려고", "코드를 더 빨리 쓰려고"], 1,
         "장황한 출력은 서브에이전트 컨텍스트에만 남고 요약만 메인으로 돌아옵니다 — 컨텍스트 보호가 핵심입니다."),
        ("Claude가 어떤 서브에이전트에 자동 위임할지 결정하는 프론트매터 필드는?",
         ["name", "tools", "description", "model"], 2,
         "`description`이 자동 위임의 트리거입니다. \"use proactively\" 같은 표현으로 적극 위임을 유도할 수 있습니다."),
        ("내장 Explore·Plan 에이전트가 속도를 위해 로드하지 않는 것은?",
         ["작업 디렉터리 정보", "CLAUDE.md와 git 상태", "읽기 전용 도구", "시스템 프롬프트"], 1,
         "Explore·Plan은 CLAUDE.md와 git 상태를 건너뛰어 리서치를 가볍고 빠르게 유지합니다."),
    ],
    8: [
        ("스킬 본문(SKILL.md 내용)은 언제 컨텍스트에 로드되나요?",
         ["매 세션 항상", "스킬이 호출(사용)될 때만", "프로젝트를 열 때", "절대 로드 안 됨"], 1,
         "온디맨드 로딩이 스킬의 핵심 장점입니다. 긴 참조 자료도 쓰이기 전엔 컨텍스트 비용이 거의 0입니다."),
        ("Claude가 스킬을 자동으로 호출하지 못하게 하고 사용자만 `/name`으로 실행하게 하려면?",
         ["user-invocable: false", "disable-model-invocation: true", "allowed-tools 비우기", "context: fork"], 1,
         "`disable-model-invocation: true`는 부작용이 있는 워크플로(/deploy 등)에 적합합니다."),
        ("스킬을 격리된 서브에이전트 컨텍스트에서 실행하게 하는 프론트매터는?",
         ["context: fork", "memory: project", "paths", "model: haiku"], 0,
         "`context: fork`를 넣으면 스킬 본문이 서브에이전트의 프롬프트가 되어 격리 실행됩니다."),
    ],
    6: [
        ("자동 기억(Auto memory)에 노트를 쓰는 주체는?",
         ["사용자", "Claude", "팀 관리자", "빌드 시스템"], 1,
         "CLAUDE.md는 당신이 쓰지만, 자동 기억은 Claude가 스스로 유용하다고 판단한 것을 기록합니다."),
        ("매 세션 시작 시 로드되는 자동 기억의 색인 파일은?",
         ["CLAUDE.md", "MEMORY.md (앞 200줄/25KB)", "index.md", "notes.md"], 1,
         "`MEMORY.md`가 색인 역할을 하며 앞 200줄 또는 25KB만 로드됩니다. 주제 파일은 필요 시 읽습니다."),
        ("서브에이전트 기억의 권장 기본 스코프는? (버전 관리로 공유 가능)",
         ["user", "project", "local", "global"], 1,
         "`project` 스코프는 `.claude/agent-memory/`에 저장되어 버전 관리로 팀과 공유됩니다."),
    ],
    11: [
        ("Claude Code의 거의 모든 모범 사례가 수렴하는 단 하나의 제약은?",
         ["API 비용", "컨텍스트 창 관리(찰수록 성능 저하)", "모델 속도", "네트워크 지연"], 1,
         "컨텍스트 창은 가장 중요한 자원입니다. 찰수록 성능이 떨어지므로 /clear·서브에이전트로 관리합니다."),
        ("접근법이 불확실하거나 여러 파일을 건드릴 때 권장되는 워크플로 순서는?",
         ["구현→탐색→계획→커밋", "탐색→계획→구현→커밋", "계획→커밋→구현→탐색", "커밋→구현→계획→탐색"], 1,
         "탐색(플랜 모드)→계획→구현→커밋. 단, 한 문장으로 diff를 설명할 수 있으면 계획을 건너뛰세요."),
        ("같은 이슈로 두 번 넘게 교정했을 때 권장되는 행동은?",
         ["계속 교정한다", "`/clear` 후 배운 것을 반영한 더 나은 프롬프트로 시작", "모델을 바꾼다", "세션을 종료한다"], 1,
         "두 번 교정했다면 컨텍스트가 실패한 시도로 오염된 상태입니다. 깨끗한 세션이 거의 항상 낫습니다."),
    ],
    9: [
        ("훅(Hook)이 CLAUDE.md와 근본적으로 다른 점은?",
         ["더 짧게 쓸 수 있다", "Claude의 판단과 무관하게 결정론적으로 실행된다", "컨텍스트를 안 먹는다", "팀과 공유된다"], 1,
         "CLAUDE.md는 조언이지만 훅은 강제입니다 — 특정 시점에 예외 없이 실행됩니다."),
        ("PreToolUse 훅에서 도구 실행을 '차단'하려면 어떤 종료 코드를 쓰나요?",
         ["exit 0", "exit 1", "exit 2", "exit 127"], 2,
         "exit 2는 동작을 차단하고 stderr를 Claude에게 피드백으로 전달합니다. exit 0은 정상 진행입니다."),
        ("파일 편집 직후 자동으로 포맷터(prettier)를 돌리려면 어느 이벤트를 쓰나요?",
         ["PreToolUse", "PostToolUse (matcher: Edit|Write)", "SessionStart", "Stop"], 1,
         "PostToolUse는 도구 실행 성공 후 발동합니다. Edit|Write 매처로 파일 편집 시에만 실행합니다."),
    ],
    1: [
        ("Claude Code를 사용하려면 어떤 계정이 필요한가요?",
         ["무료 Claude.ai 요금제면 충분", "Pro/Max/Team/Enterprise/Console 중 하나", "GitHub 계정만 있으면 됨", "계정 불필요"], 1,
         "무료 Claude.ai로는 사용할 수 없습니다. Pro/Max/Team/Enterprise/Console 또는 제3자 API 제공자가 필요합니다."),
        ("자동 업데이트를 지원하는 권장 설치 방법은?",
         ["npm install -g", "네이티브 설치 (curl … | bash / irm … | iex)", "소스 빌드", "Homebrew"], 1,
         "네이티브 설치가 가장 간단하고 백그라운드 자동 업데이트됩니다. brew·winget·npm은 수동 업데이트가 필요합니다."),
        ("새 코드베이스에 온보딩하는 가장 효과적인 방법은?",
         ["전체 파일을 한 번에 읽게 시킨다", "시니어 엔지니어에게 하듯 질문을 던진다", "CLAUDE.md부터 작성한다", "테스트부터 돌린다"], 1,
         "\"로깅은 어떻게 동작해?\" 같은 질문을 직접 던지는 것이 가장 효과적인 온보딩입니다."),
    ],
    2: [
        ("권한 모드를 순환 전환하는 단축키는?",
         ["Ctrl+C", "Shift+Tab", "Tab", "Ctrl+R"], 1,
         "Shift+Tab으로 default(화면엔 Manual)→acceptEdits→plan을 순환합니다. auto·bypassPermissions는 조건이 맞을 때만 뒤에 끼어들고, dontAsk는 순환에 나오지 않습니다."),
        ("변경 없이 코드베이스를 이해하고 계획만 세우는 모드는?",
         ["acceptEdits", "plan", "auto", "bypassPermissions"], 1,
         "plan 모드는 읽기 전용 탐색으로, 엉뚱한 문제를 푸는 것을 막아 줍니다."),
        ("실행 중인 Claude를 멈추되 컨텍스트를 보존해 방향을 바꾸는 키는?",
         ["Esc", "Ctrl+D", "q", "Ctrl+Z"], 0,
         "Esc로 중단하면 컨텍스트가 보존되어 바로 방향을 재지정할 수 있습니다. Esc 두 번은 되감기 메뉴."),
    ],
    3: [
        ("복잡한 에이전틱 코딩에 Anthropic이 권장하는 최신 기본 모델은?(2026)",
         ["Fable 5.1", "Opus 5.5", "Sonnet 5", "Haiku 4.5"], 1,
         "복잡한 에이전틱 코딩·엔터프라이즈엔 Opus 5.5(Opus 5 대비 40% 저렴, 장기 자율 실행 최적화), 최고 능력엔 Fable 5.1을 권합니다."),
        ("Claude 5 세대(Opus 5.5·Sonnet 5)의 기본 effort 레벨은?",
         ["low", "medium", "high", "xhigh"], 2,
         "기본은 high입니다(Claude API·Claude Code). 어려운 코딩·에이전틱엔 xhigh로 올리고, 비용·속도엔 low/medium을 적극 씁니다."),
        ("가장 강력한(최고 지능) 널리 출시된 프런티어 모델은?",
         ["Opus 5.5", "Fable 5.1", "Sonnet 5", "Haiku 4.5"], 1,
         "최고 지능 프런티어 티어는 Fable 5.1입니다. 복잡 코딩·에이전틱의 권장 기본은 Opus 5.5."),
    ],
    10: [
        ("원격 HTTP MCP 서버를 추가하는 명령은?",
         ["claude add-server", "claude mcp add --transport http <name> <url>", "claude connect", "npm install mcp"], 1,
         "`claude mcp add --transport http notion https://mcp.notion.com/mcp` 형태로 추가합니다. sse·stdio 전송도 있습니다."),
        ("팀 전체와 공유(.mcp.json 커밋)하려면 어떤 MCP 스코프를 쓰나요?",
         ["local", "project", "user", "global"], 1,
         "`--scope project`는 `.mcp.json`에 저장되어 커밋을 통해 팀과 공유됩니다. local은 나만, user는 내 모든 프로젝트."),
        ("스킬·훅·서브에이전트·MCP를 한 단위로 묶어 배포하는 것은?",
         ["플러그인", "스킬", "훅", "서브에이전트"], 0,
         "플러그인은 여러 확장을 하나의 설치 단위로 묶습니다. `/plugin`으로 마켓플레이스에서 설치합니다."),
    ],
    12: [
        ("컨텍스트 로트(context rot)란 무엇인가요?",
         ["컨텍스트가 암호화되는 것", "토큰이 많아질수록 정보 회상·집중 능력이 떨어지는 현상", "컨텍스트가 사라지는 버그", "모델이 느려지는 것"], 1,
         "LLM은 유한한 어텐션 예산을 가져, 토큰이 늘수록 정확히 기억·집중하기 어려워집니다. 성능은 절벽이 아니라 완만한 하강."),
        ("1M 토큰 컨텍스트 창을 가능한 한 가득 채우면?",
         ["항상 더 좋은 결과", "오히려 컨텍스트 로트로 성능이 완만히 하강할 수 있음", "비용만 늘고 품질 동일", "속도만 빨라짐"], 1,
         "창을 다 채운다고 좋아지지 않습니다. 목표는 결과 확률을 최대화하는 '가장 작은 고신호 토큰 집합'입니다."),
        ("긴 작업에서 컨텍스트를 관리하는 3대 기법이 아닌 것은?",
         ["압축(compaction)", "구조화 노트/에이전트 기억", "서브에이전트 아키텍처", "모델 파인튜닝"], 3,
         "압축·구조화 노트·서브에이전트가 3대 기법입니다. 이 강의의 /compact·자동기억·서브에이전트가 그 구현입니다."),
    ],
    13: [
        ("에이전트 하네스 공식 \"에이전트 = ___ + 하네스\"의 빈칸은?",
         ["프롬프트", "모델", "도구", "컨텍스트"], 1,
         "'에이전트 = 모델 + 하네스.' 원시 모델은 텍스트만 생성하고, 하네스가 감싸야 자율 에이전트가 됩니다."),
        ("네 가지 엔지니어링 계층의 올바른 순서(기초→고급)는?",
         ["컨텍스트→프롬프트→루프→하네스", "프롬프트→컨텍스트→하네스→루프", "하네스→루프→프롬프트→컨텍스트", "루프→하네스→컨텍스트→프롬프트"], 1,
         "프롬프트→컨텍스트→하네스→루프의 누적 스택입니다. 위 계층은 아래 계층의 약점을 물려받습니다."),
        ("사람 개입 없이 자동 반복하는 '무인 루프'에 반드시 필요한 것은?",
         ["더 큰 모델", "검증(센서) — /goal·테스트 훅·검증 서브에이전트", "더 긴 프롬프트", "더 많은 도구"], 1,
         "'무인 루프는 무인으로 실수하는 루프'이기도 합니다. 검증(센서)이 결정적이며, /goal·Stop 훅·검증 에이전트로 게이트를 겁니다."),
    ],
    14: [
        ("최신 모델(Opus 5.5 등)에서, 예전 프롬프트의 '최종 검증 단계를 넣어라' 같은 지시는?",
         ["더 강하게 강조한다", "제거하는 것이 개선이다 — 모델이 스스로 검증하므로", "그대로 둔다", "서브에이전트로 옮긴다"], 1,
         "최신 모델은 시키지 않아도 자기 작업을 검증합니다. 검증 강제 지시는 과잉 검증을 유발해 토큰만 낭비하므로 빼는 게 낫습니다."),
        ("Opus 5.5의 길어진 응답(장황함)을 줄이는 올바른 방법은?",
         ["effort를 낮춘다", "간결하게 하라고 명시적으로 프롬프트한다", "max_tokens를 줄인다", "모델을 바꾼다"], 1,
         "effort는 '얼마나 생각하는지'를 조절할 뿐 응답 길이가 아닙니다. 길이는 명시적 지시로 조절하세요."),
        ("Opus 5.5에서 'think carefully'나 'think step by step' 같은 지시문은?",
         ["반드시 유지한다", "삭제하는 것이 답변 속도와 품질에 더 유리하다", "영어 대신 한국어로 쓴다", "대문자로 쓴다"], 1,
         "Opus 5.5는 적응형 사고가 매 응답 전 스스로 작동하므로 'think carefully'를 지우면 품질 저하 없이 답변이 더 빨리 시작됩니다."),
    ],
    17: [
        ("가장 최근 세션을 이어서 여는 방법은?",
         ["claude --new", "claude --continue", "/reset", "claude --fresh"], 1,
         "`claude --continue`는 최근 세션을, `claude --resume`은 목록에서 골라 재개합니다. `/rename`으로 이름을 붙여 두면 찾기 쉽습니다."),
        ("Claude Code를 라이브러리로 패키징해 자체 인프라에서 에이전트를 만드는 것은?",
         ["Claude API", "Claude Agent SDK", "MCP", "번들 스킬"], 1,
         "Claude Agent SDK는 내장 도구·에이전트 루프·훅·서브에이전트를 코드에서 그대로 씁니다. 헤드리스 `-p`는 CLI 자동화용입니다."),
        ("클라우드/웹 세션에서 개인 스킬을 쓰려면?",
         ["아무것도 안 해도 됨", "저장소 `.claude/skills/`에 커밋(또는 플러그인으로 배포)", "설정에서 켜기", "불가능"], 1,
         "클라우드/웹 세션은 로컬 `~/.claude/skills/`를 읽지 않습니다. 저장소에 커밋하거나 플러그인으로 배포해야 합니다."),
    ],
    15: [
        ("Remote Control과 Claude Code on the web의 가장 큰 차이는?",
         ["요금제", "세션이 도는 곳 — 내 컴퓨터냐 클라우드냐", "쓸 수 있는 모델", "대화 기록 보관 기간"], 1,
         "**Remote Control은 내 컴퓨터에서 세션이 돌고** 폰·웹은 그것을 들여다보는 창이라 로컬 파일·MCP·설정이 그대로 살아 있습니다. 웹/클라우드 세션은 클라우드 VM에서 돌아 로컬 준비가 필요 없는 대신 로컬 환경을 못 씁니다."),
        ("아티팩트로 만들 수 **없는** 것은?",
         ["주석 단 diff 훑어보기 페이지", "데이터 대시보드", "폼 입력을 저장하는 사내 도구", "선택지 비교 페이지"], 2,
         "아티팩트는 **백엔드 없는 자체 완결 페이지 한 장**입니다. 폼 입력 저장·다중 경로·자체 API 호출이 안 됩니다(외부 데이터 경로는 MCP 커넥터뿐). 백엔드가 필요하면 직접 배포하세요."),
        ("Chrome 연동을 쓸 수 없는 환경은?",
         ["macOS", "Windows(네이티브)", "WSL", "Linux"], 2,
         "Chrome·Edge와 Brave·Arc 같은 크로미움 계열에서 동작하지만 **WSL에서는 지원하지 않습니다.** Claude는 여러분의 브라우저 로그인 상태를 그대로 쓰고, 로그인 화면·CAPTCHA를 만나면 멈추고 사람에게 넘깁니다."),
    ],
    # 16장(놀이터)은 위젯 6종을 직접 만져 본 뒤 푸는 자리다. 그래서 문항도 "읽으면 아는 것"이
    # 아니라 위젯을 돌려 보면 손에 남는 것으로 골랐다 — 위젯이 이미 가르친 사실만 묻는다.
    16: [
        ("권한 규칙에서 `deny`에 `Bash(aws *)`, `allow`에 `Bash(aws s3 ls)`를 같이 적으면 `aws s3 ls`는?",
         ["allow가 더 구체적이라 자동 승인", "차단됨", "매번 물어봄", "설정 오류로 무시됨"], 1,
         "평가는 `deny`→`ask`→`allow` 순이고 **먼저 맞는 것이 이깁니다**. 구체성은 순서를 바꾸지 않으므로 넓은 deny에는 예외를 뚫을 수 없습니다 — 막을 것만 좁게 적으세요."),
        ("`Bash(ls *)`와 `Bash(ls*)`의 차이는?",
         ["같은 규칙이다", "앞은 `lsof`에 안 맞고 뒤는 맞는다", "앞은 하위 디렉터리까지 본다", "뒤는 문법 오류다"], 1,
         "끝에 붙은 ` *`(공백+별표)는 **단어 경계**를 요구합니다. `Bash(ls *)`는 `ls -la`에만 맞고 `lsof`에는 안 맞지만, 공백 없는 `Bash(ls*)`는 둘 다 맞습니다."),
        ("프롬프트 캐시가 적중(hit)했을 때 입력 토큰 요금은 기본가의 몇 배인가요?",
         ["0.1배", "0.5배", "1배(동일)", "1.25배"], 0,
         "캐시 읽기는 기본 입력가의 **0.1배**입니다(5분 캐시 쓰기 1.25배, 1시간 2배). 그래서 5분 캐시는 한 번만 재사용해도 이득입니다. 계산기 위젯의 캐시 슬라이더가 이 배수로 계산합니다."),
        ("컨텍스트 예산에서 서브에이전트로 작업을 격리하면 무엇이 줄어드나요?",
         ["시스템 프롬프트", "CLAUDE.md", "도구 출력이 메인 컨텍스트에 쌓이는 양", "모델의 컨텍스트 창 크기"], 2,
         "서브에이전트는 **자기 컨텍스트에서 일하고 요약만 돌려줍니다.** 그래서 탐색처럼 출력이 큰 작업을 격리하면 메인 컨텍스트에 쌓이는 도구 출력이 크게 줄어듭니다."),
    ],
}


def build_quiz(idx):
    items = QUIZZES.get(idx)
    if not items:
        return ""
    qs = []
    for n, (q, opts, ans, expl) in enumerate(items, start=1):
        # 질문·해설은 인라인 코드(`...`)를 <code>로 변환
        q_html = md_inline(q)
        expl_html = md_inline(expl)
        opt_html = "".join(
            f'<button class="quiz-opt" type="button">'
            f'<span class="quiz-mark"></span>{md_inline(o)}</button>'
            for o in opts
        )
        qs.append(
            f'<div class="quiz-q" data-answer="{ans}" data-qid="q{idx}-{n}">'
            f'<p class="quiz-question"><span class="quiz-n">Q{n}.</span> {q_html}</p>'
            f'<div class="quiz-opts">{opt_html}</div>'
            f'<div class="quiz-explain"><b>해설</b> · {expl_html}</div>'
            f'</div>'
        )
    return (
        '<div class="quiz">'
        '<div class="quiz-head">확인 퀴즈'
        '<button class="quiz-retry" type="button" hidden>다시 풀기</button></div>'
        + "".join(qs)
        + '</div>'
    )


def md_inline(text):
    """아주 얕은 인라인 마크다운: `code` 와 **bold** 만 처리 후 이스케이프."""
    # 먼저 이스케이프한 뒤 토큰 복원
    esc = html.escape(text)
    esc = re.sub(r"`([^`]+)`", r"<code>\1</code>", esc)
    esc = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", esc)
    return esc


def slugify(value, sep="-"):
    value = re.sub(r"[^\w\s가-힣-]", "", value, flags=re.UNICODE).strip().lower()
    return re.sub(r"[\s]+", sep, value)


def extract_mermaid(md_text):
    """```mermaid 블록을 플레이스홀더로 치환하고 원문 목록 반환."""
    blocks = []

    def repl(m):
        blocks.append(m.group(1))
        return f"\n\nMERMAIDPLACEHOLDER{len(blocks) - 1}ENDPLACEHOLDER\n\n"

    md_text = re.sub(r"```mermaid\n(.*?)```", repl, md_text, flags=re.DOTALL)
    return md_text, blocks


def reinsert_mermaid(html_text, blocks):
    def repl(m):
        raw = blocks[int(m.group(1))]
        return f'<pre class="mermaid">{html.escape(raw)}</pre>'

    return re.sub(
        r"<p>MERMAIDPLACEHOLDER(\d+)ENDPLACEHOLDER</p>", repl, html_text
    )


def rewrite_links(md_text):
    """인페이지 #앵커 링크 정리.

    - #ch1..#chN(ANCHOR_KEEP), #top 은 실제 챕터 링크로 유지
    - 그 외 #앵커(외부 개념·미존재 heading)는 죽은 링크가 되므로 **굵은 텍스트**로 치환
    """
    def repl(m):
        text, target = m.group(1), m.group(2)
        if target in ANCHOR_KEEP:
            return m.group(0)
        return f"**{text}**"

    # [텍스트](#앵커) 형태만 대상 (http 등 외부 링크는 그대로 둠)
    return re.sub(r"\[([^\]]+)\]\(#([^)]*)\)", repl, md_text)


def prefix_ids(chapter_html, toc_tokens, prefix):
    """헤딩 id 및 페이지내 앵커에 챕터 prefix를 붙여 충돌 방지."""
    # id="x" -> id="prefix-x"
    chapter_html = re.sub(
        r'id="([^"]+)"', lambda m: f'id="{prefix}-{m.group(1)}"', chapter_html
    )
    # href="#x": 챕터 앵커(#chN)·#top 은 그대로, 나머지 헤딩 앵커만 prefix
    def href_repl(m):
        target = m.group(1)
        if target == "top" or re.fullmatch(r"ch\d+", target):
            return m.group(0)
        return f'href="#{prefix}-{target}"'

    chapter_html = re.sub(r'href="#([^"]+)"', href_repl, chapter_html)
    return chapter_html


def walk_toc(tokens, prefix):
    """toc_tokens -> 사이드바 h2 항목 리스트."""
    items = []
    for t in tokens:
        if t["level"] == 2:
            items.append((f"{prefix}-{t['id']}", t["name"]))
    return items


def build():
    chapters_html = []
    sidebar = []

    for i, (fn, title) in enumerate(CHAPTERS, start=1):
        path = os.path.join(SRC, fn)
        with open(path, encoding="utf-8") as f:
            raw = f.read()

        raw = rewrite_links(raw)
        raw, mermaid_blocks = extract_mermaid(raw)

        md = markdown.Markdown(
            extensions=["fenced_code", "tables", "toc", "attr_list"],
            extension_configs={"toc": {"slugify": slugify, "permalink": False}},
        )
        body = md.convert(raw)
        prefix = f"c{i}"
        body = prefix_ids(body, md.toc_tokens, prefix)
        body = reinsert_mermaid(body, mermaid_blocks)

        chapters_html.append(
            f'<section class="chapter" id="ch{i}">'
            f'<div class="ch-badge">CHAPTER {i:02d}</div>'
            f'<h1 class="ch-title">{html.escape(title)}</h1>'
            f'{body}{build_quiz(i)}</section>'
        )

        subitems = walk_toc(md.toc_tokens, prefix)
        sub_html = "".join(
            f'<a class="toc-sub" href="#{sid}">{html.escape(name)}</a>'
            for sid, name in subitems
        )
        caret = '<span class="toc-caret" aria-hidden="true">›</span>' if sub_html else ''
        sidebar.append(
            f'<div class="toc-group{" has-subs" if sub_html else ""}">'
            f'<a class="toc-ch" href="#ch{i}"><span class="toc-num">{i:02d}</span>'
            f'<span class="toc-label">{html.escape(title)}</span>{caret}</a>'
            f'<button class="toc-bm" type="button" data-bm="ch{i}" aria-pressed="false" '
            f'aria-label="{html.escape(title)} 북마크" title="챕터 북마크">☆</button>'
            f'<div class="toc-subs"><div class="toc-subs-inner">{sub_html}</div></div>'
            f'</div>'
        )

    page = (TEMPLATE
            .replace("{{SIDEBAR}}", "\n".join(sidebar))
            .replace("{{CONTENT}}", "\n".join(chapters_html))
            .replace("{{JSONLD}}", build_jsonld()))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"Wrote {OUT} ({len(page.encode('utf-8'))} bytes, {len(CHAPTERS)} chapters)")
    write_seo_files()


def build_jsonld():
    """검색엔진용 구조화 데이터. 단일 페이지라 챕터는 hasPart 로만 노출한다
    (존재하지 않는 URL 을 만들어 내지 않는다)."""
    data = {
        "@context": "https://schema.org",
        "@type": "Course",
        "name": SITE_NAME,
        "description": "설치부터 컨텍스트 엔지니어링·하네스까지 — Claude Code 한국어 종합 실전 강의.",
        "url": SITE_URL + "/",
        "inLanguage": "ko",
        "isAccessibleForFree": True,
        "learningResourceType": "Course",
        "teaches": [t for _, t in CHAPTERS],
        "provider": {"@type": "Organization", "name": AUTHOR, "url": SITE_URL + "/"},
        "author": {"@type": "Organization", "name": AUTHOR},
        "license": "https://creativecommons.org/licenses/by-nc-nd/4.0/",
        "hasCourseInstance": {
            "@type": "CourseInstance",
            "courseMode": "online",
            "courseWorkload": "PT6H",
        },
        "hasPart": [
            {
                "@type": "LearningResource",
                "position": i,
                "name": title,
                "url": f"{SITE_URL}/#ch{i}",
            }
            for i, (_, title) in enumerate(CHAPTERS, start=1)
        ],
    }
    return json.dumps(data, ensure_ascii=False, indent=2)


def write_seo_files():
    today = datetime.date.today().isoformat()
    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        "  <url>\n"
        f"    <loc>{SITE_URL}/</loc>\n"
        f"    <lastmod>{today}</lastmod>\n"
        "    <changefreq>weekly</changefreq>\n"
        "    <priority>1.0</priority>\n"
        "  </url>\n"
        "</urlset>\n"
    )
    robots = (
        "User-agent: *\n"
        "Allow: /\n"
        "\n"
        f"Sitemap: {SITE_URL}/sitemap.xml\n"
    )
    for name, text in (("sitemap.xml", sitemap), ("robots.txt", robots)):
        with open(os.path.join(HERE, name), "w", encoding="utf-8") as f:
            f.write(text)
    print(f"Wrote sitemap.xml, robots.txt (lastmod {today})")


TEMPLATE = r"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Claude Code 마스터 클래스 · 한국어 종합 실전 강의</title>
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/manifest.webmanifest">
<meta name="theme-color" content="#0e0f13">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="Claude Code">
<link rel="canonical" href="https://claude-code-tutorial-ko.vercel.app/">
<script type="application/ld+json">
{{JSONLD}}
</script>
<meta name="description" content="Claude Code 한국어 종합 실전 강의 — 설치·권한·모델·명령어·CLAUDE.md·자동 기억·서브에이전트·스킬·훅·MCP·오케스트레이션.">
<!-- Open Graph / 소셜 미리보기 -->
<meta property="og:type" content="website">
<meta property="og:site_name" content="Claude Code 마스터 클래스">
<meta property="og:url" content="https://claude-code-tutorial-ko.vercel.app/">
<meta property="og:title" content="Claude Code 마스터 클래스">
<meta property="og:description" content="설치부터 루프 엔지니어링까지 — Claude Code 한국어 종합 실전 강의. 18챕터, 각 챕터 확인 퀴즈 포함.">
<meta property="og:image" content="https://claude-code-tutorial-ko.vercel.app/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:type" content="image/png">
<meta property="og:image:alt" content="Claude Code 마스터 클래스 — 한국어 종합 실전 강의">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="Claude Code 마스터 클래스">
<meta name="twitter:description" content="설치부터 루프 엔지니어링까지 — Claude Code 한국어 종합 실전 강의. 18챕터, 퀴즈 포함.">
<meta name="twitter:image" content="https://claude-code-tutorial-ko.vercel.app/og.png">
<link rel="preconnect" href="https://cdn.jsdelivr.net">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/highlightjs/cdn-release@11.9.0/build/styles/github-dark.min.css" id="hljs-theme">
<script>
/* FOUC 방지: 저장값 → 없으면 OS 설정(prefers-color-scheme)으로 초기 테마 결정 */
(function(){
  var t;
  try{ t = localStorage.getItem('cc-theme'); }catch(e){}
  if(!t) t = (window.matchMedia && matchMedia('(prefers-color-scheme: light)').matches) ? 'light' : 'dark';
  document.documentElement.setAttribute('data-theme', t);
  var l = document.getElementById('hljs-theme');
  if(l && t==='light') l.href='https://cdn.jsdelivr.net/gh/highlightjs/cdn-release@11.9.0/build/styles/github.min.css';
})();
</script>
<style>
:root{
  --bg:#0e0f13; --panel:#15171d; --panel2:#1b1e26; --ink:#e7e3da; --ink-dim:#a7a396;
  --line:#2a2d38; --accent:#e07a4b; --accent2:#c9a86a; --code-bg:#1a1d24;
  --sidebar-w:300px; --max:820px;
}
:root[data-theme="light"]{
  --bg:#f4f1ea; --panel:#fbf9f4; --panel2:#efe9dd; --ink:#26241f; --ink-dim:#6b6656;
  --line:#ded7c7; --accent:#c25a2c; --accent2:#a8813a; --code-bg:#f0ebe0;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Apple SD Gothic Neo","Noto Sans KR",sans-serif;
  line-height:1.75;font-size:16.5px;-webkit-font-smoothing:antialiased;overflow-x:hidden}
.content{overflow-wrap:break-word}
.content :not(pre)>code,.quiz-opt code,.quiz-explain code{overflow-wrap:anywhere;word-break:break-word}
.quiz-question,.quiz-opt,.quiz-explain{overflow-wrap:anywhere}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline}
code,pre,.mono{font-family:"SF Mono",ui-monospace,"JetBrains Mono","D2Coding",Menlo,Consolas,monospace}

/* layout */
.layout{display:flex;min-height:100vh}
.sidebar{width:var(--sidebar-w);flex:0 0 var(--sidebar-w);position:sticky;top:0;height:100vh;
  overflow-y:auto;background:var(--panel);border-right:1px solid var(--line);padding:22px 16px 60px}
.brand{display:flex;align-items:center;gap:10px;padding:8px 10px 18px;border-bottom:1px solid var(--line);margin-bottom:14px}
.brand .dot{width:11px;height:11px;border-radius:50%;background:var(--accent);box-shadow:0 0 0 3px color-mix(in srgb,var(--accent) 25%,transparent)}
.brand b{font-size:14.5px;letter-spacing:.2px}
.brand small{display:block;color:var(--ink-dim);font-size:11.5px;font-weight:400;margin-top:2px}
.toc-group{position:relative;margin-bottom:2px}
.toc-group .toc-ch{padding-right:36px}
.toc-bm,.bm-filter{background:transparent;color:var(--ink-dim);border:0;border-radius:7px;cursor:pointer}
.toc-bm{position:absolute;right:2px;top:3px;width:32px;height:32px;padding:0;font-size:18px}
.toc-bm:hover,.toc-bm.on,.bm-filter:hover,.bm-filter[aria-pressed=true]{background:var(--panel2);color:var(--accent)}
.toc-bm:focus-visible,.bm-filter:focus-visible{outline:2px solid var(--accent)}
.bm-bar{margin:0 6px 8px}
.bm-filter{padding:6px;font-size:13px}
.bm-empty{margin:8px 12px;font-size:13px}
.bm-only .toc-group:not(.bm){display:none}
.toc-ch{display:flex;align-items:center;gap:10px;padding:8px 10px;border-radius:9px;color:var(--ink);font-weight:600;font-size:14px;cursor:pointer}
.toc-ch:hover{background:var(--panel2);text-decoration:none}
.toc-ch.active{background:color-mix(in srgb,var(--accent) 16%,transparent);color:var(--accent)}
.toc-num{font-family:"SF Mono",monospace;font-size:11px;color:var(--accent2);min-width:20px}
.toc-ch.active .toc-num{color:var(--accent)}
.toc-label{flex:1;min-width:0}
.toc-caret{color:var(--ink-dim);font-size:17px;line-height:1;transition:transform .2s ease;transform:rotate(0deg);flex:none}
.toc-ch:hover .toc-caret{color:var(--ink)}
.toc-group.open .toc-caret{transform:rotate(90deg);color:var(--accent)}
.toc-subs{display:grid;grid-template-rows:0fr;transition:grid-template-rows .22s ease}
.toc-subs>*{overflow:hidden}
.toc-group.open .toc-subs{grid-template-rows:1fr}
@keyframes tocIn{from{opacity:0}to{opacity:1}}
.toc-sub{display:block;padding:5px 10px 5px 40px;color:var(--ink-dim);font-size:12.8px;border-radius:7px}
.toc-sub:hover{color:var(--ink);text-decoration:none}
.toc-sub.active{color:var(--accent);background:color-mix(in srgb,var(--accent) 10%,transparent)}

/* content */
.main{flex:1;min-width:0;display:flex;justify-content:center;padding:0 32px}
.content{width:100%;max-width:var(--max);padding:56px 0 120px}
#top{margin-bottom:40px}
.hero{background:linear-gradient(135deg,color-mix(in srgb,var(--accent) 14%,var(--panel)),var(--panel));
  border:1px solid var(--line);border-radius:18px;padding:34px 32px}
.hero .kicker{font-family:"SF Mono",monospace;font-size:12px;color:var(--accent2);letter-spacing:1.5px;text-transform:uppercase}
.hero h1{font-size:31px;line-height:1.25;margin:10px 0 12px}
.hero p{color:var(--ink-dim);margin:0 0 6px}
.hero .toc-pills{display:flex;flex-wrap:wrap;gap:7px;margin-top:18px}
.hero .toc-pills span{font-size:12.5px;font-family:"SF Mono",monospace;background:var(--code-bg);
  border:1px solid var(--line);padding:4px 10px;border-radius:20px;color:var(--ink-dim)}

.chapter{padding-top:40px;margin-top:20px;scroll-margin-top:72px}
.chapter+.chapter{border-top:1px solid var(--line)}
/* 화면에서만: 뷰포트 밖 챕터는 렌더링을 건너뛴다(초기 레이아웃 비용 대부분이 여기서 나온다).
   contain-intrinsic-size 의 auto 키워드가 "한 번 렌더한 실제 높이"를 기억하므로,
   아래 폴백 값은 첫 렌더 전 추정치로만 쓰인다. 챕터별 실측값은 tools/prerender.mjs 가
   #cv-sizes 스타일로 덮어쓴다 — 추정 오차가 크면 smooth scroll 이 목표를 빗나간다. */
@media screen{
  .chapter{content-visibility:auto;contain-intrinsic-size:auto 5000px}
}
/* 인쇄는 전부 펼쳐야 한다 — 건너뛴 챕터가 빈 페이지로 나가면 안 된다 */
@media print{
  .chapter{content-visibility:visible;contain-intrinsic-size:none}
}
.ch-badge{font-family:"SF Mono",monospace;font-size:12px;color:var(--accent);letter-spacing:2px}
.ch-title{font-size:27px;margin:6px 0 22px;line-height:1.3}
.content h2{font-size:21px;margin:38px 0 14px;padding-bottom:8px;border-bottom:1px solid var(--line);scroll-margin-top:72px}
.content h3{font-size:17.5px;margin:26px 0 10px;color:var(--ink);scroll-margin-top:72px}
.content h4{font-size:15.5px;margin:20px 0 8px;color:var(--accent2)}
.content p{margin:12px 0}
.content ul,.content ol{padding-left:24px;margin:12px 0}
.content li{margin:6px 0}
.content strong{color:var(--ink);font-weight:700}
.content blockquote{margin:16px 0;padding:10px 18px;border-left:3px solid var(--accent);
  background:var(--panel);border-radius:0 10px 10px 0;color:var(--ink-dim)}
.content hr{border:0;border-top:1px solid var(--line);margin:30px 0}
.content img{max-width:100%;border-radius:10px}

/* code */
.content :not(pre)>code{background:var(--code-bg);border:1px solid var(--line);
  padding:1.5px 6px;border-radius:6px;font-size:.87em;color:var(--accent2)}
.content pre{background:var(--code-bg);border:1px solid var(--line);border-radius:12px;
  padding:16px 18px;overflow-x:auto;margin:16px 0;font-size:13.5px;line-height:1.6}
.content pre code{background:none;border:0;padding:0;color:var(--ink)}
pre.mermaid{background:var(--panel);border:1px solid var(--line);border-radius:12px;
  padding:20px;text-align:center;overflow-x:auto}
/* 빌드 시점에 미리 렌더된 도표 (tools/prerender.mjs) — 테마별 두 벌을 넣고 CSS로 전환 */
.mmd{background:var(--panel);border:1px solid var(--line);border-radius:12px;
  padding:20px;text-align:center;overflow-x:auto;margin:16px 0}
figure.mmd{margin-left:0;margin-right:0}
.mmd svg{max-width:100%;height:auto;display:block;margin:0 auto}
:root[data-theme="dark"] .mmd-light{display:none}
:root[data-theme="light"] .mmd-dark{display:none}

/* tables */
.content table{border-collapse:collapse;width:100%;margin:16px 0;font-size:14px;display:block;overflow-x:auto}
.content th,.content td{border:1px solid var(--line);padding:9px 12px;text-align:left}
.content th{background:var(--panel2);font-weight:600}

/* quiz */
.quiz{margin:40px 0 8px;padding:22px 22px 8px;border:1px solid var(--line);border-radius:16px;
  background:linear-gradient(180deg,color-mix(in srgb,var(--accent2) 8%,var(--panel)),var(--panel))}
.quiz-head{display:flex;align-items:center;gap:8px;font-weight:700;font-size:15px;margin-bottom:4px;color:var(--accent2)}
.quiz-retry{margin-left:auto;font:inherit;font-size:12px;font-weight:600;cursor:pointer;
  background:var(--panel2);border:1px solid var(--line);color:var(--ink-dim);border-radius:8px;padding:4px 11px}
.quiz-retry:hover{border-color:var(--accent);color:var(--accent)}
.quiz-retry[hidden]{display:none}
.quiz-head::before{content:"✏️";font-size:16px}
.quiz-q{padding:16px 0;border-top:1px solid var(--line)}
.quiz-q:first-of-type{border-top:0}
.quiz-question{margin:0 0 12px;font-weight:600;line-height:1.6}
.quiz-n{color:var(--accent);font-family:"SF Mono",monospace;margin-right:4px}
.quiz-opts{display:flex;flex-direction:column;gap:8px}
.quiz-opt{display:flex;align-items:center;gap:10px;width:100%;text-align:left;cursor:pointer;
  background:var(--panel2);border:1px solid var(--line);color:var(--ink);
  padding:11px 14px;border-radius:10px;font:inherit;font-size:14.5px;transition:.15s}
.quiz-opt:hover{border-color:var(--accent);background:color-mix(in srgb,var(--accent) 8%,var(--panel2))}
.quiz-opt code{background:color-mix(in srgb,var(--ink) 8%,transparent);padding:1px 5px;border-radius:5px;font-size:.9em}
.quiz-mark{flex:0 0 18px;width:18px;height:18px;border:2px solid var(--line);border-radius:50%;display:inline-block}
.quiz-q.answered .quiz-opt{cursor:default}
.quiz-q.answered .quiz-opt:hover{border-color:var(--line);background:var(--panel2)}
.quiz-opt.correct{border-color:#3aa76d;background:color-mix(in srgb,#3aa76d 16%,var(--panel2))}
.quiz-opt.correct .quiz-mark{border-color:#3aa76d;background:#3aa76d;position:relative}
.quiz-opt.correct .quiz-mark::after{content:"✓";position:absolute;inset:0;color:#fff;font-size:12px;line-height:15px;text-align:center;font-weight:700}
.quiz-opt.wrong{border-color:#d05a4e;background:color-mix(in srgb,#d05a4e 14%,var(--panel2))}
.quiz-opt.wrong .quiz-mark{border-color:#d05a4e;background:#d05a4e;position:relative}
.quiz-opt.wrong .quiz-mark::after{content:"✕";position:absolute;inset:0;color:#fff;font-size:11px;line-height:15px;text-align:center;font-weight:700}
.quiz-explain{display:none;margin-top:12px;padding:11px 14px;border-radius:10px;font-size:14px;line-height:1.65;
  background:var(--code-bg);border:1px solid var(--line);color:var(--ink-dim)}
.quiz-explain b{color:var(--accent2)}
.quiz-q.answered .quiz-explain{display:block}
.quiz-retry-single{margin-top:10px;display:inline-flex;align-items:center;gap:6px;font:inherit;font-size:12.5px;font-weight:600;cursor:pointer;
  background:var(--panel2);border:1px solid #d05a4e;color:#d05a4e;border-radius:7px;padding:5px 12px;transition:.15s}
.quiz-retry-single:hover{background:color-mix(in srgb,#d05a4e 15%,var(--panel2));border-color:var(--accent);color:var(--accent)}
.quiz-q.review-target{outline:2px solid var(--accent);outline-offset:4px;border-radius:8px;animation:pulseReview 1.5s ease-in-out infinite alternate}
@keyframes pulseReview{from{outline-color:var(--accent)}to{outline-color:transparent}}
.cert-btn.review{border-color:#e07a4b;color:#e07a4b}
.cert-btn.review:hover{background:color-mix(in srgb,#e07a4b 15%,var(--panel2))}
.cert-badge-perfect{display:inline-block;padding:2px 7px;border-radius:6px;background:color-mix(in srgb,#3aa76d 22%,transparent);color:#3aa76d;font-weight:700;font-size:12.5px;margin-left:6px}


/* footer */
.site-footer{margin-top:56px;padding:28px 24px 8px;border-top:1px solid var(--line);
  display:flex;flex-direction:column;align-items:center;gap:16px;text-align:center}
.site-footer .credit{font-size:14px;color:var(--ink-dim);letter-spacing:.3px}
.site-footer .credit b{color:var(--accent2);font-family:"SF Mono",ui-monospace,Menlo,monospace;font-weight:700}
.site-footer .foot-links{display:flex;flex-wrap:wrap;gap:12px;justify-content:center}
.site-footer .foot-links a{display:inline-flex;align-items:center;gap:6px;font-size:14px;font-weight:600;
  color:var(--ink);text-decoration:none;background:var(--panel2);border:1px solid var(--line);
  padding:10px 16px;border-radius:11px;transition:.15s}
.site-footer .foot-links a:hover{border-color:var(--accent);color:var(--accent);
  background:color-mix(in srgb,var(--accent) 9%,var(--panel2))}

/* 코드 복사 버튼 */
.content pre{position:relative}
.copy-btn{position:absolute;top:8px;right:8px;font:inherit;font-size:11.5px;cursor:pointer;
  background:var(--panel);color:var(--ink-dim);border:1px solid var(--line);border-radius:7px;
  padding:4px 9px;opacity:0;transition:.15s;z-index:2}
.content pre:hover .copy-btn,.copy-btn:focus{opacity:1}
.copy-btn:hover{color:var(--accent);border-color:var(--accent)}
.copy-btn.done{color:#3aa76d;border-color:#3aa76d;opacity:1}
pre.mermaid .copy-btn{display:none}

/* 사이드바 검색·진도 */
.search-trigger{display:flex;align-items:center;gap:9px;margin:0 10px 12px;padding:9px 12px;
  background:var(--panel2);border:1px solid var(--line);border-radius:10px;color:var(--ink-dim);
  font:inherit;font-size:13px;cursor:pointer;width:calc(100% - 20px)}
.search-trigger:hover{border-color:var(--accent);color:var(--ink)}
.search-trigger kbd{margin-left:auto;font-family:"SF Mono",monospace;font-size:10.5px;
  background:var(--bg);border:1px solid var(--line);border-radius:4px;padding:1px 6px}
.read-progress{margin:0 12px 14px;font-size:11.5px;color:var(--ink-dim);display:flex;flex-direction:column;gap:5px}
.read-progress .rp-top{display:flex;align-items:center;gap:8px}
.rp-reset{margin-left:auto;font:inherit;font-size:10.5px;cursor:pointer;background:transparent;
  border:1px solid var(--line);color:var(--ink-dim);border-radius:6px;padding:2px 7px;white-space:nowrap}
.rp-reset:hover{border-color:var(--accent);color:var(--accent)}
.read-progress .rbar{height:5px;border-radius:3px;background:var(--panel2);overflow:hidden}
.read-progress .rbar i{display:block;height:100%;width:0;transition:width .5s ease;
  background:linear-gradient(90deg,var(--accent),var(--accent2))}
.toc-ch.done .toc-label::after{content:"✓";color:#3aa76d;font-size:12px;font-weight:700;margin-left:7px}

/* 검색 모달 */
.search-backdrop{position:fixed;inset:0;background:rgba(0,0,0,.55);z-index:60;display:none;
  align-items:flex-start;justify-content:center;padding-top:11vh}
.search-backdrop.open{display:flex}
.search-box{width:min(560px,92vw);background:var(--panel);border:1px solid var(--line);border-radius:14px;
  overflow:hidden;box-shadow:0 24px 60px rgba(0,0,0,.5)}
.search-box input{width:100%;box-sizing:border-box;padding:16px 18px;font:inherit;font-size:16px;
  background:transparent;border:0;border-bottom:1px solid var(--line);color:var(--ink);outline:none}
.search-results{max-height:52vh;overflow-y:auto}
.search-results a{display:flex;gap:11px;align-items:baseline;padding:11px 18px;color:var(--ink);
  text-decoration:none;font-size:14.5px;border-bottom:1px solid var(--line)}
.search-results a:last-child{border-bottom:0}
.search-results a.sel,.search-results a:hover{background:color-mix(in srgb,var(--accent) 13%,var(--panel))}
.search-results .r-num{font-family:"SF Mono",monospace;font-size:11px;color:var(--accent2);min-width:30px}
.search-results .r-sub{color:var(--ink-dim);font-size:12px;margin-left:6px}
.search-results a>span:nth-child(2){min-width:0;flex:1}
.search-results .r-title{overflow-wrap:anywhere}
.search-results .r-snip{display:block;color:var(--ink-dim);font-size:12.5px;line-height:1.55;margin-top:3px;
  overflow-wrap:anywhere;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.search-results mark{background:color-mix(in srgb,var(--accent) 34%,transparent);color:var(--ink);
  border-radius:3px;padding:0 2px}
.search-count{padding:7px 18px;font-size:11px;color:var(--ink-dim);border-bottom:1px solid var(--line)}
/* 검색 결과로 이동했을 때 잠깐 강조 */
@keyframes hitflash{0%,60%{background:color-mix(in srgb,var(--accent) 20%,transparent)}100%{background:transparent}}
.hit-flash{animation:hitflash 1.5s ease-out;border-radius:6px}
.search-empty{padding:22px;text-align:center;color:var(--ink-dim);font-size:14px}
.search-hint{padding:9px 18px;font-size:11px;color:var(--ink-dim);border-top:1px solid var(--line);display:flex;gap:16px}
.search-hint kbd{font-family:"SF Mono",monospace;background:var(--panel2);border:1px solid var(--line);border-radius:4px;padding:1px 5px;margin-right:2px}

/* 퀴즈 점수 칩 */
#quizStat{position:fixed;bottom:18px;right:18px;z-index:45;font-size:13px;font-weight:600;
  background:var(--panel);border:1px solid var(--line);color:var(--ink);border-radius:22px;
  padding:9px 16px;cursor:pointer;box-shadow:0 6px 20px rgba(0,0,0,.32);display:none;gap:7px}
#quizStat:hover{border-color:var(--accent);color:var(--accent)}

/* 수료증 */
.cert-form{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:6px}
.cert-form input{flex:1;min-width:180px;padding:11px 14px;font:inherit;font-size:15px;background:var(--code-bg);
  border:1px solid var(--line);border-radius:10px;color:var(--ink);outline:none}
.cert-form input:focus{border-color:var(--accent)}
.cert-btn{padding:11px 18px;font:inherit;font-weight:700;font-size:14px;cursor:pointer;border-radius:10px;
  background:var(--accent);color:#0e0f13;border:0}
.cert-btn.ghost{background:var(--panel2);color:var(--ink);border:1px solid var(--line);display:none}
.cert-btn:hover{filter:brightness(1.06)}
#certCanvas{max-width:100%;height:auto;margin-top:16px;border:1px solid var(--line);border-radius:12px;display:none}
.cert-stat{margin-top:10px;font-size:13px;color:var(--ink-dim)}
.cert-stat b{color:var(--accent2)}
.cert-note{display:none;margin-top:12px;padding:11px 14px;font-size:13px;line-height:1.6;color:var(--ink-dim);
  background:var(--code-bg);border:1px solid var(--line);border-left:3px solid var(--accent);border-radius:9px}
.cert-note b{color:var(--ink)}

/* 플레이그라운드 — 터미널 */
.pg-terminal{background:#0b0c10;border:1px solid var(--line);border-radius:12px;overflow:hidden;font-family:"SF Mono",ui-monospace,Menlo,monospace}
.pg-bar{display:flex;align-items:center;padding:9px 13px;background:var(--panel2);border-bottom:1px solid var(--line)}
.pg-bar i{width:11px;height:11px;border-radius:50%;margin-right:7px;display:inline-block}
.pg-bar i:nth-child(1){background:#e0574e}.pg-bar i:nth-child(2){background:#c9a86a}.pg-bar i:nth-child(3){background:#3aa76d}
.pg-bar span{margin-left:6px;font-size:12px;color:var(--ink-dim)}
/* 미션 바 — 터미널 내부는 테마와 무관하게 항상 어둡다. 그래서 변수가 아닌 고정색을 쓴다 */
.pg-mission{display:flex;align-items:center;gap:9px;flex-wrap:wrap;padding:10px 14px;
  background:#12131a;border-bottom:1px solid #24262f;font-size:13px;color:#cfcabb}
.pg-mission .n{font-size:11.5px;color:#d9b775;border:1px solid #3a3d49;border-radius:20px;padding:3px 9px;white-space:nowrap}
.pg-mission .t{flex:1;min-width:170px;line-height:1.5}
.pg-mission .t b{color:#f2efe8;font-weight:600}
.pg-mission button{font:inherit;font-size:11.5px;cursor:pointer;background:transparent;
  border:1px solid #3a3d49;color:#a7a396;border-radius:7px;padding:4px 10px}
.pg-mission button:hover{border-color:#e07a4b;color:#e07a4b}
.pg-mission.clear .n{color:#4cc189;border-color:#4cc189}
.pg-out{padding:14px 16px;height:280px;overflow-y:auto;font-size:13.5px;line-height:1.7;color:#f2efe8}
.pg-out .u{color:#e07a4b}.pg-out .sys{color:#a7a396}.pg-out .ok{color:#4cc189}.pg-out .err{color:#f07a6f}.pg-out .k{color:#d9b775}
.pg-out .dim{color:#78756c;font-size:12.5px}
.pg-inline{display:flex;align-items:center;gap:9px;padding:11px 16px;border-top:1px solid var(--line);background:#0e0f13}
.pg-inline .p{color:#e07a4b;font-weight:700}
.pg-inline input{flex:1;background:transparent;border:0;outline:none;color:#fff;font:inherit;font-size:14px;caret-color:#e07a4b}
.pg-inline input::placeholder{color:#6f6c63}
.pg-chips{display:flex;flex-wrap:wrap;gap:7px;margin-top:10px}
.pg-chips button{font-family:"SF Mono",monospace;font-size:12px;cursor:pointer;background:var(--panel2);border:1px solid var(--line);color:var(--ink-dim);border-radius:20px;padding:5px 12px}
.pg-chips button:hover{border-color:var(--accent);color:var(--accent)}
.pg-tip{margin-top:9px;font-size:12.5px;color:var(--ink-dim);line-height:1.9}
.pg-tip kbd{font-family:"SF Mono",monospace;font-size:11.5px;background:var(--code-bg);color:var(--ink);
  border:1px solid var(--line);border-bottom-width:2px;border-radius:5px;padding:1px 6px;margin:0 1px}

/* 플레이그라운드 — 위저드 */
.pg-wizard{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:20px}
.pg-step{font-family:"SF Mono",monospace;font-size:11.5px;letter-spacing:1px;color:var(--accent2);margin-bottom:9px}
.pg-q{font-weight:700;font-size:15.5px;margin-bottom:14px}
.pg-opts{display:flex;flex-direction:column;gap:9px}
.pg-opts button{text-align:left;font:inherit;font-size:14px;cursor:pointer;background:var(--panel2);
  border:1px solid var(--line);color:var(--ink);border-radius:10px;padding:12px 15px;transition:.15s}
.pg-opts button:hover{border-color:var(--accent);background:color-mix(in srgb,var(--accent) 8%,var(--panel2))}
.pg-result .tag{display:inline-block;font-family:"SF Mono",monospace;font-size:12px;color:var(--accent2);letter-spacing:1px;margin-bottom:8px}
.pg-result h4{font-size:22px;margin:0 0 8px;color:var(--accent)}
.pg-result p{color:var(--ink-dim);font-size:14px;margin:0 0 12px;line-height:1.6}
.pg-result strong{color:var(--ink)}
.pg-result a{font-weight:600}
.pg-result pre{margin:0 0 13px}
.pg-also{margin:0 0 13px;padding:11px 14px;font-size:13.5px;line-height:1.65;color:var(--ink-dim);
  background:var(--code-bg);border:1px solid var(--line);border-left:3px solid var(--accent2);border-radius:9px}
.pg-also b{color:var(--ink)}
.pg-nav{display:flex;flex-wrap:wrap;gap:8px;margin-top:13px}
.pg-nav button{font:inherit;font-size:13px;cursor:pointer;background:transparent;border:1px solid var(--line);color:var(--ink-dim);border-radius:9px;padding:8px 14px}
.pg-nav button:hover{border-color:var(--accent);color:var(--accent)}

/* 플레이그라운드 — 계산기 */
.pg-cost{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:20px}
.pg-cost .presets,.pg-lint .presets,.pg-ctx .presets,.pg-prompt .presets{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:18px}
.pg-cost .presets button,.pg-lint .presets button,.pg-ctx .presets button,.pg-prompt .presets button{font:inherit;font-size:13px;cursor:pointer;background:var(--panel2);border:1px solid var(--line);color:var(--ink);border-radius:20px;padding:7px 14px;transition:.15s}
.pg-cost .presets button:hover,.pg-cost .presets button.on,.pg-lint .presets button:hover,.pg-lint .presets button.on,.pg-ctx .presets button:hover,.pg-ctx .presets button.on,.pg-prompt .presets button:hover,.pg-prompt .presets button.on{border-color:var(--accent);color:var(--accent);background:color-mix(in srgb,var(--accent) 9%,var(--panel2))}
.pg-cost .fld,.pg-ctx .fld{margin-bottom:17px}
.pg-cost .fld .lab,.pg-ctx .fld .lab{display:flex;justify-content:space-between;align-items:baseline;gap:10px;font-size:13.5px;color:var(--ink-dim);margin-bottom:8px}
.pg-cost .fld .lab b,.pg-ctx .fld .lab b{color:var(--ink);font-weight:600}
.pg-cost select,.pg-ctx select{width:100%;max-width:100%;box-sizing:border-box;font:inherit;font-size:14px;padding:10px 12px;background:var(--code-bg);border:1px solid var(--line);border-radius:9px;color:var(--ink);outline:none}
.pg-cost input[type=range],.pg-ctx input[type=range]{width:100%;height:6px;accent-color:var(--accent);cursor:pointer}
.pg-cost select:focus,.pg-ctx select:focus{border-color:var(--accent)}
.pg-cost .out{margin-top:4px;padding:20px;background:var(--code-bg);border:1px solid var(--line);border-radius:12px;text-align:center}
.pg-cost .out .krw{font-size:40px;font-weight:800;color:var(--accent);font-family:"SF Mono",monospace;line-height:1.1}
.pg-cost .out .usd{font-size:14px;color:var(--ink-dim);margin-top:5px;font-family:"SF Mono",monospace}
.pg-cost .out .brk{font-size:13.5px;color:var(--ink);margin-top:13px;line-height:1.65}
.pg-cost .out .brk b{color:var(--accent2)}
.pg-cost .out .note{font-size:12px;color:var(--ink-dim);margin-top:9px;line-height:1.5}
.pg-cost .toggles{display:flex;flex-wrap:wrap;gap:9px 20px;margin:0 0 17px}
.pg-cost .toggles label{display:flex;align-items:center;gap:8px;font-size:13.5px;color:var(--ink);cursor:pointer}
.pg-cost .toggles input{width:16px;height:16px;accent-color:var(--accent);cursor:pointer;flex:none}
.pg-cost .toggles .val{color:var(--accent2);font-weight:700;font-family:"SF Mono",monospace;font-size:12.5px}
.pg-cost .save{color:#3aa76d;font-weight:700}
.pg-cmp{margin-top:17px}
.pg-cmp .h{font-size:13px;color:var(--ink-dim);margin-bottom:11px}
.pg-cmp .row{display:grid;grid-template-columns:92px 1fr 94px;align-items:center;gap:11px;margin-bottom:8px;font-size:13px}
.pg-cmp .nm{color:var(--ink-dim);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pg-cmp .bar{height:9px;background:var(--panel2);border:1px solid var(--line);border-radius:20px;overflow:hidden}
.pg-cmp .bar i{display:block;height:100%;background:var(--accent2);border-radius:20px}
.pg-cmp .amt{text-align:right;font-family:"SF Mono",monospace;font-size:12.5px;color:var(--ink-dim);white-space:nowrap}
.pg-cmp .row.on .nm,.pg-cmp .row.on .amt{color:var(--ink);font-weight:700}
.pg-cmp .row.on .bar i{background:var(--accent)}
@media(max-width:520px){.pg-cmp .row{grid-template-columns:74px 1fr 80px;gap:8px;font-size:12px}}
.pg-plan{margin-top:19px}
.pg-plan .h{font-size:13px;color:var(--ink-dim);margin-bottom:11px}
/* 금액이 커지면 "요금제가 ₩359,904 저렴" 이 길어진다 — 고정 폭을 주면 잘리므로 내용에 맞춰 늘린다 */
.pg-plan .row{display:grid;grid-template-columns:minmax(0,1fr) auto auto;align-items:center;gap:10px 14px;
  padding:9px 12px;margin-bottom:7px;background:var(--panel2);border:1px solid var(--line);border-radius:9px;font-size:13px}
.pg-plan .row.win{border-color:color-mix(in srgb,#3aa76d 45%,var(--line))}
.pg-plan .nm{color:var(--ink);font-weight:600;min-width:0;overflow:hidden;text-overflow:ellipsis}
.pg-plan .nm i{display:block;font-style:normal;font-weight:400;font-size:11.5px;color:var(--ink-dim);margin-top:2px}
.pg-plan .amt{text-align:right;font-family:"SF Mono",monospace;font-size:12.5px;color:var(--ink-dim);white-space:nowrap}
.pg-plan .verdict{text-align:right;font-size:12px;font-weight:700;color:var(--ink-dim);white-space:nowrap}
.pg-plan .row.win .verdict{color:#3aa76d}
.pg-plan .sum{font-size:13.5px;color:var(--ink);margin-top:12px;line-height:1.65}
.pg-plan .sum b{color:var(--accent2)}
.pg-plan .cav,.pg-cmp .cav{font-size:12px;color:var(--ink-dim);margin-top:9px;line-height:1.6}
@media(max-width:520px){.pg-plan .row{grid-template-columns:1fr auto;gap:3px 10px}
  .pg-plan .verdict{grid-column:1/-1;text-align:left}}

/* 플레이그라운드 — CLAUDE.md 검사기 */
.pg-lint{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:20px}
.pg-lint textarea{width:100%;min-height:210px;resize:vertical;box-sizing:border-box;
  font-family:"SF Mono",ui-monospace,Menlo,monospace;font-size:12.5px;line-height:1.7;
  padding:13px 15px;background:var(--code-bg);border:1px solid var(--line);border-radius:10px;color:var(--ink);outline:none}
.pg-lint textarea:focus{border-color:var(--accent)}
.pg-lint .gauge{margin:16px 0 2px}
.pg-lint .gauge .lab{display:flex;justify-content:space-between;align-items:baseline;gap:10px;
  font-size:13.5px;color:var(--ink-dim);margin-bottom:8px}
.pg-lint .gauge .lab b{color:var(--ink);font-weight:600}
.pg-lint .gauge .val{color:var(--accent2);font-weight:700;font-family:"SF Mono",monospace;font-size:13px;white-space:nowrap}
.pg-lint .gauge .bar{height:9px;background:var(--panel2);border:1px solid var(--line);border-radius:20px;overflow:hidden}
.pg-lint .gauge .bar i{display:block;height:100%;background:var(--accent);border-radius:20px;transition:width .2s}
.pg-lint .gauge .bar i.over{background:#c2452c}
.pg-lint .finds{margin-top:17px;display:flex;flex-direction:column;gap:8px}
/* 원문 발췌는 길 수 있다 — 자르지 말고 접어야 한다(가로 넘침 검사가 잡는다) */
.pg-lint .f{padding:10px 13px;font-size:13px;line-height:1.6;background:var(--code-bg);
  border:1px solid var(--line);border-left:3px solid var(--line);border-radius:9px;overflow-wrap:anywhere}
.pg-lint .f.cut{border-left-color:#c2452c}
.pg-lint .f.fix{border-left-color:var(--accent)}
.pg-lint .f.info{border-left-color:var(--accent2)}
.pg-lint .f .hd{display:flex;flex-wrap:wrap;gap:5px 9px;align-items:baseline;margin-bottom:4px}
.pg-lint .f .ln{font-family:"SF Mono",monospace;font-size:11.5px;color:var(--ink-dim);white-space:nowrap}
.pg-lint .f .kind{font-size:11.5px;font-weight:700;letter-spacing:.5px}
.pg-lint .f.cut .kind{color:#c2452c}
.pg-lint .f.fix .kind{color:var(--accent)}
.pg-lint .f.info .kind{color:var(--accent2)}
.pg-lint .f .src{font-family:"SF Mono",monospace;font-size:12px;color:var(--ink)}
.pg-lint .f .why{color:var(--ink-dim);margin-top:3px}
.pg-lint .f .why b{color:var(--ink)}
.pg-lint .sum{margin-top:15px;padding:12px 15px;font-size:13.5px;line-height:1.7;color:var(--ink-dim);
  background:var(--code-bg);border:1px solid var(--line);border-left:3px solid var(--accent2);border-radius:9px}
.pg-lint .sum b{color:var(--ink)}
.pg-lint .sum .good{color:#3aa76d;font-weight:700}
.pg-lint .cav{font-size:12px;color:var(--ink-dim);margin-top:10px;line-height:1.6}
 
/* 플레이그라운드 — 프롬프트 튜너 */
.pg-prompt{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:20px}
.pg-prompt textarea{width:100%;min-height:180px;resize:vertical;box-sizing:border-box;
  font-family:"SF Mono",ui-monospace,Menlo,monospace;font-size:12.5px;line-height:1.7;
  padding:13px 15px;background:var(--code-bg);border:1px solid var(--line);border-radius:10px;color:var(--ink);outline:none}
.pg-prompt textarea:focus{border-color:var(--accent)}
.pg-prompt .fld-row{display:flex;gap:12px;align-items:center;margin-bottom:14px;flex-wrap:wrap}
.pg-prompt .fld-row select{max-width:100%;box-sizing:border-box;font:inherit;font-size:13.5px;padding:8px 12px;background:var(--code-bg);border:1px solid var(--line);border-radius:8px;color:var(--ink);outline:none}
.pg-prompt .gauge{margin:14px 0 2px}
.pg-prompt .gauge .lab{display:flex;justify-content:space-between;align-items:baseline;gap:10px;font-size:13.5px;color:var(--ink-dim);margin-bottom:8px}
.pg-prompt .gauge .lab b{color:var(--ink);font-weight:600}
.pg-prompt .gauge .val{color:var(--accent2);font-weight:700;font-family:"SF Mono",monospace;font-size:13px;white-space:nowrap}
.pg-prompt .finds{margin-top:16px;display:flex;flex-direction:column;gap:8px}
.pg-prompt .f{padding:10px 13px;font-size:13px;line-height:1.6;background:var(--code-bg);border:1px solid var(--line);border-left:3px solid var(--line);border-radius:9px;overflow-wrap:anywhere}
.pg-prompt .f.cut{border-left-color:#c2452c}
.pg-prompt .f.add{border-left-color:var(--accent)}
.pg-prompt .f.warn{border-left-color:#e08f2a}
.pg-prompt .f.good{border-left-color:#3aa76d}
.pg-prompt .f .hd{display:flex;flex-wrap:wrap;gap:5px 9px;align-items:baseline;margin-bottom:4px}
.pg-prompt .f .kind{font-size:11.5px;font-weight:700;letter-spacing:.5px}
.pg-prompt .f.cut .kind{color:#c2452c}
.pg-prompt .f.add .kind{color:var(--accent)}
.pg-prompt .f.warn .kind{color:#e08f2a}
.pg-prompt .f.good .kind{color:#3aa76d}
.pg-prompt .f .why{color:var(--ink-dim);margin-top:3px}
.pg-prompt .f .why b{color:var(--ink)}
.pg-prompt .tuned-wrap{margin-top:16px}
.pg-prompt .tuned-hd{display:flex;justify-content:space-between;align-items:center;margin-bottom:6px}
.pg-prompt .tuned-hd b{font-size:13.5px;color:var(--ink)}
.pg-prompt .copy-btn{font:inherit;font-size:12px;padding:4px 10px;border-radius:6px;background:var(--panel2);border:1px solid var(--line);color:var(--ink);cursor:pointer;transition:.15s}
.pg-prompt .copy-btn:hover{border-color:var(--accent);color:var(--accent)}
.pg-prompt .tuned-box{padding:12px 14px;background:var(--code-bg);border:1px solid var(--line);border-radius:9px;font-family:"SF Mono",monospace;font-size:12.5px;line-height:1.65;color:var(--ink);white-space:pre-wrap;overflow-wrap:anywhere}
.pg-prompt .cav{font-size:12px;color:var(--ink-dim);margin-top:10px;line-height:1.6}

/* 플레이그라운드 — 컨텍스트 예산
   누적 막대 5색. 밝기·채도·색각 분리는 스크립트로 검증했고 라이트/다크를 따로 골랐다
   (자동 반전이 아니다). 인접 쌍 하나가 색각 분리 6~8 구간이라 색만으로 구분하게 두면 안 된다
   — 범례에 이름과 수치를 같이 적고 칸 사이를 2px 띄운다. */
.pg-ctx{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:20px;
  --c1:#4d9bcc;--c2:#ab8838;--c3:#a87fd0;--c4:#35a877;--c5:#d9703f}
:root[data-theme="light"] .pg-ctx{--c1:#2b7fb8;--c2:#a8813a;--c3:#9557a8;--c4:#1d8f62;--c5:#c25a2c}
.pg-ctx .out{margin:4px 0 15px;padding:18px;background:var(--code-bg);border:1px solid var(--line);border-radius:12px}
.pg-ctx .out .big{font-size:32px;font-weight:800;color:var(--accent);font-family:"SF Mono",monospace;line-height:1.15;text-align:center}
.pg-ctx .out .big.over{color:#c2452c}
.pg-ctx .out .sub{font-size:13px;color:var(--ink-dim);margin-top:5px;text-align:center;font-family:"SF Mono",monospace}
.pg-ctx .stack{display:flex;gap:2px;height:24px;margin:15px 0 13px;padding:3px;
  background:var(--panel2);border:1px solid var(--line);border-radius:9px}
.pg-ctx .stack i{display:block;height:100%;border-radius:4px;min-width:0;transition:flex-basis .2s}
.pg-ctx .stack i.free{background:transparent;border:1px dashed var(--line);box-sizing:border-box}
.pg-ctx .lg{display:grid;grid-template-columns:auto minmax(0,1fr) auto auto;align-items:center;gap:8px 12px;font-size:13px}
/* 클래스 이름을 sw 로 두면 저장소 설정의 토글 스위치(.sw::after 가 20px 손잡이를 그린다)와 부딪힌다 */
.pg-ctx .lg .key{display:block;width:11px;height:11px;border-radius:3px}
.pg-ctx .lg .nm{color:var(--ink);min-width:0;overflow-wrap:anywhere}
.pg-ctx .lg .amt,.pg-ctx .lg .pct{font-family:"SF Mono",monospace;font-size:12.5px;color:var(--ink-dim);text-align:right;white-space:nowrap}
.pg-ctx .levers{display:flex;flex-wrap:wrap;gap:8px;margin:17px 0 0}
.pg-ctx .levers button{font:inherit;font-size:13px;cursor:pointer;background:var(--panel2);border:1px solid var(--line);
  color:var(--ink);border-radius:20px;padding:7px 14px;transition:.15s}
.pg-ctx .levers button:hover{border-color:var(--accent);color:var(--accent);background:color-mix(in srgb,var(--accent) 9%,var(--panel2))}
.pg-ctx .advice{margin-top:15px;padding:12px 15px;font-size:13.5px;line-height:1.7;color:var(--ink-dim);
  background:var(--code-bg);border:1px solid var(--line);border-left:3px solid var(--accent2);border-radius:9px}
.pg-ctx .advice b{color:var(--ink)}
.pg-ctx .advice .warn{color:#c2452c;font-weight:700}
.pg-ctx .cav{font-size:12px;color:var(--ink-dim);margin-top:10px;line-height:1.6}
@media(max-width:520px){.pg-ctx .lg{grid-template-columns:auto minmax(0,1fr) auto;gap:6px 10px}
  .pg-ctx .lg .pct{grid-column:2/-1;text-align:left}}

/* 플레이그라운드 — 권한 규칙 시뮬레이터
   판정 줄은 규칙 문자열·명령이 얼마든지 길어질 수 있다. 고정 폭 grid 를 쓰면 잘리거나
   삐져나가므로(가로 넘침 검사가 잡는다) flex-wrap + overflow-wrap:anywhere 로만 짠다. */
.pg-perm{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:20px}
.pg-perm .presets{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:18px}
.pg-perm .presets button{font:inherit;font-size:13px;cursor:pointer;background:var(--panel2);border:1px solid var(--line);
  color:var(--ink);border-radius:20px;padding:7px 14px;transition:.15s}
.pg-perm .presets button:hover,.pg-perm .presets button.on{border-color:var(--accent);color:var(--accent);
  background:color-mix(in srgb,var(--accent) 9%,var(--panel2))}
.pg-perm .fld{margin-bottom:15px}
.pg-perm .fld .lab{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:baseline;gap:4px 10px;
  font-size:13.5px;color:var(--ink-dim);margin-bottom:7px}
.pg-perm .fld .lab b{color:var(--ink);font-weight:600}
.pg-perm .fld .lab .hint{font-size:12px;font-family:"SF Mono",monospace}
.pg-perm select{width:100%;font:inherit;font-size:14px;padding:10px 12px;background:var(--code-bg);
  border:1px solid var(--line);border-radius:9px;color:var(--ink);outline:none}
.pg-perm select:focus,.pg-perm textarea:focus{border-color:var(--accent)}
.pg-perm textarea{width:100%;resize:vertical;box-sizing:border-box;
  font-family:"SF Mono",ui-monospace,Menlo,monospace;font-size:12.5px;line-height:1.7;
  padding:12px 14px;background:var(--code-bg);border:1px solid var(--line);border-radius:10px;color:var(--ink);outline:none}
.pg-perm textarea#pmRules{min-height:150px}
.pg-perm textarea#pmReqs{min-height:105px}
.pg-perm .err{margin-top:9px;padding:11px 14px;font-size:13px;line-height:1.6;color:var(--ink);
  background:var(--code-bg);border:1px solid var(--line);border-left:3px solid #c2452c;border-radius:9px}
.pg-perm .rows{margin-top:4px;display:flex;flex-direction:column;gap:8px}
.pg-perm .r{padding:11px 14px;background:var(--code-bg);border:1px solid var(--line);
  border-left:3px solid var(--line);border-radius:9px;overflow-wrap:anywhere}
.pg-perm .r.deny{border-left-color:#c2452c}
.pg-perm .r.ask{border-left-color:var(--accent2)}
.pg-perm .r.allow,.pg-perm .r.readonly{border-left-color:#3aa76d}
.pg-perm .r.prompt{border-left-color:var(--ink-dim)}
.pg-perm .r .hd{display:flex;flex-wrap:wrap;align-items:baseline;gap:5px 10px}
.pg-perm .r .v{font-size:12.5px;font-weight:700;white-space:nowrap}
.pg-perm .r.deny .v{color:#c2452c}
.pg-perm .r.ask .v{color:var(--accent2)}
.pg-perm .r.allow .v,.pg-perm .r.readonly .v{color:#3aa76d}
.pg-perm .r.prompt .v{color:var(--ink-dim)}
.pg-perm .r .q{font-family:"SF Mono",monospace;font-size:12.5px;color:var(--ink);min-width:0}
.pg-perm .r .wy{font-size:13px;line-height:1.65;color:var(--ink-dim);margin-top:4px}
.pg-perm .r .wy b{color:var(--ink)}
.pg-perm .r .wy code{font-size:12px}
.pg-perm .sum{margin-top:15px;padding:12px 15px;font-size:13.5px;line-height:1.7;color:var(--ink-dim);
  background:var(--code-bg);border:1px solid var(--line);border-left:3px solid var(--accent2);border-radius:9px}
.pg-perm .sum b{color:var(--ink)}
.pg-perm .sum .warn{color:#c2452c;font-weight:700}
.pg-perm .cav{font-size:12px;color:var(--ink-dim);margin-top:10px;line-height:1.6}

/* pg-harness */
.pg-harness{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:20px;margin:20px 0}
.ph-top{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;margin-bottom:16px}
.ph-title{font-weight:700;font-size:15px;color:var(--accent2)}
.ph-topos{display:flex;flex-wrap:wrap;gap:6px}
.ph-topos button{font:inherit;font-size:12.5px;font-weight:600;cursor:pointer;background:var(--panel2);
  border:1px solid var(--line);color:var(--ink-dim);border-radius:8px;padding:6px 12px;transition:.15s}
.ph-topos button:hover,.ph-topos button.on{border-color:var(--accent);color:var(--accent);background:color-mix(in srgb,var(--accent) 12%,var(--panel2))}
.ph-flow{display:grid;grid-template-columns:repeat(auto-fit,minmax(110px,1fr));gap:8px;margin-bottom:16px}
.ph-node{background:var(--code-bg);border:1px solid var(--line);border-radius:9px;padding:10px 8px;text-align:center;
  font-size:12.5px;font-weight:600;color:var(--ink-dim);transition:.2s;display:flex;flex-direction:column;gap:4px}
.ph-node .n-title{font-size:12px;color:var(--ink)}
.ph-node .n-sub{font-size:11px;color:var(--ink-dim);font-family:"SF Mono",monospace}
.ph-node.active{border-color:var(--accent);color:var(--ink);background:color-mix(in srgb,var(--accent) 12%,var(--code-bg));box-shadow:0 0 0 2px color-mix(in srgb,var(--accent) 25%,transparent)}
.ph-node.done{border-color:#3aa76d;color:#3aa76d;background:color-mix(in srgb,#3aa76d 10%,var(--code-bg))}
.ph-node.failed{border-color:#d05a4e;color:#d05a4e;background:color-mix(in srgb,#d05a4e 12%,var(--code-bg))}
.ph-controls{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;margin-bottom:16px}
.ph-actions{display:flex;flex-wrap:wrap;gap:8px}
.ph-btn{font:inherit;font-size:13px;font-weight:600;cursor:pointer;background:var(--panel2);
  border:1px solid var(--line);color:var(--ink);padding:7px 14px;border-radius:8px;transition:.15s}
.ph-btn:hover{border-color:var(--accent);color:var(--accent)}
.ph-btn.primary{background:var(--accent);border-color:var(--accent);color:#fff}
.ph-btn.primary:hover{opacity:.9}
.ph-btn.ghost{color:var(--ink-dim)}
.ph-faults{display:flex;flex-wrap:wrap;gap:12px;align-items:center;font-size:12.5px;color:var(--ink-dim)}
.ph-check{display:inline-flex;align-items:center;gap:6px;cursor:pointer}
.ph-stats{display:flex;flex-wrap:wrap;gap:12px 20px;padding:10px 14px;background:var(--code-bg);border:1px solid var(--line);border-radius:8px;font-size:13px;margin-bottom:14px}
.ph-stats b{color:var(--ink)}
.ph-console{background:#08090b;border:1px solid var(--line);border-radius:10px;overflow:hidden;margin-bottom:14px}
.ph-c-header{background:#111318;padding:8px 14px;display:flex;justify-content:space-between;align-items:center;font-size:12px;color:var(--ink-dim);font-family:"SF Mono",monospace}
.ph-c-body{padding:12px 14px;font-family:"SF Mono",monospace;font-size:12px;line-height:1.6;max-height:180px;overflow-y:auto;color:#d4d0c8;box-sizing:border-box}
.ph-status{font-weight:700;padding:2px 8px;border-radius:5px;font-size:11px}
.ph-status.idle{background:#2a2d38;color:#a7a396}
.ph-status.running{background:color-mix(in srgb,var(--accent) 30%,transparent);color:var(--accent)}
.ph-status.done{background:color-mix(in srgb,#3aa76d 30%,transparent);color:#3aa76d}
.ph-status.fail{background:color-mix(in srgb,#d05a4e 30%,transparent);color:#d05a4e}
.ph-insight{font-size:13px;line-height:1.65;color:var(--ink-dim);padding:10px 14px;background:var(--panel2);border-left:3px solid var(--accent2);border-radius:0 8px 8px 0}
.ph-insight b{color:var(--ink)}

/* 약관·개인정보·저장소 설정 모달 */
.legal-backdrop{position:fixed;inset:0;background:rgba(0,0,0,.6);z-index:70;display:none;
  align-items:center;justify-content:center;padding:20px}
.legal-backdrop.open{display:flex}
.legal-box{width:min(760px,100%);max-height:86vh;display:flex;flex-direction:column;
  background:var(--panel);border:1px solid var(--line);border-radius:16px;overflow:hidden;
  box-shadow:0 30px 90px rgba(0,0,0,.5)}
.legal-head{display:flex;align-items:center;gap:12px;padding:16px 20px;border-bottom:1px solid var(--line);background:var(--panel2)}
.legal-head h2{margin:0;font-size:17px;flex:1}
.legal-head .lg-close{background:transparent;border:1px solid var(--line);color:var(--ink-dim);
  width:32px;height:32px;border-radius:8px;cursor:pointer;font-size:15px;line-height:1}
.legal-head .lg-close:hover{border-color:var(--accent);color:var(--accent)}
.legal-tabs{display:flex;gap:6px;padding:12px 20px 0;flex-wrap:wrap}
.legal-tabs button{font:inherit;font-size:13px;font-weight:600;cursor:pointer;background:transparent;
  border:1px solid var(--line);color:var(--ink-dim);border-radius:20px;padding:6px 14px}
.legal-tabs button.on{border-color:var(--accent);color:var(--accent);background:color-mix(in srgb,var(--accent) 10%,transparent)}
.legal-body{padding:18px 22px 24px;overflow-y:auto;font-size:14.5px;line-height:1.8;color:var(--ink)}
.legal-body h3{font-size:15.5px;margin:22px 0 8px;color:var(--accent2)}
.legal-body h3:first-child{margin-top:4px}
.legal-body p{margin:0 0 10px;color:var(--ink-dim)}
.legal-body ul{margin:0 0 12px;padding-left:20px;color:var(--ink-dim)}
.legal-body li{margin-bottom:5px}
.legal-body b{color:var(--ink)}
.legal-body code{background:var(--code-bg);border:1px solid var(--line);border-radius:5px;
  padding:1px 5px;font-family:"SF Mono",ui-monospace,Menlo,monospace;font-size:12.5px;overflow-wrap:anywhere}
.legal-body table{width:100%;border-collapse:collapse;margin:6px 0 14px;font-size:13px;display:block;overflow-x:auto}
.legal-body th,.legal-body td{border:1px solid var(--line);padding:8px 10px;text-align:left;vertical-align:top}
.legal-body th{background:var(--panel2);color:var(--ink);font-weight:600;white-space:nowrap}
.legal-body td{color:var(--ink-dim)}
.legal-meta{font-size:12.5px;color:var(--ink-dim);border-top:1px solid var(--line);margin-top:20px;padding-top:12px}
.legal-note{background:var(--code-bg);border:1px solid var(--line);border-left:3px solid var(--accent);
  border-radius:9px;padding:12px 15px;margin:0 0 16px;font-size:13.5px;line-height:1.7;color:var(--ink-dim)}
.legal-note b{color:var(--accent2)}

/* 저장소 설정 스위치 */
.sw-row{display:flex;align-items:flex-start;gap:14px;padding:14px 0;border-bottom:1px solid var(--line)}
.sw-row:last-of-type{border-bottom:0}
.sw-txt{flex:1;min-width:0}
.sw-txt b{display:block;font-size:14.5px;margin-bottom:3px;color:var(--ink)}
.sw-txt span{font-size:13px;color:var(--ink-dim);line-height:1.6}
.sw-txt code{font-size:12px}
.sw{flex:0 0 46px;width:46px;height:26px;border-radius:99px;border:1px solid var(--line);
  background:var(--panel2);position:relative;cursor:pointer;transition:.18s;margin-top:2px}
.sw::after{content:"";position:absolute;top:2px;left:2px;width:20px;height:20px;border-radius:50%;
  background:var(--ink-dim);transition:.18s}
.sw[aria-checked="true"]{background:color-mix(in srgb,var(--accent) 32%,var(--panel2));border-color:var(--accent)}
.sw[aria-checked="true"]::after{left:22px;background:var(--accent)}
.sw-required{flex:0 0 auto;font-size:11.5px;color:var(--ink-dim);border:1px solid var(--line);
  border-radius:20px;padding:4px 10px;margin-top:4px;white-space:nowrap}
.legal-actions{display:flex;flex-wrap:wrap;gap:9px;margin-top:20px}
.legal-actions button{font:inherit;font-size:13.5px;font-weight:600;cursor:pointer;border-radius:10px;padding:10px 16px;
  background:var(--panel2);border:1px solid var(--line);color:var(--ink)}
.legal-actions button:hover{border-color:var(--accent);color:var(--accent)}
.legal-actions button.danger:hover{border-color:#d05a4e;color:#d05a4e}
.sw-state{font-size:12.5px;color:var(--ink-dim);margin-top:14px;padding-top:12px;border-top:1px solid var(--line)}

/* 최초 방문 안내 배너 */
.consent{position:fixed;left:0;right:0;bottom:0;z-index:65;display:none;justify-content:center;padding:14px}
.consent.show{display:flex}
.consent-in{width:min(880px,100%);display:flex;align-items:center;gap:16px;flex-wrap:wrap;
  background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:16px 20px;
  box-shadow:0 18px 50px rgba(0,0,0,.42)}
.consent-in p{margin:0;flex:1;min-width:240px;font-size:13.5px;line-height:1.7;color:var(--ink-dim)}
.consent-in p b{color:var(--ink)}
.consent-btns{display:flex;gap:8px;flex-wrap:wrap}
.consent-btns button{font:inherit;font-size:13.5px;font-weight:600;cursor:pointer;border-radius:10px;padding:9px 18px;
  background:var(--panel2);border:1px solid var(--line);color:var(--ink)}
.consent-btns button.primary{background:var(--accent);border-color:var(--accent);color:#fff}
.consent-btns button:hover{border-color:var(--accent);color:var(--accent)}
.consent-btns button.primary:hover{color:#fff;filter:brightness(1.08)}

/* 푸터 법적 고지 */
.site-footer .foot-legal{display:flex;flex-wrap:wrap;gap:8px;justify-content:center}
.site-footer .foot-legal button{font:inherit;font-size:13px;cursor:pointer;background:transparent;
  border:1px solid var(--line);color:var(--ink-dim);border-radius:9px;padding:7px 13px}
.site-footer .foot-legal button:hover{border-color:var(--accent);color:var(--accent)}
.site-footer .disclaimer{font-size:12px;color:var(--ink-dim);line-height:1.7;max-width:640px;opacity:.9}

/* 인쇄 · PDF 저장 — 본문만 남기고 흑백 지면에 맞춘다 */
@media print{
  .sidebar,.topbar,.backdrop,.progress,.theme-toggle,#quizStat,.consent,
  .legal-backdrop,.search-backdrop,.copy-btn,.quiz-retry,.rp-reset,
  .skip-link,.cert-app,.pg-terminal,.pg-wizard,.pg-cost,.pg-lint,.pg-prompt,.pg-ctx,.pg-perm,.pg-harness,.site-footer .foot-links,
  .pg-chips,.pg-tip{display:none !important}
  :root,:root[data-theme="dark"],:root[data-theme="light"]{
    --bg:#fff;--panel:#fff;--panel2:#fafafa;--ink:#111;--ink-dim:#444;
    --line:#bbb;--accent:#444;--accent2:#666;--code-bg:#f6f6f6}
  html,body{background:#fff !important;color:#111 !important;font-size:10.5pt}
  .layout{display:block}
  .main{padding:0}
  .content{max-width:100%;padding:0}
  .chapter{page-break-before:always;break-before:page}
  .chapter:first-of-type{page-break-before:auto;break-before:auto}
  .ch-title,.content h2,.content h3{page-break-after:avoid;break-after:avoid}
  pre,table,figure.mmd,.quiz-q,blockquote{page-break-inside:avoid;break-inside:avoid}
  pre{white-space:pre-wrap;word-break:break-word;border:1px solid #ccc}
  a{color:#111;text-decoration:underline}
  /* 화면에선 필요 없지만 종이에선 링크 주소가 사라지므로 붙여 준다 */
  .content a[href^="http"]::after{content:" (" attr(href) ")";font-size:9pt;color:#555;word-break:break-all}
  .mmd-dark{display:none !important}
  .mmd-light{display:block !important}
  figure.mmd{border:1px solid #ccc;background:#fff}
  .quiz{border:1px solid #999;background:#fff}
  .quiz-explain{display:block !important}   /* 지면에선 해설을 항상 보여 준다 */
  .quiz-opt{border:1px solid #ccc}
  @page{margin:16mm 14mm}
}

/* topbar (mobile) */
.topbar{display:none;position:sticky;top:0;z-index:30;background:var(--panel);
  border-bottom:1px solid var(--line);padding:10px 14px;align-items:center;gap:12px}
.topbar b{font-size:14px;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.icon-btn{background:var(--panel2);border:1px solid var(--line);color:var(--ink);
  width:38px;height:38px;border-radius:9px;cursor:pointer;font-size:16px;display:grid;place-items:center}
.theme-toggle{position:fixed;top:16px;right:20px;z-index:40}

/* progress */
.progress{position:fixed;top:0;left:0;height:3px;background:var(--accent);z-index:50;width:0}

/* 접근성 — 키보드 사용자용 본문 바로가기 · 포커스 링 */
.skip-link{position:absolute;left:-9999px;top:0;z-index:100;background:var(--accent);color:#fff;
  padding:11px 18px;border-radius:0 0 10px 0;font-weight:700;text-decoration:none}
.skip-link:focus{left:0}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px;border-radius:4px}

@media(max-width:900px){
  .sidebar{position:fixed;left:0;top:0;z-index:35;transform:translateX(-100%);transition:transform .25s ease;box-shadow:0 0 40px rgba(0,0,0,.4)}
  body.nav-open .sidebar{transform:translateX(0)}
  .topbar{display:flex}
  .main{padding:0 18px}
  .content{padding:28px 0 100px}
  /* 떠 있는 테마 버튼은 상단바의 검색 버튼과 같은 자리에 겹친다 → 모바일에서는 숨기고
     상단바 안의 #themeBtnM 을 쓴다 */
  .theme-toggle{display:none}
  .hero h1{font-size:25px}
  .backdrop{display:none;position:fixed;inset:0;background:rgba(0,0,0,.5);z-index:34}
  body.nav-open .backdrop{display:block}
}
</style>
</head>
<body>
<a class="skip-link" href="#top">본문으로 건너뛰기</a>
<!-- 읽기 진행 막대는 순수 장식 — 같은 정보를 사이드바의 "완주 n/17"이 글로 제공한다.
     스크롤마다 aria-valuenow 를 갱신하면 접근성 트리가 계속 흔들리고 스크롤도 무거워지므로 숨긴다. -->
<div class="progress" id="progress" aria-hidden="true"></div>
<div class="topbar">
  <button class="icon-btn" id="menuBtn" aria-label="목차">☰</button>
  <b>Claude Code 마스터 클래스</b>
  <button class="icon-btn" id="searchBtnM" aria-label="검색" style="margin-left:auto">🔍</button>
  <button class="icon-btn" id="themeBtnM" aria-label="테마 전환">◐</button>
</div>
<div class="backdrop" id="backdrop"></div>
<div class="search-backdrop" id="searchModal" role="dialog" aria-modal="true" aria-label="강의 전체 검색">
  <div class="search-box">
    <input id="searchInput" type="text" aria-label="검색어" placeholder="본문까지 전체 검색 — 예: PreToolUse, allowed-tools" autocomplete="off" spellcheck="false">
    <div class="search-results" id="searchResults"></div>
    <div class="search-hint"><span><kbd>↑</kbd><kbd>↓</kbd> 이동</span><span><kbd>Enter</kbd> 열기</span><span><kbd>Esc</kbd> 닫기</span></div>
  </div>
</div>
<div id="quizStat" title="수료증으로 이동"></div>

<!-- 이용약관 · 개인정보처리방침 · 저장소 설정 -->
<div class="legal-backdrop" id="legalModal" role="dialog" aria-modal="true" aria-labelledby="legalTitle">
  <div class="legal-box">
    <div class="legal-head">
      <h2 id="legalTitle">이용약관</h2>
      <button class="lg-close" type="button" id="legalClose" aria-label="닫기">✕</button>
    </div>
    <div class="legal-tabs">
      <button type="button" data-tab="terms">이용약관</button>
      <button type="button" data-tab="privacy">개인정보처리방침</button>
      <button type="button" data-tab="storage">저장소 설정</button>
    </div>

    <div class="legal-body" id="legalBody">
      <!-- 이용약관 -->
      <div class="legal-pane" data-pane="terms">
        <div class="legal-note"><b>요약</b> — 무료 학습 자료입니다. 회원가입·결제가 없고, 개인정보를 수집하지 않습니다.
          Anthropic 공식 자료가 아니며, 실제 설정을 적용하기 전에는 공식 문서로 한 번 더 확인하시기 바랍니다.</div>

        <h3>제1조 (목적)</h3>
        <p>본 약관은 AI_Innovation_Studio(이하 “제작자”)가 제공하는 웹 학습 자료 <b>Claude Code 마스터 클래스</b>(이하 “본 사이트”)의
          이용 조건과 제작자·이용자의 권리·의무를 정하는 것을 목적으로 합니다.</p>

        <h3>제2조 (서비스의 성격)</h3>
        <ul>
          <li>본 사이트는 <b>무료로 제공되는 정적 웹 학습 자료</b>입니다.</li>
          <li>회원가입·로그인·결제 기능이 없으며, 이용자를 식별하거나 계정을 생성하지 않습니다.</li>
          <li>별도의 절차 없이 본 사이트에 접속해 이용하는 시점에 본 약관에 동의한 것으로 봅니다.</li>
        </ul>

        <h3>제3조 (비공식 자료 고지)</h3>
        <ul>
          <li>본 사이트는 공개된 공식 문서와 기술 자료를 참고하여 제작자가 별도로 집필한 <b>제3자 학습 자료</b>입니다.</li>
          <li>제작자는 Anthropic PBC와 <b>제휴·후원·승인 관계가 없습니다.</b></li>
          <li>Claude, Claude Code 등 본문에 등장하는 상표와 인용된 문서의 권리는 각 권리자에게 귀속됩니다.</li>
        </ul>

        <h3>제4조 (콘텐츠의 정확성과 한계)</h3>
        <ul>
          <li>본 사이트의 내용은 <b>집필 시점을 기준</b>으로 합니다. 모델 라인업·가격·명령어·설정 형식 등은 수시로 변경될 수 있습니다.</li>
          <li>제작자는 내용의 최신성·정확성·완전성을 보증하지 않습니다.</li>
          <li>실제 업무 환경에 적용하기 전에는 반드시 각 도구의 <b>공식 문서로 확인</b>하시기 바랍니다.</li>
          <li>본문의 비용 계산기·터미널 놀이터 등은 <b>학습용 시뮬레이터</b>이며 실제 요금이나 실행 결과와 다를 수 있습니다.</li>
        </ul>

        <h3>제5조 (저작권 및 이용 범위)</h3>
        <ul>
          <li>본 사이트의 글·구성·디자인에 대한 저작권은 제작자에게 있습니다.</li>
          <li>개인적인 학습 목적의 열람과 출처를 밝힌 인용은 자유롭게 하실 수 있습니다.</li>
          <li>제작자의 사전 동의 없는 <b>전부 또는 상당 부분의 복제·재배포·2차적 저작물 작성·상업적 이용</b>은 금지됩니다.</li>
        </ul>

        <h3>제6조 (이용자의 의무)</h3>
        <ul>
          <li>본 사이트의 정상적인 운영을 방해하는 행위(과도한 자동 요청, 취약점 탐색 등)를 하여서는 안 됩니다.</li>
          <li>본 사이트를 통해 알게 된 설정을 적용할 때에는 관련 법령과 소속 조직의 정책을 준수하여야 합니다.</li>
        </ul>

        <h3>제7조 (외부 링크)</h3>
        <p>본 사이트는 공식 문서·오픈소스 저장소 등 외부 사이트로 연결되는 링크를 포함합니다.
          제작자는 해당 외부 사이트의 내용·정책·안전성에 대해 관리하지 않으며 책임을 지지 않습니다.</p>

        <h3>제8조 (책임의 제한)</h3>
        <ul>
          <li>본 사이트는 무료로 “있는 그대로” 제공되며, 특정 목적에의 적합성을 보증하지 않습니다.</li>
          <li>본 사이트의 내용을 적용하는 과정에서 발생한 <b>설정 오류, 데이터 손실, 비용 발생, 업무상 손해</b>에 대하여
            제작자는 고의 또는 중대한 과실이 없는 한 책임을 지지 않습니다.</li>
          <li>특히 <b>훅(Hooks), 권한 모드, 자동화 루프</b>와 관련된 설정은 이용자의 컴퓨터에서 실제 명령을 실행할 수 있습니다.
            반드시 내용을 이해하고 <b>이용자 본인의 책임 하에</b> 검증한 뒤 적용하시기 바랍니다.</li>
        </ul>

        <h3>제9조 (서비스의 변경·중단)</h3>
        <p>제작자는 사전 통지 없이 본 사이트의 내용을 수정하거나 제공을 중단할 수 있습니다.</p>

        <h3>제10조 (약관의 변경)</h3>
        <p>본 약관이 변경되는 경우 본 사이트에 게시하는 방법으로 공지하며, 게시 시점부터 효력이 발생합니다.</p>

        <h3>제11조 (준거법)</h3>
        <p>본 약관은 대한민국 법을 준거법으로 하며, 분쟁이 발생한 경우 관련 법령이 정한 절차에 따릅니다.</p>

        <div class="legal-meta">시행일: 2026년 7월 26일 · 문의: 페이지 하단의 텔레그램 채널 또는 오픈채팅</div>
      </div>

      <!-- 개인정보처리방침 -->
      <div class="legal-pane" data-pane="privacy" hidden>
        <div class="legal-note"><b>한 줄 요약</b> — 본 사이트는 <b>쿠키를 사용하지 않고</b>, 개인정보를 수집·저장·전송하지 않습니다.
          학습 진도 등 일부 정보는 <b>이용자의 브라우저 안에만</b> 저장되며 서버로 전송되지 않습니다.</div>

        <h3>1. 수집하지 않는 정보</h3>
        <p>본 사이트에는 회원가입·로그인·문의 폼 등 개인정보를 입력받는 기능이 없습니다. 제작자는 다음을 수집하지 않습니다.</p>
        <ul>
          <li>이름·이메일·전화번호 등 신원 정보</li>
          <li>계정 정보 및 결제 정보</li>
          <li>행태정보 수집을 위한 <b>쿠키·광고 식별자·분석 스크립트</b>(Google Analytics 등 일절 사용하지 않습니다)</li>
        </ul>

        <h3>2. 브라우저에 저장되는 항목</h3>
        <p>학습 편의를 위해 아래 항목을 이용자 브라우저의 로컬 저장소(localStorage)에 저장합니다.
          이 값들은 <b>이용자의 기기를 벗어나지 않으며</b>, 제작자를 포함한 누구에게도 전송되지 않습니다.</p>
        <table>
          <tr><th>저장 이름</th><th>내용</th><th>목적</th><th>보관 기간</th></tr>
          <tr><td><code>cc-theme</code></td><td>밝은 테마 / 어두운 테마 선택값</td><td>재방문 시 화면 유지</td><td>삭제 전까지</td></tr>
          <tr><td><code>cc_read</code></td><td>읽은 챕터 번호 목록</td><td>완주 진도 표시</td><td>삭제 전까지</td></tr>
          <tr><td><code>cc_bookmarks</code></td><td>북마크한 챕터 번호 목록</td><td>북마크 표시·목차 필터</td><td>삭제 전까지</td></tr>
          <tr><td><code>cc_quiz</code></td><td>퀴즈 문항별 선택한 보기 번호</td><td>정답 표시·점수·수료증</td><td>삭제 전까지</td></tr>
          <tr><td><code>cc_prefs</code></td><td>아래 저장소 설정값</td><td>이용자의 선택을 기억하기 위한 필수 항목</td><td>삭제 전까지</td></tr>
        </table>

        <h3>3. 수료증 기능</h3>
        <p>수료증에 입력한 이름은 브라우저 안에서 이미지를 그리는 데에만 사용되며,
          <b>저장하지도 전송하지도 않습니다.</b> 페이지를 새로 고치면 사라집니다.
          생성된 이미지는 이용자가 직접 내려받기 전까지 어디에도 보관되지 않습니다.</p>

        <h3>4. 제3자 서비스</h3>
        <p>본 사이트는 <b>외부 서버로 나가는 요청이 전혀 없습니다.</b> 도표와 코드 강조는 미리 만들어 페이지 안에 담았기 때문에,
          외부 CDN·폰트·스크립트를 불러오지 않습니다. 따라서 이용자의 접속 정보가 제3자에게 전달되지 않습니다.</p>
        <table>
          <tr><th>서비스</th><th>제공자</th><th>이용 목적</th></tr>
          <tr><td>Vercel</td><td>Vercel Inc.</td><td>웹사이트 호스팅 및 전송 (서버 접속 기록이 남을 수 있음)</td></tr>
        </table>
        <p>제작자는 위 사업자로부터 이용자 개인을 식별할 수 있는 정보를 제공받지 않습니다.</p>

        <h3>5. 이용자의 통제권</h3>
        <ul>
          <li><b>저장소 설정</b> 탭에서 항목별로 저장을 끄거나 켤 수 있으며, 끄는 즉시 해당 값이 삭제됩니다.</li>
          <li>왼쪽 목차의 <b>초기화</b> 버튼으로 진도와 퀴즈 기록을 한 번에 지울 수 있습니다.</li>
          <li>브라우저 설정에서 이 사이트의 데이터를 삭제하셔도 됩니다.</li>
        </ul>

        <h3>6. 만 14세 미만 아동</h3>
        <p>본 사이트는 개인정보를 수집하지 않으므로 아동으로부터 별도로 수집하는 정보도 없습니다.</p>

        <h3>7. 변경 고지</h3>
        <p>본 방침이 변경되는 경우 본 사이트에 게시하는 방법으로 공지합니다.</p>

        <div class="legal-meta">시행일: 2026년 7월 26일 · 문의: 페이지 하단의 텔레그램 채널 또는 오픈채팅</div>
      </div>

      <!-- 저장소 설정 -->
      <div class="legal-pane" data-pane="storage" hidden>
        <div class="legal-note"><b>이 사이트는 쿠키를 사용하지 않습니다.</b> 아래 항목은 모두 이용자의 브라우저에만 저장되며
          서버로 전송되지 않습니다. 끄면 저장된 값이 즉시 삭제되고, 이후로는 저장하지 않습니다.</div>

        <div class="sw-row">
          <div class="sw-txt"><b>화면 테마 기억</b><span>밝은 테마 / 어두운 테마 선택을 다음 방문까지 유지합니다. <code>cc-theme</code></span></div>
          <button class="sw" type="button" role="switch" data-pref="theme" aria-checked="true" aria-label="화면 테마 기억"></button>
        </div>
        <div class="sw-row">
          <div class="sw-txt"><b>학습 진도 기억</b><span>읽은 챕터를 기록해 완주율과 목차 체크 표시에 사용합니다. <code>cc_read</code></span></div>
          <button class="sw" type="button" role="switch" data-pref="progress" aria-checked="true" aria-label="학습 진도 기억"></button>
        </div>
        <div class="sw-row">
          <div class="sw-txt"><b>퀴즈 답안 기억</b><span>푼 문항과 정답 수를 기록합니다. 끄면 수료증의 퀴즈 점수도 표시되지 않습니다. <code>cc_quiz</code></span></div>
          <button class="sw" type="button" role="switch" data-pref="quiz" aria-checked="true" aria-label="퀴즈 답안 기억"></button>
        </div>
        <div class="sw-row">
          <div class="sw-txt"><b>챕터 북마크 기억</b><span>북마크한 챕터 목록을 저장합니다. <code>cc_bookmarks</code></span></div>
          <button class="sw" type="button" role="switch" data-pref="bookmarks" aria-checked="true" aria-label="챕터 북마크 기억"></button>
        </div>
        <div class="sw-row">
          <div class="sw-txt"><b>설정값 저장</b><span>위 선택을 기억하기 위한 항목이라 끌 수 없습니다. <code>cc_prefs</code></span></div>
          <span class="sw-required">필수</span>
        </div>

        <div class="sw-state" id="swState"></div>
        <div class="legal-actions">
          <button type="button" id="swClearAll" class="danger">저장된 데이터 모두 삭제</button>
          <button type="button" data-tab="privacy">개인정보처리방침 보기</button>
        </div>
      </div>
    </div>
  </div>
</div>

<!-- 최초 방문 안내 -->
<div class="consent" id="consent">
  <div class="consent-in">
    <p><b>이 사이트는 쿠키와 추적 도구를 사용하지 않습니다.</b><br>
      학습 진도·퀴즈 답안·테마·북마크가 이용자의 브라우저에 저장되며, 서버로 전송되지 않습니다. 저장을 원하지 않으시면 설정에서 끄실 수 있습니다.</p>
    <div class="consent-btns">
      <button type="button" id="consentPrefs">저장소 설정</button>
      <button type="button" id="consentOk" class="primary">확인</button>
    </div>
  </div>
</div>
<div class="layout">
  <aside class="sidebar" id="sidebar">
    <div class="brand">
      <span class="dot"></span>
      <div><b>Claude Code 마스터 클래스</b><small>한국어 종합 실전 강의 · 18 chapters</small></div>
    </div>
    <button class="search-trigger" id="searchBtn"><span>🔍</span><span>검색</span><kbd>Ctrl K</kbd></button>
    <div class="read-progress" id="readProgress"></div>
    <div class="bm-bar"><button type="button" class="bm-filter" id="bmFilter" aria-pressed="false">⭐ 북마크만 <b id="bmCount">0</b></button></div>
    <p class="bm-empty" id="bmEmpty" hidden>북마크한 챕터가 없습니다. 목차의 ☆를 눌러 추가해 보세요.</p>
    <nav aria-label="강의 목차">
      <a class="toc-ch" href="#top"><span class="toc-num">◆</span><span>개요</span></a>
      {{SIDEBAR}}
    </nav>
  </aside>
  <main class="main">
    <button class="icon-btn theme-toggle" id="themeBtn" aria-label="테마 전환">◐</button>
    <div class="content">
      <div id="top">
        <div class="hero">
          <div class="kicker">Master Class</div>
          <h1>Claude Code 마스터 클래스</h1>
          <p>설치부터 오케스트레이션까지 — Claude Code의 확장 기능 전반을 하나의 강의로 정리했습니다.</p>
          <p>각 챕터는 실제 설정 예제·표·흐름도로 개념을 단계적으로 익히도록 구성되어 있습니다.</p>
          <div class="toc-pills">
            <span>설치·시작</span><span>권한·플랜</span><span>모델</span><span>명령어</span><span>CLAUDE.md</span><span>자동 기억</span><span>서브에이전트</span><span>스킬</span><span>훅</span><span>MCP·플러그인</span><span>오케스트레이션</span><span>컨텍스트 엔지니어링</span><span>하네스·루프</span><span>프롬프트 가이드</span><span>플레이그라운드</span><span>부록</span><span>참고 자료</span>
          </div>
        </div>
      </div>
      {{CONTENT}}
      <footer class="site-footer">
        <div class="credit">제작 · <b>AI_Innovation_Studio</b></div>
        <div class="foot-links">
          <a href="https://t.me/aiinnovationstudio" target="_blank" rel="noopener noreferrer">✈️ AI 정보 텔레그램</a>
          <a href="https://open.kakao.com/o/s4OEqBai" target="_blank" rel="noopener noreferrer">💬 AI 정보공유 단톡방 참여문의</a>
        </div>
        <div class="foot-legal">
          <button type="button" data-legal="terms">이용약관</button>
          <button type="button" data-legal="privacy">개인정보처리방침</button>
          <button type="button" data-legal="storage">저장소 설정</button>
          <button type="button" id="printBtn" title="브라우저 인쇄 대화상자에서 PDF로 저장할 수 있습니다">🖨 인쇄 · PDF 저장</button>
        </div>
        <p class="disclaimer">본 강의는 공개된 공식 문서를 참고해 제작한 <b>비공식 학습 자료</b>이며, Anthropic PBC와 제휴·후원·승인 관계가 없습니다.
          Claude 및 Claude Code는 Anthropic PBC의 상표입니다. · 이 사이트는 쿠키와 추적 도구를 사용하지 않습니다.</p>
        <p class="disclaimer">© 2026 AI_Innovation_Studio. All rights reserved.</p>
      </footer>
    </div>
  </main>
</div>

<script type="module">
// tools/prerender.mjs 를 거쳤다면 도표는 이미 인라인 SVG라 mermaid를 받을 필요가 없다.
// 아직 <pre class="mermaid"> 가 남아 있을 때만(= 후처리를 건너뛴 빌드) CDN에서 불러온다.
if(document.querySelector('pre.mermaid')){
  const mermaid = (await import('https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs')).default;
  const MERMAID_FONT = '-apple-system, BlinkMacSystemFont, "Segoe UI", "Apple SD Gothic Neo", "Noto Sans KR", "Malgun Gothic", sans-serif';
  const themeVars = () => document.documentElement.getAttribute('data-theme') !== 'light' ? 'dark' : 'default';
  const renderMermaid = () => {
    mermaid.initialize({startOnLoad:false, theme:themeVars(), securityLevel:'loose',
      fontFamily: MERMAID_FONT,
      flowchart:{ htmlLabels:true, useMaxWidth:true, padding:14 },
      themeVariables:{ fontFamily: MERMAID_FONT, fontSize:'15px' }});
    document.querySelectorAll('pre.mermaid').forEach(el=>{
      if(!el.dataset.src) el.dataset.src = el.textContent;
      el.removeAttribute('data-processed');
      el.innerHTML = el.dataset.src;
    });
    mermaid.run({querySelector:'pre.mermaid'});
  };
  window.__renderMermaid = renderMermaid;
  renderMermaid();
}
</script>
<script src="https://cdn.jsdelivr.net/gh/highlightjs/cdn-release@11.9.0/build/highlight.min.js" integrity="sha384-F/bZzf7p3Joyp5psL90p/p89AZJsndkSoGwRpXcZhleCWhd8SnRuoYo4d0yirjJp" crossorigin="anonymous"></script>
<script>
document.querySelectorAll('pre code').forEach(b=>{
  if(!b.className.includes('mermaid')) window.hljs && hljs.highlightElement(b);
});

// ===== 저장소 설정 =====
// 이 사이트는 쿠키를 사용하지 않는다. 아래 항목만 브라우저 localStorage에 저장하며,
// 이용자가 [저장소 설정]에서 끄면 즉시 삭제하고 이후 저장하지 않는다.
const PREF_KEY='cc_prefs';
const STORE_KEYS={theme:'cc-theme',progress:'cc_read',quiz:'cc_quiz',bookmarks:'cc_bookmarks'};
const prefs=(function(){
  const d={theme:true,progress:true,quiz:true,bookmarks:true,ack:false};
  try{ const v=localStorage.getItem(PREF_KEY); if(v) Object.assign(d,JSON.parse(v)); }catch(_){}
  return d;
})();
function savePrefs(){ try{localStorage.setItem(PREF_KEY,JSON.stringify(prefs));}catch(_){} }

// theme toggle
const root=document.documentElement;
const hljsTheme=document.getElementById('hljs-theme');
const LIGHT_HL='https://cdn.jsdelivr.net/gh/highlightjs/cdn-release@11.9.0/build/styles/github.min.css';
const DARK_HL='https://cdn.jsdelivr.net/gh/highlightjs/cdn-release@11.9.0/build/styles/github-dark.min.css';
function applyTheme(t){
  root.setAttribute('data-theme',t);
  if(hljsTheme) hljsTheme.href = t==='light'?LIGHT_HL:DARK_HL;   // 후처리로 인라인되면 null
  if(prefs.theme){ try{localStorage.setItem('cc-theme',t)}catch(e){} }
  if(window.__renderMermaid) window.__renderMermaid();
}
document.querySelectorAll('#themeBtn,#themeBtnM').forEach(btn=>btn.addEventListener('click',()=>{
  applyTheme(root.getAttribute('data-theme')==='light'?'dark':'light');
}));
// 수동 토글 전이면 OS 테마 변경을 실시간으로 따라감
if(window.matchMedia){
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change',e=>{
    let saved=null; try{saved=localStorage.getItem('cc-theme')}catch(_){}
    if(!saved) applyTheme(e.matches?'dark':'light');
  });
}

// mobile nav
const menuBtn=document.getElementById('menuBtn'), backdrop=document.getElementById('backdrop');
function closeNav(){document.body.classList.remove('nav-open')}
menuBtn&&menuBtn.addEventListener('click',()=>document.body.classList.toggle('nav-open'));
backdrop&&backdrop.addEventListener('click',closeNav);

// scroll-spy + progress
const chapters=[...document.querySelectorAll('.chapter, #top')];
const chLinks=new Map();
document.querySelectorAll('.toc-ch').forEach(a=>{
  const id=a.getAttribute('href').slice(1); chLinks.set(id,a);
});
const progress=document.getElementById('progress');
let suppressSpy=false, spyTimer=0;

let activeCh=null;
function setActiveChapter(chId){   // 현재 위치 강조만 (펼침 상태는 사용자가 직접 제어)
  if(chId===activeCh) return;      // 스크롤마다 링크 18개를 훑지 않도록, 바뀔 때만 쓴다
  activeCh=chId;
  chLinks.forEach((a,cid)=>{
    const on=cid===chId;
    a.classList.toggle('active',on);
    // 색으로만 알 수 있던 "지금 이 챕터"를 스크린리더에도 알린다
    if(on) a.setAttribute('aria-current','true'); else a.removeAttribute('aria-current');
  });
}
function onScroll(){
  const st=window.scrollY, dh=document.body.scrollHeight-window.innerHeight;
  progress.style.width=(dh>0?(st/dh*100):0)+'%';
  if(suppressSpy) return;               // 클릭 이동 중엔 사이드바 플리커 방지
  let cur=chapters[0];
  for(const s of chapters){ if(s.getBoundingClientRect().top<=120) cur=s; }
  setActiveChapter(cur.id);
  // 소제목은 "현재 챕터" 안에서만 찾는다. 문서 전체의 h2 위치를 읽으면 건너뛴
  // 챕터까지 강제로 레이아웃돼 content-visibility 이득이 통째로 사라진다.
  // (.chapter 자기 자신의 rect 는 추정 높이로 답하므로 위 루프는 저렴하다)
  const subs=cur.classList.contains('chapter')?[...cur.querySelectorAll('.content h2[id]')]:[];
  let curSub=null;
  for(const h of subs){ if(h.getBoundingClientRect().top<=140) curSub=h.id; }
  document.querySelectorAll('.toc-sub').forEach(a=>{
    a.classList.toggle('active', a.getAttribute('href')==='#'+curSub);
  });
}
document.addEventListener('scroll',onScroll,{passive:true});
window.addEventListener('resize',onScroll);
onScroll();

// 부드러운 앵커 이동 (사이드바·본문·검색 공통)
function navTo(href,elOverride){
  // elOverride: 본문 검색 히트처럼 id가 없는 요소로 직접 이동할 때 사용(주소·목차는 href 기준 유지)
  const t=elOverride||document.getElementById(decodeURIComponent(href.slice(1)));
  if(!t) return false;
  closeNav();
  const chEl=t.closest('.chapter');
  setActiveChapter(chEl?chEl.id:'top');
  document.querySelectorAll('.toc-sub').forEach(x=>x.classList.toggle('active',x.getAttribute('href')===href));
  suppressSpy=true;
  t.scrollIntoView({behavior:'smooth',block:elOverride?'center':'start'});
  try{history.replaceState(null,'',href);}catch(_){}
  clearTimeout(spyTimer);
  spyTimer=setTimeout(()=>{suppressSpy=false;onScroll();},650);
  return true;
}
document.querySelectorAll('a[href^="#"]').forEach(a=>{
  a.addEventListener('click',e=>{
    const href=a.getAttribute('href'); if(href.length<=1) return;
    if(a.classList.contains('toc-ch')){
      const g=a.closest('.toc-group');
      if(g && g.classList.contains('has-subs')) g.classList.toggle('open');   // 독립 토글(다중 펼침) — 다른 챕터는 그대로
    }
    if(navTo(href)) e.preventDefault();
  });
});

// 외부 링크는 새 탭에서
document.querySelectorAll('.content a[href^="http"]').forEach(a=>{a.target='_blank';a.rel='noopener noreferrer';});

// ===== localStorage 헬퍼 =====
const LS=(k,d)=>{try{const v=localStorage.getItem(k);return v==null?d:JSON.parse(v);}catch(_){return d;}};
const GATE={cc_read:'progress',cc_quiz:'quiz',cc_bookmarks:'bookmarks'};   // 설정에서 끈 항목은 저장하지 않는다
const LSset=(k,v)=>{const g=GATE[k]; if(g&&!prefs[g]) return; try{localStorage.setItem(k,JSON.stringify(v));}catch(_){}};

const bmIds=new Set(chapters.filter(c=>c.matches('.chapter') && /^ch[0-9]+$/.test(c.id)).map(c=>c.id));
const bmButtons=document.querySelectorAll('.toc-bm');
const bmFilter=document.getElementById('bmFilter');
const savedBookmarks=prefs.bookmarks ? LS('cc_bookmarks',[]) : [];
const bmSet=new Set(Array.isArray(savedBookmarks) ? savedBookmarks.filter(id=>bmIds.has(id)) : []);
if(!Array.isArray(savedBookmarks) || savedBookmarks.length!==bmSet.size) LSset('cc_bookmarks',[...bmSet]);
let bmOnly=false;
function renderBookmarks(){
  bmButtons.forEach(btn=>{
    const on=bmSet.has(btn.dataset.bm);
    btn.setAttribute('aria-pressed',String(on));
    btn.textContent=on?'★':'☆';
    btn.classList.toggle('on',on);
    btn.closest('.toc-group').classList.toggle('bm',on);
  });
  document.getElementById('bmCount').textContent=bmSet.size;
  document.getElementById('sidebar').classList.toggle('bm-only',bmOnly);
  bmFilter.setAttribute('aria-pressed',String(bmOnly));
  document.getElementById('bmEmpty').hidden=!bmOnly || bmSet.size>0;
}
function toggleBookmark(id){
  if(!bmIds.has(id)) return;
  if(!bmSet.delete(id)) bmSet.add(id);
  LSset('cc_bookmarks',[...bmSet]);
  renderBookmarks();
}
bmButtons.forEach(btn=>btn.addEventListener('click',()=>toggleBookmark(btn.dataset.bm)));
bmFilter.addEventListener('click',()=>{bmOnly=!bmOnly; renderBookmarks();});
renderBookmarks();


// ===== 코드 복사 버튼 =====
document.querySelectorAll('.content pre:not(.mermaid)').forEach(pre=>{
  const code=pre.querySelector('code'); if(!code) return;
  const btn=document.createElement('button'); btn.className='copy-btn'; btn.type='button'; btn.textContent='복사';
  btn.addEventListener('click',async()=>{
    try{await navigator.clipboard.writeText(code.innerText);}
    catch(_){const r=document.createRange();r.selectNode(code);const s=getSelection();s.removeAllRanges();s.addRange(r);try{document.execCommand('copy');}catch(__){}s.removeAllRanges();}
    btn.textContent='✓ 복사됨'; btn.classList.add('done');
    setTimeout(()=>{btn.textContent='복사';btn.classList.remove('done');},1400);
  });
  pre.appendChild(btn);
});

// 진도·퀴즈 상태는 서로를 참조하므로(초기화 버튼) 선언을 먼저 모아 둔다
const quizState=LS('cc_quiz',{});
const quizChip=document.getElementById('quizStat');

// ===== 읽은 챕터 진도 =====
const readSet=new Set(LS('cc_read',[]));
const rpEl=document.getElementById('readProgress');
const totalCh=chapters.filter(c=>c.classList.contains('chapter')).length;
function renderProgress(){
  chLinks.forEach((a,cid)=>{ if(cid!=='top') a.classList.toggle('done',readSet.has(cid)); });
  const n=readSet.size, pct=Math.round(n/totalCh*100);
  rpEl.innerHTML='<div class="rp-top"><span>📖 완주 '+n+'/'+totalCh+' <b style="color:var(--accent2)">'+pct+'%</b></span>'
    +(n||Object.keys(quizState).length?'<button class="rp-reset" type="button" id="rpReset" title="읽은 챕터·퀴즈 기록을 지웁니다">초기화</button>':'')
    +'</div><div class="rbar"><i style="width:'+pct+'%"></i></div>';
  document.getElementById('rpReset')?.addEventListener('click',resetProgress);
}
function resetProgress(){
  if(!confirm('읽은 챕터 진도와 퀴즈 답안을 모두 지웁니다. 계속할까요?')) return;
  readSet.clear(); LSset('cc_read',[]);
  for(const k in quizState) delete quizState[k];
  LSset('cc_quiz',{});
  document.querySelectorAll('.quiz-q').forEach(clearQuizQ);
  document.querySelectorAll('.quiz-retry').forEach(b=>b.hidden=true);
  renderQuizChip(); renderProgress();
  restartTop();
}
// 지운 직후 하단에 머물러 있으면 스크롤 이벤트가 곧바로 진도를 다시 기록한다.
// '처음부터 다시'가 되도록 맨 위로 되돌린다.
function restartTop(){
  // behavior:'auto'는 CSS의 scroll-behavior:smooth를 따르므로 천천히 올라가고,
  // 그 사이 지나친 챕터가 다시 기록된다. 'instant'로 즉시 이동해야 한다.
  window.scrollTo({top:0,behavior:'instant'});
  setActiveChapter('top');
}
function markProgress(){
  let changed=false;
  const atBottom = window.innerHeight+window.scrollY >= document.body.scrollHeight-80;
  chapters.forEach(s=>{
    if(s.id==='top' || readSet.has(s.id)) return;
    if(s.getBoundingClientRect().bottom<window.innerHeight*0.55 || atBottom){ readSet.add(s.id); changed=true; }
  });
  if(changed){ LSset('cc_read',[...readSet]); renderProgress(); }
}
renderProgress();
window.addEventListener('scroll',markProgress,{passive:true});
markProgress();

// ===== 퀴즈 점수 =====
function quizStats(){
  const all=[...document.querySelectorAll('.quiz-q')]; let answered=0,correct=0;
  all.forEach(q=>{ const id=q.dataset.qid; if(id in quizState){ answered++; if(quizState[id]===parseInt(q.dataset.answer,10)) correct++; } });
  return {total:all.length,answered,correct};
}
let updCertStat=()=>{};
function focusFirstWrongQ(){
  const wrongEl=document.querySelector('.quiz-q.answered .quiz-opt.wrong');
  const wrongQ=wrongEl?.closest('.quiz-q');
  if(wrongQ){
    wrongQ.scrollIntoView({behavior:'smooth',block:'center'});
    wrongQ.classList.add('review-target');
    setTimeout(()=>wrongQ.classList.remove('review-target'),2500);
    return true;
  }
  return false;
}
function renderQuizChip(){
  const s=quizStats();
  if(!s.answered){ quizChip.style.display='none'; return; }
  quizChip.style.display='inline-flex';
  const wrong=s.answered-s.correct;
  quizChip.innerHTML='🧩 퀴즈 '+s.answered+'/'+s.total+' · 정답 <b style="color:#3aa76d;margin-left:4px">'+s.correct+'</b>'
    +(wrong>0?' · <span style="color:#d05a4e;margin-left:4px">오답 '+wrong+' (복습)</span>':'')
    +(s.answered===s.total&&!wrong?' <span class="cert-badge-perfect">100%</span>':'');
}
function applyAnswer(q,chosen){
  const ans=parseInt(q.dataset.answer,10); const opts=[...q.querySelectorAll('.quiz-opt')];
  q.classList.add('answered');
  if(opts[ans]) opts[ans].classList.add('correct');
  if(chosen!==ans && opts[chosen]) {
    opts[chosen].classList.add('wrong');
    let retryBtn=q.querySelector('.quiz-retry-single');
    if(!retryBtn){
      retryBtn=document.createElement('button');
      retryBtn.className='quiz-retry-single';
      retryBtn.type='button';
      retryBtn.innerHTML='🔄 이 문제 다시 풀기';
      retryBtn.setAttribute('aria-label','이 문제 오답 다시 풀기');
      retryBtn.addEventListener('click',()=>{
        clearQuizQ(q);
        delete quizState[q.dataset.qid];
        LSset('cc_quiz',quizState);
        renderQuizChip(); renderProgress(); syncRetry(q.closest('.quiz')); updCertStat();
      });
      q.querySelector('.quiz-explain')?.insertAdjacentElement('afterend',retryBtn);
    }
  }
}
function clearQuizQ(q){
  q.classList.remove('answered','review-target');
  q.querySelectorAll('.quiz-opt').forEach(o=>o.classList.remove('correct','wrong'));
  q.querySelector('.quiz-retry-single')?.remove();
}
// 한 챕터의 퀴즈 안에 답한 문항이 하나라도 있으면 '다시 풀기' 노출
function syncRetry(quizEl){
  const btn=quizEl.querySelector('.quiz-retry'); if(!btn) return;
  btn.hidden = ![...quizEl.querySelectorAll('.quiz-q')].some(q=>q.dataset.qid in quizState);
}
document.querySelectorAll('.quiz-q').forEach(q=>{
  const id=q.dataset.qid; const opts=[...q.querySelectorAll('.quiz-opt')];
  if(id in quizState) applyAnswer(q,quizState[id]);
  opts.forEach((o,i)=>o.addEventListener('click',()=>{
    if(q.classList.contains('answered')) return;
    quizState[id]=i; LSset('cc_quiz',quizState);
    applyAnswer(q,i); renderQuizChip(); renderProgress(); syncRetry(q.closest('.quiz')); updCertStat(); setTimeout(onScroll,50);
  }));
});
document.querySelectorAll('.quiz').forEach(quizEl=>{
  syncRetry(quizEl);
  quizEl.querySelector('.quiz-retry')?.addEventListener('click',()=>{
    quizEl.querySelectorAll('.quiz-q').forEach(q=>{ delete quizState[q.dataset.qid]; clearQuizQ(q); });
    LSset('cc_quiz',quizState);
    renderQuizChip(); renderProgress(); syncRetry(quizEl); updCertStat();
    quizEl.scrollIntoView({behavior:'smooth',block:'nearest'});
  });
});
renderQuizChip();
quizChip.addEventListener('click',()=>{
  if(!focusFirstWrongQ()){
    document.querySelector('.cert-app')?.scrollIntoView({behavior:'smooth',block:'center'});
  }
});

// ===== 통합 검색 (Ctrl/Cmd+K) =====
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const norm=s=>s.replace(/\s+/g,' ').trim();

// 인덱스: 챕터(kind ch) → 소제목(kind h) → 본문 블록(kind b)
// 본문 블록은 DOM 참조를 들고 있다가, 클릭 시 그 자리로 이동+강조한다.
// 전체 본문을 훑는 작업이라 파싱 시점에 하면 첫 화면이 그만큼 늦어진다.
// 검색은 사용자가 열기 전엔 쓰이지 않으므로 첫 열람 때 한 번만 만든다.
const sIdx=[];
let sIdxReady=false;
function buildSearchIndex(){
  if(sIdxReady) return;
  sIdxReady=true;
  document.querySelectorAll('.chapter').forEach(ch=>{
    const chTitle=norm(ch.querySelector('.ch-title')?.textContent||'');
    const chNum=norm(ch.querySelector('.ch-badge')?.textContent||'').replace('CHAPTER ','');
    sIdx.push({kind:'ch',href:'#'+ch.id,title:chTitle,num:chNum,sub:''});

    let anchor='#'+ch.id, section='';
    const nodes=ch.querySelectorAll('h2[id],h3[id],p,li,td,th,blockquote,pre>code,.quiz-question,.quiz-explain');
    nodes.forEach(el=>{
      if(/^H[23]$/.test(el.tagName)){
        section=norm(el.textContent); anchor='#'+el.id;
        sIdx.push({kind:'h',href:anchor,title:section,num:'',sub:chTitle});
        return;
      }
      // 중첩 블록(li 안의 p 등)은 가장 안쪽만 인덱싱해 중복을 막는다
      if(el.querySelector('p,li,td,th,blockquote,pre>code')) return;
      const text=norm(el.textContent);
      if(text.length<2) return;
      sIdx.push({kind:'b',href:anchor,title:section||chTitle,num:'',sub:chTitle,body:text,el:el});
    });
  });
}
// 브라우저가 한가해지면 미리 만들어 둔다 — 첫 Ctrl+K 가 즉시 열리도록.
// requestIdleCallback 이 없으면(Safari 구버전) 열 때 만들어도 충분히 빠르다.
if(window.requestIdleCallback) requestIdleCallback(buildSearchIndex,{timeout:4000});
const sModal=document.getElementById('searchModal'), sInput=document.getElementById('searchInput'), sRes=document.getElementById('searchResults');
let sSel=0, sList=[];
// 매치 주변만 잘라 <mark>로 강조한 스니펫
function snippet(text,q,pos){
  const pad=52;
  let s=Math.max(0,pos-pad), e=Math.min(text.length,pos+q.length+pad);
  return (s>0?'…':'')+esc(text.slice(s,pos))
    +'<mark>'+esc(text.slice(pos,pos+q.length))+'</mark>'
    +esc(text.slice(pos+q.length,e))+(e<text.length?'…':'');
}
function renderSearch(){
  const q=sInput.value.trim().toLowerCase();
  sSel=0;
  if(!q){
    sList=sIdx.filter(it=>it.kind!=='b').slice(0,40);
    paintSearch(q,sIdx.filter(it=>it.kind!=='b').length);
    return;
  }
  const hits=[];
  for(const it of sIdx){
    const tPos=it.title.toLowerCase().indexOf(q);
    if(it.kind!=='b' && tPos>=0){ hits.push({it,score:it.kind==='ch'?0:1,tPos,bPos:-1}); continue; }
    if(it.kind==='b'){
      const bPos=it.body.toLowerCase().indexOf(q);
      if(bPos>=0) hits.push({it,score:2,tPos:-1,bPos});
    }
  }
  hits.sort((a,b)=>a.score-b.score);          // 문서 순서는 안정 정렬로 유지
  sList=hits.slice(0,40);
  paintSearch(q,hits.length);
}
function paintSearch(q,total){
  if(!sList.length){ sRes.innerHTML='<div class="search-empty">결과 없음</div>'; return; }
  const rows=sList.map((h,i)=>{
    const it=h.it||h, sel=i===0?'sel':'';
    const title=esc(it.title), sub=it.sub?'<span class="r-sub">'+esc(it.sub)+'</span>':'';
    const snip=(h.bPos>=0)?'<span class="r-snip">'+snippet(it.body,q,h.bPos)+'</span>':'';
    return '<a href="'+it.href+'" class="'+sel+'"><span class="r-num">'+esc(it.num||(it.kind==='b'?'¶':'§'))
      +'</span><span><span class="r-title">'+title+sub+'</span>'+snip+'</span></a>';
  }).join('');
  const head=(total>sList.length)?'<div class="search-count">'+total+'건 중 '+sList.length+'건 표시</div>':'';
  sRes.innerHTML=head+rows;
  [...sRes.querySelectorAll('a')].forEach((el,i)=>{ el.addEventListener('click',e=>{e.preventDefault();pick(i);}); el.addEventListener('mousemove',()=>setSel(i)); });
}
function setSel(i){ sSel=i; [...sRes.querySelectorAll('a')].forEach((a,j)=>a.classList.toggle('sel',j===i)); }
function pick(i){
  const h=sList[i]; if(!h) return;
  const it=h.it||h;
  searchPrevFocus=null;                       // 결과로 이동할 땐 검색 버튼으로 포커스를 되돌리지 않는다
  closeSearch();
  navTo(it.href,it.el);                       // 본문 히트면 그 블록으로 직접 이동
  if(it.el) flashWhenSettled(it.el);
}
// 부드러운 스크롤은 거리에 따라 2초 넘게 걸린다 — 멈춘 뒤에 강조해야 눈에 보인다
function flashWhenSettled(el){
  let last=-1, still=0; const t0=performance.now();
  (function tick(){
    const y=window.scrollY;
    if(y===last){ if(++still>=3) return flash(el); } else { still=0; last=y; }
    if(performance.now()-t0>3000) return flash(el);
    requestAnimationFrame(tick);
  })();
}
function flash(el){
  el.classList.remove('hit-flash');
  void el.offsetWidth;                        // 애니메이션 재시작
  el.classList.add('hit-flash');
  setTimeout(()=>el.classList.remove('hit-flash'),1700);
}
let searchPrevFocus=null;
function openSearch(){
  // 법적 고지 모달이 떠 있으면 겹쳐 열지 않고 그쪽을 먼저 닫는다
  if(legalModal.classList.contains('open')) closeLegal();
  searchPrevFocus=document.activeElement;
  buildSearchIndex();                         // 유휴 시간에 못 만들었으면 여기서 만든다
  sModal.classList.add('open'); sInput.value=''; renderSearch(); setTimeout(()=>sInput.focus(),0);
}
function closeSearch(){
  sModal.classList.remove('open');
  if(searchPrevFocus&&searchPrevFocus.focus) searchPrevFocus.focus({preventScroll:true});
  searchPrevFocus=null;
}
sInput.addEventListener('input',renderSearch);
sInput.addEventListener('keydown',e=>{
  if(e.key==='ArrowDown'){e.preventDefault();setSel(Math.min(sSel+1,sList.length-1));sRes.querySelector('a.sel')?.scrollIntoView({block:'nearest'});}
  else if(e.key==='ArrowUp'){e.preventDefault();setSel(Math.max(sSel-1,0));sRes.querySelector('a.sel')?.scrollIntoView({block:'nearest'});}
  else if(e.key==='Enter'){e.preventDefault();pick(sSel);}
});
sModal.addEventListener('click',e=>{ if(e.target===sModal) closeSearch(); });
document.getElementById('searchBtn')?.addEventListener('click',openSearch);
document.getElementById('searchBtnM')?.addEventListener('click',openSearch);
document.addEventListener('keydown',e=>{ if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();openSearch();} });
// Esc 는 문서 전체에서 받는다 — 결과 목록으로 Tab 이동한 뒤에도 닫혀야 하므로
// 입력창 keydown 에 걸어 두면 안 된다
document.addEventListener('keydown',e=>{ if(e.key==='Escape'&&sModal.classList.contains('open')){e.preventDefault();closeSearch();} });

// ===== 수료증 =====
const certApp=document.querySelector('.cert-app');
if(certApp){
  certApp.innerHTML='<div class="cert-form"><input id="certName" type="text" aria-label="수료증에 넣을 이름" placeholder="이름을 입력하세요" maxlength="24" spellcheck="false"><button class="cert-btn" id="certGen" type="button">수료증 생성</button><button class="cert-btn ghost" id="certDl" type="button">PNG 저장</button><button class="cert-btn ghost" id="certShare" type="button">결과 및 링크 복사</button></div><div class="cert-stat" id="certStat"></div><canvas id="certCanvas" width="1200" height="820"></canvas><div class="cert-note" id="certNote"><b>💾 저장 방법</b><br>• <b>PC:</b> <b>PNG 저장</b> 버튼을 누르면 브라우저 <b>다운로드 폴더</b>에 이미지로 저장됩니다. (수료증을 마우스 <b>우클릭 → 이미지를 다른 이름으로 저장</b>도 됩니다.)<br>• <b>모바일:</b> 수료증 이미지를 <b>길게 눌러 「이미지 저장」</b>을 선택하세요. (기기·브라우저에 따라 <b>PNG 저장</b> 버튼도 동작합니다.)</div>';
  const cName=document.getElementById('certName'), cGen=document.getElementById('certGen'), cDl=document.getElementById('certDl'), cShare=document.getElementById('certShare'), cCanvas=document.getElementById('certCanvas'), cStat=document.getElementById('certStat'), cNote=document.getElementById('certNote');
  function roundRect(x,y,w,h,r){const c=cCanvas.getContext('2d');c.beginPath();c.moveTo(x+r,y);c.arcTo(x+w,y,x+w,y+h,r);c.arcTo(x+w,y+h,x,y+h,r);c.arcTo(x,y+h,x,y,r);c.arcTo(x,y,x+w,y,r);c.closePath();}
  function updStat(){
    const s=quizStats(); const pct=s.answered?Math.round(s.correct/s.answered*100):0;
    const wrong=s.answered-s.correct;
    cStat.innerHTML='읽은 챕터 <b>'+readSet.size+'/'+totalCh+'</b> · 퀴즈 정답 <b>'+s.correct+'/'+s.answered+'</b>'+(s.answered?' ('+pct+'%)':'')
      +(s.answered===s.total&&!wrong?' <span class="cert-badge-perfect">🌟 100% 만점 이수</span>':'');
    let revBtn=document.getElementById('certReview');
    if(wrong>0){
      if(!revBtn){
        revBtn=document.createElement('button');
        revBtn.className='cert-btn ghost review';
        revBtn.id='certReview';
        revBtn.type='button';
        revBtn.addEventListener('click',focusFirstWrongQ);
        document.querySelector('.cert-form')?.appendChild(revBtn);
      }
      revBtn.textContent='📝 오답 복습 ('+wrong+'문제)';
      revBtn.style.display='inline-block';
    }else if(revBtn){
      revBtn.style.display='none';
    }
  }
  updCertStat=updStat;
  function draw(){
    const name=cName.value.trim()||'수료자'; const s=quizStats(); const W=1200,H=820; const c=cCanvas.getContext('2d');
    const g=c.createLinearGradient(0,0,W,H); g.addColorStop(0,'#17130f'); g.addColorStop(.55,'#0e0f13'); g.addColorStop(1,'#0b0c10'); c.fillStyle=g; c.fillRect(0,0,W,H);
    const rg=c.createRadialGradient(W*0.8,H*0.15,0,W*0.8,H*0.15,720); rg.addColorStop(0,'rgba(224,122,75,.20)'); rg.addColorStop(1,'rgba(224,122,75,0)'); c.fillStyle=rg; c.fillRect(0,0,W,H);
    c.strokeStyle='#2a2d38'; c.lineWidth=2; roundRect(40,40,W-80,H-80,18); c.stroke();
    c.strokeStyle='#e07a4b'; c.lineWidth=4; c.beginPath(); c.moveTo(58,54); c.lineTo(W-58,54); c.stroke();
    c.lineCap='round'; c.lineJoin='round'; c.strokeStyle='#e07a4b'; c.lineWidth=8;
    c.beginPath(); c.moveTo(W/2-24,92); c.lineTo(W/2-4,110); c.lineTo(W/2-24,128); c.stroke();
    c.fillStyle='#c9a86a'; roundRect(W/2,120,26,8,4); c.fill();
    c.textAlign='center';
    c.fillStyle='#c9a86a'; c.font='600 22px monospace'; c.fillText('C E R T I F I C A T E   O F   C O M P L E T I O N',W/2,190);
    c.fillStyle='#e7e3da'; c.font='800 56px sans-serif'; c.fillText('Claude Code 마스터 클래스',W/2,270);
    c.fillStyle='#a7a396'; c.font='400 25px sans-serif'; c.fillText('아래 수료자가 본 강의 과정을 이수하였음을 증명합니다',W/2,340);
    c.fillStyle='#e07a4b'; c.font='800 74px sans-serif'; c.fillText(name,W/2,455);
    c.strokeStyle='#2a2d38'; c.lineWidth=1; c.beginPath(); c.moveTo(W/2-270,485); c.lineTo(W/2+270,485); c.stroke();
    const pct=s.answered?Math.round(s.correct/s.answered*100):0;
    c.fillStyle='#cbc7ba'; c.font='600 28px sans-serif'; c.fillText(totalCh+'개 챕터 · 퀴즈 정답 '+s.correct+'/'+s.answered+(s.answered?' ('+pct+'%)':''),W/2,560);
    const d=new Date(); const ds=d.getFullYear()+'.'+String(d.getMonth()+1).padStart(2,'0')+'.'+String(d.getDate()).padStart(2,'0');
    c.fillStyle='#7f7c72'; c.font='400 22px monospace'; c.fillText(ds,W/2,660);
    c.fillStyle='#c9a86a'; c.font='700 24px monospace'; c.fillText('제작 · AI_Innovation_Studio',W/2,712);
    c.fillStyle='#7f7c72'; c.font='400 19px monospace'; c.fillText('claude-code-tutorial-ko.vercel.app',W/2,748);
    cCanvas.style.display='block'; cDl.style.display='inline-block'; cShare.style.display='inline-block'; cNote.style.display='block';
  }
  updStat();
  cGen.addEventListener('click',()=>{updStat();draw();});
  cName.addEventListener('keydown',e=>{ if(e.key==='Enter'){updStat();draw();} });
  cDl.addEventListener('click',()=>{ cCanvas.toBlob(bl=>{ const u=URL.createObjectURL(bl); const a=document.createElement('a'); a.href=u; a.download='claude-code-마스터클래스-수료증.png'; document.body.appendChild(a); a.click(); a.remove(); setTimeout(()=>URL.revokeObjectURL(u),1000); }); });
  cShare.addEventListener('click',()=>{
    const name=cName.value.trim()||'수료자'; const s=quizStats();
    const pct=s.answered?Math.round(s.correct/s.answered*100):0;
    const txt='🎓 [Claude Code 마스터 클래스] '+name+'님이 전 과정을 이수하고 수료증을 획득했습니다!\n'
      +'• 학습 진도: '+totalCh+'개 챕터 완독\n'
      +'• 퀴즈 정답: '+s.correct+'/'+s.answered+' ('+pct+'%)\n'
      +'강의 바로가기: https://claude-code-tutorial-ko.vercel.app';
    if(navigator.clipboard&&navigator.clipboard.writeText){
      navigator.clipboard.writeText(txt).then(()=>{
        const orig=cShare.textContent; cShare.textContent='✓ 복사 완료!';
        setTimeout(()=>{ cShare.textContent=orig; },2000);
      }).catch(()=>{ prompt('아래 수료 결과를 복사하세요:',txt); });
    }else{ prompt('아래 수료 결과를 복사하세요:',txt); }
  });
}

// ===== 플레이그라운드 · 터미널 놀이터 =====
const pgt=document.querySelector('.pg-terminal');
if(pgt){
  pgt.innerHTML='<div class="pg-bar"><i></i><i></i><i></i><span>claude — 놀이터</span></div><div class="pg-mission" id="pgMis"></div><div class="pg-out" id="pgOut"></div><div class="pg-inline"><span class="p">❯</span><input id="pgIn" type="text" aria-label="놀이터 터미널 명령 입력" placeholder="/help 를 입력해 보세요" autocomplete="off" spellcheck="false"></div>';
  const out=pgt.querySelector('#pgOut'), inp=pgt.querySelector('#pgIn'), mis=pgt.querySelector('#pgMis');
  const MODELS=['opus','sonnet','haiku','fable'], EFFORTS=['low','medium','high','xhigh','max'];
  // 값은 전부 시뮬레이션이지만 명령의 "역할"은 실제와 맞춘다 — 여기서 잘못 외우면 그대로 굳는다
  const CMDS={
    '/help':()=>['<span class="k">사용 가능한 명령</span>',
      '<span class="k">컨텍스트</span>  /clear · /compact · /context · /rewind · /resume · /export',
      '<span class="k">모델·성능</span>  /model · /effort · /fast · /cost · /usage',
      '<span class="k">설정·확장</span>  /init · /memory · /agents · /mcp · /hooks · /permissions · /config · /add-dir',
      '<span class="k">개발 도구</span>  /review · /pr-comments · /todos · /ide · /vim · /output-style · /statusline',
      '<span class="k">진단·계정</span>  /status · /doctor · /login · /logout · /bug · /terminal-setup · /exit',
      '<span class="dim">아무 문장이나 입력하면 Claude가 작업을 시작합니다(시뮬레이션).</span>'],
    '/clear':()=>{out.innerHTML='';return['<span class="ok">✓ 컨텍스트를 리셋했습니다.</span> 새 대화를 시작합니다.'];},
    '/context':()=>['<span class="k">컨텍스트</span> 42,300 / 1,000,000 토큰 (4%) 사용',
      '<span class="dim">시스템 12.4K · CLAUDE.md 3.1K · 도구 정의 8.8K · 대화 18.0K</span>',
      '여유롭습니다. 길어지면 /compact 로 압축하세요.'],
    '/compact':a=>['<span class="ok">✓ 대화를 요약해 컨텍스트를 확보했습니다.</span> 핵심 결정·미해결 이슈는 보존됩니다.'].concat(
      a?['<span class="dim">요약 지침 반영: “'+esc(a)+'”</span>']:['<span class="dim">/compact 뒤에 문장을 붙이면 “무엇을 남길지” 지정할 수 있습니다.</span>']),
    '/rewind':()=>['<span class="k">되감기</span> 체크포인트 3개 — 코드만 · 대화만 · 둘 다 중에서 고릅니다.','<span class="dim">Esc 를 두 번 눌러도 열립니다.</span>'],
    '/resume':()=>['<span class="k">이전 대화</span> 3건 — 목록에서 골라 그 컨텍스트로 이어서 시작합니다.','<span class="dim">터미널을 껐다 켜도 대화는 남아 있습니다.</span>'],
    '/export':()=>['<span class="ok">✓ 대화를 내보냈습니다.</span> 파일 또는 클립보드로 저장합니다.'],
    '/model':a=>a?['<span class="ok">✓ 모델을 '+esc(a)+' 로 설정</span>했습니다.']
      :['<span class="k">모델</span> opus · sonnet · haiku · fable 중 선택. 예: /model opus'],
    '/effort':a=>a?(EFFORTS.includes(a.toLowerCase())
        ?['<span class="ok">✓ effort '+esc(a)+' 적용.</span> 어려운 코딩·에이전틱 작업엔 xhigh 권장.']
        :['<span class="err">알 수 없는 effort:</span> low·medium·high·xhigh·max 중에서 고르세요.'])
      :['<span class="k">effort</span> 기본 high. 예: /effort xhigh','<span class="dim">응답 길이 레버가 아니라 “얼마나 깊이 생각할지”입니다. 바꾸면 프롬프트 캐시가 무효화됩니다.</span>'],
    '/fast':()=>['<span class="ok">✓ 빠른 모드 ON</span> — Opus를 더 빠르게(프리미엄). 작은 모델로 내려가는 게 아닙니다.'],
    '/cost':()=>['<span class="k">이 세션</span> 입력 128,400 · 출력 34,200 토큰 · 약 $1.49','<span class="dim">캐시 읽기 91,000 토큰이 포함돼 있습니다(입력가의 1/10).</span>'],
    '/usage':()=>['<span class="k">사용량</span> 이번 주 한도의 38% 사용 · 초기화까지 3일'],
    '/init':()=>['<span class="ok">✓ CLAUDE.md 생성됨.</span> 빌드 명령·테스트·규칙을 감지해 시작 파일을 만들었습니다.','<span class="dim">생성된 내용은 반드시 읽고 다듬으세요 — 추측이 섞여 있습니다.</span>'],
    '/memory':()=>['<span class="k">기억</span> MEMORY.md 색인 로드됨. 자동 기억 ON.','<span class="dim">CLAUDE.md 는 “프로젝트의 규칙”, 기억은 “나에 대해 배운 것”입니다.</span>'],
    '/agents':()=>['<span class="k">서브에이전트</span> Explore · Plan · general-purpose(내장)','.claude/agents/ 에 커스텀 정의를 추가할 수 있습니다.','<span class="dim">고출력 작업을 격리하면 메인 컨텍스트에는 요약만 돌아옵니다.</span>'],
    '/mcp':()=>['<span class="k">MCP 서버</span> 연결된 서버 없음. <span class="k">claude mcp add</span> 로 외부 도구를 연결하세요.'],
    '/hooks':()=>['<span class="k">훅</span> 구성된 훅 없음. .claude/settings.json 의 hooks 블록에 정의합니다.','<span class="dim">PreToolUse 는 막을 수 있고, PostToolUse 는 이미 일어난 뒤에 돕습니다.</span>'],
    '/permissions':()=>['<span class="k">권한</span> 현재 <span class="k">auto</span> 모드 — Pro·Max·Team 의 새 세션 기본값(2026-08-14~). Shift+Tab 으로 순환합니다.','<span class="dim">Manual(default) → acceptEdits → plan. 규칙은 allow·ask·deny 세 갈래.</span>'],
    '/config':()=>['<span class="k">설정</span> 테마 · 모델 · 알림 · 자동 업데이트를 이 화면에서 바꿉니다.'],
    '/add-dir':a=>a?['<span class="ok">✓ 작업 디렉터리 추가:</span> '+esc(a)]:['<span class="k">작업 디렉터리</span> 저장소 밖 경로를 세션에 추가합니다. 예: /add-dir ../shared-lib'],
    '/review':()=>['<span class="k">리뷰</span> 변경 diff 를 읽고 문제를 지적합니다.','<span class="dim">근거 없는 지적을 줄이려면 “무엇을 기준으로 볼지”를 함께 주세요.</span>'],
    '/pr-comments':()=>['<span class="k">PR 코멘트</span> 열린 PR 의 리뷰 코멘트를 가져와 대화로 들여옵니다.'],
    '/todos':()=>['<span class="k">할 일</span> ① 인증 미들웨어 작성 <span class="dim">(진행 중)</span>','② 테스트 추가 <span class="dim">(대기)</span>','③ 문서 갱신 <span class="dim">(대기)</span>'],
    '/ide':()=>['<span class="k">IDE</span> 연결된 편집기 없음. VS Code·JetBrains 확장을 설치하면 선택 영역·진단이 함께 전달됩니다.'],
    '/vim':()=>['<span class="ok">✓ vim 모드 ON</span> — 입력창에서 h·j·k·l·Esc 가 동작합니다.'],
    '/output-style':()=>['<span class="k">출력 스타일</span> default · explanatory · learning 중 선택.'],
    '/statusline':()=>['<span class="k">상태줄</span> 모델·브랜치·비용 등을 아래 한 줄에 띄웁니다. 스크립트로 직접 만들 수 있습니다.'],
    '/status':()=>['<span class="k">세션</span> 모델 claude-opus-5-5 · effort high · 권한 default · 정상'],
    '/doctor':()=>['<span class="ok">✓ 설치 정상</span> ripgrep OK · 설정 유효 · 업데이트 없음.'],
    '/login':()=>['<span class="k">로그인</span> 브라우저에서 인증을 마치면 돌아옵니다.'],
    '/logout':()=>['<span class="ok">✓ 로그아웃했습니다.</span>'],
    '/bug':()=>['<span class="k">버그 신고</span> 대화 기록을 첨부해 이슈를 엽니다.'],
    '/terminal-setup':()=>['<span class="ok">✓ Shift+Enter 줄바꿈 키 바인딩을 설치했습니다.</span>'],
    '/exit':()=>['<span class="sys">세션을 종료합니다. (놀이터라 실제로 닫히지는 않습니다)</span>'],
  };
  const ALL=Object.keys(CMDS).sort();
  const ARGV={'/model':MODELS,'/effort':EFFORTS};   // 인자 자리까지 자동완성되는 명령
  function esc(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
  function print(lines,cls){ lines.forEach(l=>{const d=document.createElement('div'); if(cls)d.className=cls; d.innerHTML=l; out.appendChild(d);}); out.scrollTop=out.scrollHeight; }

  // --- 미션: 명령을 "설명으로 읽는" 대신 상황에서 떠올리게 만든다 ---
  const MIS=[
    {t:'컨텍스트가 얼마나 찼는지 확인해 보세요.',ok:c=>c.base==='/context'},
    {t:'대화가 길어졌습니다. 지금까지를 <b>요약해 압축</b>하세요.',ok:c=>c.base==='/compact'},
    {t:'까다로운 리팩터링을 앞뒀습니다. 추론 강도를 <b>xhigh</b> 로 올리세요.',ok:c=>c.base==='/effort'&&c.arg.toLowerCase()==='xhigh'},
    {t:'새 저장소에 붙였습니다. <b>프로젝트 지침 파일</b>을 만드세요.',ok:c=>c.base==='/init'},
    {t:'방금 수정이 잘못됐습니다. <b>체크포인트로 되돌리는</b> 화면을 여세요.',ok:c=>c.base==='/rewind'},
    {t:'이 세션에서 <b>돈이 얼마나 나갔는지</b> 확인하세요.',ok:c=>c.base==='/cost'},
  ];
  let mi=0, misOn=true;
  function misBtn(id,label){ return '<button type="button" id="'+id+'">'+label+'</button>'; }
  function renderMis(){
    mis.className='pg-mission';
    if(!misOn){
      mis.innerHTML='<span class="t">미션 모드가 꺼져 있습니다. 자유롭게 명령을 쳐 보세요.</span>'+misBtn('pgMisOn','미션 켜기');
      mis.querySelector('#pgMisOn').addEventListener('click',()=>{misOn=true;mi=0;renderMis();inp.focus();});
      return;
    }
    if(mi>=MIS.length){
      mis.className='pg-mission clear';
      mis.innerHTML='<span class="n">완료 '+MIS.length+'/'+MIS.length+'</span><span class="t"><b>미션을 모두 끝냈습니다.</b> 이제 /help 로 나머지도 둘러보세요.</span>'+misBtn('pgMisAgain','다시 하기');
      mis.querySelector('#pgMisAgain').addEventListener('click',()=>{mi=0;renderMis();inp.focus();});
      return;
    }
    mis.innerHTML='<span class="n">미션 '+(mi+1)+'/'+MIS.length+'</span><span class="t">'+MIS[mi].t+'</span>'
      +misBtn('pgMisSkip','건너뛰기')+misBtn('pgMisOff','끄기');
    mis.querySelector('#pgMisSkip').addEventListener('click',()=>{mi++;renderMis();inp.focus();});
    mis.querySelector('#pgMisOff').addEventListener('click',()=>{misOn=false;renderMis();inp.focus();});
  }

  function run(cmd){
    cmd=cmd.trim(); if(!cmd) return;
    print(['❯ '+esc(cmd)],'u');
    const parts=cmd.split(/\s+/), base=parts[0].toLowerCase(), arg=parts.slice(1).join(' ');
    if(base[0]==='/'){
      const fn=CMDS[base];
      if(fn) print(fn(arg),'sys');
      else {
        const near=ALL.filter(c=>c.startsWith(base));
        print(['<span class="err">명령을 찾을 수 없습니다:</span> '+esc(base)
          +(near.length?' — 혹시 <span class="k">'+near.slice(0,4).join('</span> · <span class="k">')+'</span>?'
                       :' — <span class="k">/help</span> 를 입력해 보세요.')]);
      }
    } else {
      print(['<span class="sys">Claude가 작업을 시작합니다… (시뮬레이션)</span>',
        '<span class="dim">1) 탐색 — 관련 파일을 찾습니다 (Glob·Grep·Read)</span>',
        '<span class="dim">2) 계획 — 무엇을 어떻게 고칠지 정리합니다</span>',
        '<span class="dim">3) 구현 — Edit·Write 로 코드를 고칩니다</span>',
        '<span class="dim">4) 검증 — 테스트·빌드를 돌려 스스로 확인합니다</span>',
        '<span class="sys">4)가 빠지면 “됐다고 하는데 안 되는” 결과가 나옵니다. 검증 수단을 꼭 쥐여 주세요.</span>']);
    }
    if(misOn&&mi<MIS.length&&MIS[mi].ok({base,arg,cmd})){
      print(['<span class="ok">✓ 미션 '+(mi+1)+' 완료!</span>'],'sys'); mi++; renderMis();
    }
  }

  // --- 히스토리 · 자동완성 ---
  const hist=[]; let hp=0;
  const caretEnd=()=>inp.setSelectionRange(inp.value.length,inp.value.length);
  function lcp(a){ let s=a[0]; a.forEach(x=>{ while(s&&!x.startsWith(s)) s=s.slice(0,-1); }); return s; }
  function complete(){
    const v=inp.value, parts=v.split(/\s+/);
    if(parts.length>1){                       // 인자 자리
      const pool=ARGV[parts[0].toLowerCase()]; if(!pool) return;
      const hit=pool.filter(x=>x.startsWith(parts[1].toLowerCase()));
      if(hit.length===1){ inp.value=parts[0]+' '+hit[0]; caretEnd(); }
      else if(hit.length>1) print(['<span class="dim">'+hit.join('   ')+'</span>']);
      return;
    }
    const hit=ALL.filter(c=>c.startsWith(v.toLowerCase()));
    if(!hit.length) return;
    if(hit.length===1){ inp.value=hit[0]+(ARGV[hit[0]]?' ':''); caretEnd(); return; }
    inp.value=lcp(hit); caretEnd();
    print(['<span class="dim">'+hit.join('   ')+'</span>']);
  }
  inp.addEventListener('keydown',e=>{
    if(e.key==='Enter'){
      const v=inp.value;
      if(v.trim()){ hist.push(v); if(hist.length>50) hist.shift(); }
      hp=hist.length; run(v); inp.value='';
    }
    // Tab 은 슬래시 명령을 치는 중일 때만 가로챈다 — 그래야 키보드로 입력창을 빠져나갈 수 있다
    else if(e.key==='Tab'&&!e.shiftKey&&inp.value.trim()[0]==='/'){ e.preventDefault(); complete(); }
    else if(e.key==='ArrowUp'&&hist.length){ e.preventDefault(); hp=Math.max(0,hp-1); inp.value=hist[hp]; caretEnd(); }
    else if(e.key==='ArrowDown'&&hist.length){ e.preventDefault(); hp=Math.min(hist.length,hp+1); inp.value=hp>=hist.length?'':hist[hp]; caretEnd(); }
    else if((e.key==='l'||e.key==='L')&&(e.ctrlKey||e.metaKey)){ e.preventDefault(); out.innerHTML=''; }
  });
  renderMis();
  print(['<span class="sys">Claude Code 놀이터입니다. <span class="k">/help</span> 로 시작하세요. (학습용 시뮬레이터)</span>']);
  const chips=document.createElement('div'); chips.className='pg-chips';
  ['/help','/context','/compact','/effort xhigh','/cost','/review','/clear'].forEach(c=>{const b=document.createElement('button');b.type='button';b.textContent=c;b.addEventListener('click',()=>{run(c);inp.focus();});chips.appendChild(b);});
  const tip=document.createElement('div'); tip.className='pg-tip';
  tip.innerHTML='<kbd>Tab</kbd> 자동완성 · <kbd>↑</kbd> <kbd>↓</kbd> 명령 히스토리 · <kbd>Ctrl</kbd>+<kbd>L</kbd> 화면 지우기 — 실제 Claude Code에서도 그대로 통합니다.';
  pgt.after(tip); pgt.after(chips);
}

// ===== 플레이그라운드 · 확장 진단 위저드 =====
const pgw=document.querySelector('.pg-wizard');
if(pgw){
  // 결과마다 "그래서 뭘 만들면 되는지"까지 준다 — 추천만 하고 끝나면 실제로 안 해 본다
  const RES={
    claudemd:{t:'CLAUDE.md',d:'매번 다시 설명하게 되는 <strong>사실·규칙</strong>이라면 프로젝트 지침 파일에 담으세요. 짧고 구체적으로(200줄 이하) 유지하는 게 핵심입니다.',href:'#ch5',
      f:'CLAUDE.md',code:'# 프로젝트\n\n## 빌드·테스트\n- 빌드: `pnpm build`\n- 테스트: `pnpm test -- --run` (watch 모드 금지)\n\n## 규칙\n- 새 의존성 추가 전에 먼저 물어볼 것\n- API 응답 타입은 src/types/api.ts 한 곳에서만 정의',
      also:'<b>함께:</b> 지침이 “지켜지면 좋겠다”가 아니라 <b>반드시</b> 지켜져야 한다면 그건 CLAUDE.md가 아니라 훅의 일입니다.'},
    skill:{t:'스킬(Skill)',d:'가끔 필요한 <strong>다단계 절차·도메인 지식</strong>이라면 온디맨드로 로드되는 스킬로. 이름이 곧 슬래시 명령이 됩니다.',href:'#ch8',
      f:'.claude/skills/deploy/SKILL.md',code:'---\nname: deploy\ndescription: 스테이징에 배포한다. "배포", "deploy", "스테이징에 올려" 라고 하면 발동.\n---\n\n1. `pnpm test -- --run` 이 통과하는지 먼저 확인한다.\n2. `pnpm build` 로 빌드한다.\n3. `vercel deploy --prebuilt` 로 올린다.\n4. 배포 URL 을 사용자에게 보고한다.',
      also:'<b>핵심은 description 입니다.</b> 언제 발동할지가 여기 안 적혀 있으면 스킬은 있어도 안 불립니다.'},
    'hook-pre':{t:'훅 — PreToolUse',d:'<strong>일어나기 전에 막아야</strong> 하는 일이라면 PreToolUse 훅입니다. 0이 아닌 종료 코드로 도구 실행 자체를 차단할 수 있습니다.',href:'#ch9',
      f:'.claude/settings.json',code:'{\n  "hooks": {\n    "PreToolUse": [{\n      "matcher": "Bash",\n      "hooks": [{\n        "type": "command",\n        "command": "jq -r \'.tool_input.command\' | grep -qE \'rm -rf|push --force\' && exit 2 || exit 0"\n      }]\n    }]\n  }\n}',
      also:'<b>exit 2 가 차단입니다.</b> exit 0 은 “승인”이 아니라 그냥 통과라서 평소 권한 흐름이 그대로 적용됩니다 — 막을 생각이었다면 종료 코드를 꼭 확인하세요.<br><b>훅과 권한 규칙은 둘 다 살아 있습니다.</b> 훅이 통과시켜도 deny 규칙이 맞으면 막히고, 반대로 exit 2 는 allow 규칙보다 먼저 막습니다.'},
    perm:{t:'권한 규칙 (deny) — 훅 말고',d:'막을 대상이 <strong>명령·경로 목록으로 딱 떨어진다면</strong> 훅을 짤 필요가 없습니다. <code>settings.json</code>의 <code>permissions</code>가 그 일을 합니다.',href:'#ch2',
      f:'.claude/settings.json',code:'{\n  "permissions": {\n    "deny": [\n      "Bash(git push --force *)",\n      "Read(./.env)"\n    ],\n    "ask": [\n      "Bash(git push *)"\n    ]\n  }\n}',
      also:'<b>규칙은 deny → ask → allow 순으로 평가되고, 먼저 맞는 것이 이깁니다</b> — 더 구체적인 규칙이 이기는 게 아닙니다. 그래서 넓은 deny 에 예외를 뚫을 수 없습니다: <code>Bash(aws *)</code>를 막아 두면 <code>Bash(aws s3 ls)</code>를 allow 에 넣어도 막힙니다.<br><b><code>*</code> 앞의 공백도 의미가 있습니다</b> — <code>Bash(ls *)</code>는 <code>lsof</code>를 안 잡지만 <code>Bash(ls*)</code>는 잡습니다.'},
    'hook-post':{t:'훅 — PostToolUse',d:'포맷·린트처럼 <strong>고친 뒤에 매번 정리</strong>돼야 하는 일이라면 PostToolUse 훅입니다. CLAUDE.md의 “조언”과 달리 강제로 실행됩니다.',href:'#ch9',
      f:'.claude/settings.json',code:'{\n  "hooks": {\n    "PostToolUse": [{\n      "matcher": "Edit|Write",\n      "hooks": [{ "type": "command", "command": "jq -r \'.tool_input.file_path\' | xargs npx prettier --write" }]\n    }]\n  }\n}',
      also:'<b>왜 훅인가:</b> “저장할 때 포맷해 줘”를 CLAUDE.md에 적으면 가끔 잊습니다. 훅은 잊지 않습니다.'},
    'sub-builtin':{t:'내장 서브에이전트 (Explore · Plan)',d:'코드 위치 찾기·계획 세우기라면 <strong>이미 있는 것</strong>으로 충분합니다. 탐색 과정의 긴 출력은 격리되고 결론만 메인 대화로 돌아옵니다.',href:'#ch7',
      f:'대화에서 바로',code:'# 위치만 알고 싶을 때\nExplore 에이전트로 결제 재시도 로직이 어디 있는지 찾아줘\n\n# 손대기 전에 설계부터\nPlan 에이전트로 이 마이그레이션 순서를 짜줘',
      also:'<b>주의:</b> 서브에이전트는 결론만 돌려줍니다. 중간 근거가 필요하면 “찾은 파일 경로도 같이 보고해”라고 명시하세요.'},
    'sub-custom':{t:'커스텀 서브에이전트',d:'우리 팀에만 있는 반복 작업이라면 <strong>전용 에이전트</strong>를 정의하세요. 도구·모델·프롬프트를 따로 줄 수 있습니다.',href:'#ch7',
      f:'.claude/agents/test-writer.md',code:'---\nname: test-writer\ndescription: 바뀐 코드에 대한 테스트를 쓴다. 테스트 작성·보강 요청 때 사용.\ntools: Read, Grep, Glob, Edit, Write, Bash\n---\n\n기존 테스트의 스타일과 헬퍼를 먼저 읽고 그 관습을 따른다.\n실패하는 경로를 먼저 쓰고, 통과할 때까지 실제로 돌려 확인한다.',
      also:'<b>tools 를 좁히세요.</b> 넓게 열어 두면 격리해 둔 의미가 옅어집니다.'},
    mcp:{t:'MCP',d:'쓸 만한 CLI가 없는 도구라면 MCP로 직접 연결하세요. OAuth·스키마를 서버가 처리하므로 <strong>인증이 까다로운 SaaS</strong>에 특히 값을 합니다.',href:'#ch10',
      f:'터미널',code:'claude mcp add --transport http linear https://mcp.linear.app/mcp\nclaude mcp list        # 연결 확인\n/mcp                   # 대화 안에서 상태 보기',
      also:'<b>먼저 물어볼 것:</b> 붙일 때마다 도구 정의가 컨텍스트를 먹습니다. 한 달에 한 번 쓰는 서버라면 복붙이 더 쌉니다.'},
    'skill-cli':{t:'CLI + 스킬 (MCP 말고)',d:'그 도구에 이미 CLI가 있다면 <strong>MCP를 붙일 이유가 없습니다</strong>. CLI는 가장 컨텍스트 효율적인 외부 연동이고, 팀의 사용 순서만 스킬로 감싸면 됩니다.',href:'#ch10',
      f:'.claude/skills/issue-fix/SKILL.md',code:'---\nname: issue-fix\ndescription: GitHub 이슈를 받아 고치고 PR 까지 올린다. "이슈 N 고쳐줘" 라고 하면 발동.\n---\n\n1. `gh issue view $ARG --comments` 로 본문과 댓글을 읽는다.\n2. 재현되는 테스트를 먼저 쓴다.\n3. 고치고 `pnpm test -- --run` 으로 통과를 확인한다.\n4. `gh pr create --fill` 로 올리고 본문에 `Closes #$ARG` 를 넣는다.',
      also:'<b>왜 MCP가 아닌가:</b> MCP 서버는 연결돼 있는 동안 도구 정의가 <b>매 세션 컨텍스트에 상주</b>합니다. CLI는 필요할 때 한 줄 실행이고, 스킬 본문도 그때만 로드됩니다. 모르는 CLI라도 “<code>foo --help</code>로 익힌 뒤 …”라고 시키면 됩니다.'},
    memory:{t:'자동 기억',d:'Claude가 여러분의 교정에서 <strong>스스로 배우게</strong> 하고 싶다면 자동 기억이 발견·교정을 축적합니다.',href:'#ch6',
      f:'대화에서 바로',code:'# 방금 알려준 걸 남기게 하기\n이거 기억해 둬 — 이 저장소는 pnpm 만 쓴다, npm 은 lock 파일이 깨진다\n\n# 무엇을 기억하고 있는지 보기\n/memory',
      also:'<b>구분:</b> 저장소를 읽으면 알 수 있는 사실은 기억할 가치가 없습니다. “왜 그렇게 정했는지”가 남길 값입니다.'},
  };
  const QS={
    start:{q:'지금 상황에 가장 가까운 것은?',opts:[
      ['같은 지시를 매번 반복해서 입력한다','q:repeat'],
      ['특정 작업을 한 번에 실행할 바로가기가 필요하다','r:skill'],
      ['어떤 동작이 무조건 매번 일어나야 한다(포맷·차단 등)','q:always'],
      ['탐색·테스트 출력이 많아 메인 대화가 지저분해진다','q:noisy'],
      ['다른 도구(이슈·DB·디자인)의 데이터를 자꾸 복붙한다','q:external'],
      ['Claude가 내 교정에서 스스로 배우면 좋겠다','r:memory'],
    ]},
    repeat:{q:'그 반복되는 내용은 어느 쪽에 가깝나요?',opts:[
      ['항상 지켜야 할 사실·규칙(빌드 명령·코드 스타일 등)','r:claudemd'],
      ['여러 단계로 이뤄진 절차(배포·이슈 수정 루틴 등)','r:skill'],
    ]},
    always:{q:'그 동작은 언제 일어나야 하나요?',opts:[
      ['위험한 일이 벌어지기 <b>전에 막아야</b> 한다','q:block'],
      ['파일을 고친 <b>뒤에 정리</b>돼야 한다(포맷·린트)','r:hook-post'],
    ]},
    // 차단은 훅부터 떠올리지만, 규칙으로 적을 수 있으면 권한 설정이 먼저다
    block:{q:'막을 대상을 <b>규칙으로 적을 수 있나요?</b>',opts:[
      ['명령·경로 목록으로 딱 떨어진다(<code>git push --force</code>, <code>.env</code> 읽기 등)','r:perm'],
      ['내용을 봐야 판단할 수 있다(명령 안의 플래그 조합·파일 내용 등)','r:hook-pre'],
    ]},
    noisy:{q:'그 시끄러운 작업은 어떤 종류인가요?',opts:[
      ['코드 위치 찾기·작업 계획 세우기','r:sub-builtin'],
      ['우리 팀에만 있는 반복 작업(테스트 작성·마이그레이션 등)','r:sub-custom'],
    ]},
    // MCP 로 직행하지 않는다 — 여기서 갈리는 두 질문이 실제로 가장 많이 헷갈리는 지점이다
    external:{q:'그 도구로 하려는 일은 어느 쪽에 가깝나요?',opts:[
      ['최신 <b>데이터를 읽어 와서</b> 작업에 쓰고 싶다(이슈 내용·DB 스키마·디자인 스펙)','q:ext-cli'],
      ['데이터보다, 그 도구를 다루는 <b>우리 팀의 순서</b>를 매번 설명하는 게 문제다','r:skill'],
    ]},
    'ext-cli':{q:'그 도구에 쓸 만한 CLI가 이미 있나요?',opts:[
      ['있다 — <code>gh</code>·<code>aws</code>·<code>psql</code>처럼 터미널에서 다 된다','r:skill-cli'],
      ['없다 / OAuth·스키마가 복잡해 터미널로 다루기 번거롭다','r:mcp'],
    ]},
  };
  // 최대 질문 수는 분기 그래프에서 재서 쓴다 — 가지를 늘릴 때 "최대 N" 표시가 따로 틀어지지 않게
  const MAXQ=(function depth(k){return 1+Math.max(0,...QS[k].opts.filter(o=>o[1].slice(0,2)==='q:').map(o=>depth(o[1].slice(2))));})('start');
  function esc2(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
  let path=['start'];     // 뒤로 가기용 — 답을 바꾸려고 처음부터 다시 하게 만들지 않는다
  function renderQ(key){
    const Q=QS[key];
    pgw.innerHTML='<div class="pg-step">질문 '+path.length+' / 최대 '+MAXQ+'</div><div class="pg-q">'+Q.q+'</div><div class="pg-opts"></div><div class="pg-nav"></div>';
    const box=pgw.querySelector('.pg-opts');
    Q.opts.forEach(([label,next])=>{
      const b=document.createElement('button'); b.type='button'; b.innerHTML=label;
      b.addEventListener('click',()=>{
        if(next.slice(0,2)==='q:'){ path.push(next.slice(2)); renderQ(next.slice(2)); }
        else showRes(next.slice(2));
      });
      box.appendChild(b);
    });
    if(path.length>1) addNav([['뒤로',()=>{ path.pop(); renderQ(path[path.length-1]); }]]);
  }
  function addNav(items){
    const nav=pgw.querySelector('.pg-nav');
    items.forEach(([label,fn])=>{const b=document.createElement('button');b.type='button';b.textContent=label;b.addEventListener('click',fn);nav.appendChild(b);});
  }
  function showRes(key){
    const r=RES[key];
    pgw.innerHTML='<div class="pg-result"><span class="tag">추천</span><h4>'+r.t+'</h4><p>'+r.d+'</p>'
      +'<div class="pg-step">'+esc2(r.f)+'</div>'
      +'<div class="pg-code"></div>'
      +'<div class="pg-also">'+r.also+'</div>'
      +'<a href="'+r.href+'">해당 챕터로 →</a><div class="pg-nav"></div></div>';
    // 코드 블록은 문자열이 아니라 DOM 으로 만든다 — 소스에 </pre> 리터럴이 들어가면
    // prerender.mjs 의 mermaid 수집 정규식이 위쪽 주석의 <pre class="mermaid"> 와 짝지어
    // 스크립트 전체를 도표로 착각한다.
    const pre=document.createElement('pre'), code=document.createElement('code');
    code.textContent=r.code; pre.appendChild(code);
    pgw.querySelector('.pg-code').replaceWith(pre);
    addNav([
      ['뒤로',()=>renderQ(path[path.length-1])],
      ['처음부터 다시',()=>{ path=['start']; renderQ('start'); }],
    ]);
    const link=pgw.querySelector('.pg-result a'); link.addEventListener('click',e=>{e.preventDefault(); navTo(link.getAttribute('href'));});
    // 복사 버튼 일괄 부착은 이 위젯이 그려지기 전에 이미 끝났으므로 여기서 직접 단다
    const btn=document.createElement('button');
    btn.className='copy-btn'; btn.type='button'; btn.textContent='복사';
    btn.addEventListener('click',async()=>{
      try{await navigator.clipboard.writeText(r.code);}catch(_){}
      btn.textContent='✓ 복사됨'; btn.classList.add('done');
      setTimeout(()=>{btn.textContent='복사';btn.classList.remove('done');},1400);
    });
    pre.appendChild(btn);
  }
  renderQ('start');
}

// ===== 플레이그라운드 · 비용 계산기 =====
const pgc=document.querySelector('.pg-cost');
if(pgc){
  const KRW=1380; // 대략 환율(달러당)
  const M={ // [입력$, 출력$, 이름, 한줄 설명, 캐시요율(생략 시 0.1)]
    'claude-haiku-4-5':[1,5,'Haiku 4.5','가볍고 빠름 · 가장 저렴',0.1],
    'claude-sonnet-5-5':[2,10,'Sonnet 5.5','속도 30% 향상 · 실무 표준',0.1],
    'claude-sonnet-5':[2,10,'Sonnet 5','이전 세대 실무형',0.1],
    'claude-opus-5-5':[4,20,'Opus 5.5','최신 플래그십 · 코딩 최강',0.05],
    'claude-opus-5':[5,25,'Opus 5','이전 세대 플래그십',0.1],
    'claude-fable-5-1':[10,50,'Fable 5.1','최고 지능 · 캐시 $0.25',0.025],
  };
  const CACHE_READ=0.1, BATCH=0.5;   // 캐시 읽기는 기본 1/10, 배치 API 는 50% 할인 (Opus 5.5는 $0.20/M = 0.05, Fable 5.1은 $0.25/M = 0.025)
  const PLANS=[ // [월 정액$, 이름, 한 줄 설명] — 공식 요금제(claude.com/pricing) 기준
    [20,'Pro','개인 · 가벼운 코딩'],
    [100,'Max 5x','Pro의 5배 사용량'],
    [200,'Max 20x','Pro의 20배 · 하루 종일'],
  ];
  const P={ // 시나리오 프리셋: [입력토큰, 출력토큰, 하루 횟수, 캐시히트%]
    '💬 가벼운 질문':[500,300,20,0], '🔧 코드 리뷰':[4000,1200,15,40],
    '📄 긴 문서 작업':[20000,4000,8,60], '🤖 에이전트 자동화':[60000,6000,40,80],
  };
  pgc.innerHTML=
    '<div class="presets" id="ccPre"></div>'+
    // 시각적 라벨(.lab)은 <label for>로 묶기 어려운 구조라 aria-label 로 접근 이름을 준다.
    '<div class="fld"><div class="lab"><b>① 어떤 모델을 쓸까요?</b></div><select id="ccModel" aria-label="모델"></select></div>'+
    '<div class="fld"><div class="lab"><b>② 하루에 몇 번 쓸까요?</b><span class="val" id="ccReqV"></span></div><input id="ccReq" aria-label="하루 사용 횟수" type="range" min="1" max="200" value="20"></div>'+
    '<div class="fld"><div class="lab"><b>③ 내가 보내는 양 (입력)</b><span class="val" id="ccInV"></span></div><input id="ccIn" aria-label="입력 토큰 수" type="range" min="200" max="80000" step="200" value="4000"></div>'+
    '<div class="fld"><div class="lab"><b>④ Claude 답변 양 (출력)</b><span class="val" id="ccOutV"></span></div><input id="ccOut" aria-label="출력 토큰 수" type="range" min="100" max="12000" step="100" value="1000"></div>'+
    '<div class="fld"><div class="lab"><b>⑤ 입력 중 캐시로 재사용되는 비율</b><span class="val" id="ccHitV"></span></div><input id="ccHit" aria-label="프롬프트 캐시 히트 비율" type="range" min="0" max="90" step="5" value="0"></div>'+
    '<div class="toggles"><label><input id="ccBatch" type="checkbox">배치 API로 보내기 <span class="val">−50%</span></label></div>'+
    '<div class="out"><div class="krw" id="ccKrw">₩0</div><div class="usd" id="ccUsd"></div><div class="brk" id="ccBrk"></div><div class="note" id="ccNote"></div></div>'+
    '<div class="pg-cmp"><div class="h">같은 조건에서 모델만 바꾸면 — 하루 비용</div><div id="ccCmp"></div>'+
    '<div class="cav">같은 <b>토큰 수</b>로 비교한 값입니다. 실제로는 Opus 4.7부터 도입된 새 토크나이저를 쓰는 '
    +'<b>Fable 5.1·Opus 5.5·Sonnet 5.5·Opus 5·Sonnet 5</b>가 같은 텍스트를 약 <b>30% 더 많은 토큰</b>으로 셉니다 — '
    +'옛 토크나이저인 <b>Haiku 4.5</b>와 나란히 놓으면 위쪽 모델들이 그만큼 싸 보인다는 뜻입니다.</div></div>'+
    '<div class="pg-plan"><div class="h">요금제(정액)로 쓰면? — 한 달 30일 환산 비교</div><div id="ccPlan"></div>'+
    '<div class="sum" id="ccPlanSum"></div><div class="cav" id="ccPlanCav"></div></div>';
  const sel=pgc.querySelector('#ccModel');
  Object.entries(M).forEach(([id,v])=>{const o=document.createElement('option');o.value=id;o.textContent=v[2]+' — '+v[3];sel.appendChild(o);});
  sel.value='claude-opus-5-5';
  const req=pgc.querySelector('#ccReq'), ti=pgc.querySelector('#ccIn'), to=pgc.querySelector('#ccOut'),
        hit=pgc.querySelector('#ccHit'), batch=pgc.querySelector('#ccBatch'), pre=pgc.querySelector('#ccPre'), cmp=pgc.querySelector('#ccCmp'),
        plan=pgc.querySelector('#ccPlan');
  const chars=t=>'약 '+Math.round(t*1.5).toLocaleString()+'자';   // 대략 한글 글자수
  const won=v=>'₩'+Math.round(v*KRW).toLocaleString();
  // 요청 1건 값. 모델별 캐시 요율(m[4]) 적용, 없으면 기본 CACHE_READ(0.1)
  function perReq(m,i,o,h,b){
    const cr = (m[4] !== undefined) ? m[4] : CACHE_READ;
    const p=(i*(1-h)/1e6*m[0])+(i*h/1e6*m[0]*cr)+(o/1e6*m[1]);
    return b?p*BATCH:p;
  }
  function calc(){
    const m=M[sel.value], n=+req.value, i=+ti.value, o=+to.value, h=+hit.value/100, b=batch.checked;
    pgc.querySelector('#ccReqV').textContent=n+'회 / 일';
    pgc.querySelector('#ccInV').textContent=chars(i);
    pgc.querySelector('#ccOutV').textContent=chars(o);
    pgc.querySelector('#ccHitV').textContent=h?Math.round(h*100)+'% 캐시 적중':'캐싱 없음';
    const per=perReq(m,i,o,h,b), day=per*n, base=perReq(m,i,o,0,false)*n;
    pgc.querySelector('#ccKrw').textContent='하루 약 '+won(day);
    pgc.querySelector('#ccUsd').textContent='≈ $'+day.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2})+' / 일';
    let brk='요청 1건당 <b>약 '+won(per)+'</b> · 한 달(30일) <b>약 '+won(day*30)+'</b>';
    if(day<base-1e-9) brk+='<br><span class="save">↓ 캐싱·배치로 '+Math.round((1-day/base)*100)+'% 절감 (원가 '+won(base)+'/일)</span>';
    pgc.querySelector('#ccBrk').innerHTML=brk;
    pgc.querySelector('#ccNote').innerHTML='캐시에 <b>처음 쓸 때</b>는 입력가의 1.25배가 붙습니다 — 같은 접두사를 여러 번 재사용할 때만 이득입니다.'
      +'<br>배치 API는 최대 24시간 안에 처리되는 <b>비동기</b> 방식이라 대화형 작업에는 못 씁니다.'
      +'<br>(환율 약 ₩'+KRW.toLocaleString()+' 가정, 토큰→글자수는 대략치)';
    // 모델 비교 — 지금 설정 그대로 4개를 나란히 재 본다
    const rows=Object.entries(M).map(([id,mm])=>[id,mm,perReq(mm,i,o,h,b)*n]);
    const max=Math.max(...rows.map(r=>r[2]))||1;
    cmp.innerHTML=rows.map(([id,mm,d])=>'<div class="row'+(id===sel.value?' on':'')+'">'
      +'<span class="nm">'+mm[2]+'</span>'
      +'<span class="bar"><i style="width:'+(d/max*100).toFixed(1)+'%"></i></span>'
      +'<span class="amt">'+won(d)+'</span></div>').join('');
    // 요금제 비교 — 정액 요금제와 종량 과금 중 어느 쪽이 싼지. 금액이 아니라 "방향"이 요점이다.
    const month=day*30;
    plan.innerHTML=PLANS.map(([usd,nm,desc])=>{
      const gap=month-usd, win=gap>0;   // 종량이 더 비싸면 = 요금제가 이득
      return '<div class="row'+(win?' win':'')+'">'
        +'<span class="nm">'+nm+'<i>'+desc+'</i></span>'
        +'<span class="amt">'+won(usd)+' / 월</span>'
        +'<span class="verdict">'+(win?'요금제가 '+won(gap)+' 저렴':'종량제가 '+won(-gap)+' 저렴')+'</span>'
        +'</div>';
    }).join('');
    pgc.querySelector('#ccPlanSum').innerHTML='지금 설정이면 종량 과금은 한 달 <b>'+won(month)+'</b>입니다. '
      +'하루 <b>'+won(PLANS[0][0]/30)+'</b>을 넘게 쓰면 Pro가, <b>'+won(PLANS[1][0]/30)+'</b>을 넘으면 Max 5x가 이득으로 넘어갑니다.';
    pgc.querySelector('#ccPlanCav').innerHTML='다만 <b>둘은 같은 것을 사는 게 아닙니다.</b> '
      +'요금제 한도는 금액이 아니라 <b>사용량 창</b>(5시간 롤링 + 주간 한도)이고 Claude 앱과 Claude Code가 그 한도를 나눠 씁니다 — 위 환산은 어림값입니다.'
      +'<br>요금제는 <b>내가 도구를 쓰는</b> 값이고, <b>내 서비스에 Claude를 붙이는</b> 것은 종량제(API)로만 됩니다. 그래서 보통 둘 중 하나가 아니라 둘 다 씁니다.'
      +'<br>참고로 공식 문서가 밝힌 팀 배포 실측은 개발자 1인당 <b>활동한 날 기준 하루 약 $13 · 한 달 $150~250</b>입니다(90%가 하루 $30 미만).';
  }
  Object.entries(P).forEach(([name,[pi,po,pn,ph]])=>{const b=document.createElement('button');b.type='button';b.textContent=name;b.addEventListener('click',()=>{ti.value=pi;to.value=po;req.value=pn;hit.value=ph;[...pre.children].forEach(c=>c.classList.remove('on'));b.classList.add('on');calc();});pre.appendChild(b);});
  [sel,req,ti,to,hit,batch].forEach(e=>e.addEventListener('input',()=>{[...pre.children].forEach(c=>c.classList.remove('on'));calc();}));
  calc();
}

// ===== 플레이그라운드 · CLAUDE.md 검사기 =====
// 규칙은 5장의 ✅/❌ 표와 작성 지침을 기계로 옮긴 것이다. 문구를 고칠 땐 5장과 대조할 것 —
// 여기서만 다른 것을 가르치면 진단기 때처럼 강의와 위젯이 어긋난다.
const pgl=document.querySelector('.pg-lint');
if(pgl){
  const GOAL=200;             // 5장 권장: 파일당 200줄 이하
  const CHARS_PER_TOK=1.5;    // 한글 기준 어림치 — 비용 계산기와 같은 가정
  const RULES=[
    {k:'cut',re:/깨끗한 코드|깨끗하게|좋은 코드|가독성 (있게|좋게)|모범 사례|best practice|clean code|효율적으로 (짜|작성)|버그 없이|꼼꼼히/i,
      why:'<b>자명한 지침</b> — 지워도 Claude가 실수하지 않습니다.'},
    {k:'fix',re:/(^|[\s"'`([])(잘|적절히|가능하면|되도록|알아서|최대한|신경 써서)([\s"'`)\]]|$)/,
      why:'<b>검증할 수 없는 표현</b> — 수치·명령으로 바꾸세요(예: "2칸 들여쓰기를 쓴다").'},
    {k:'cut',re:/^\s*[-*]?\s*`?[\w./-]+\.(ts|tsx|js|jsx|py|go|rs|java|rb|php|c|cpp|h|css|html)`?\s*[:：—-]/,
      why:'<b>파일별 코드베이스 설명</b> — 코드를 읽으면 알 수 있는 것은 빼세요.'},
    {k:'info',re:/(반드시|절대|무조건)/,
      why:'강조는 준수율을 올리지만, <b>정말 매번 실행돼야 하는 규칙</b>이라면 조언에 불과한 CLAUDE.md 대신 훅으로 강제하세요.'},
    {k:'info',re:/^\s*@[\w./-]+\s*$/,
      why:'<b>임포트한 파일의 내용도 그대로 컨텍스트에 들어옵니다</b> — 임포트 대상의 크기도 같이 세세요.'},
  ];
  const KIND={cut:'지울 것',fix:'고칠 것',info:'참고'};
  const SAMPLES={
    '📄 나쁜 예 불러오기':'# 프로젝트 지침\n\n- 깨끗한 코드를 작성하라\n- 가독성 좋게 짜고 커밋 메시지도 적절히 작성한다\n'
      +'- 테스트는 가능하면 작성한다\n- 반드시 lint를 통과시켜야 한다\n\n# 코드베이스\n\n'
      +'- src/api/client.ts: API 호출을 담당하는 파일\n- src/utils/date.ts: 날짜 포맷 유틸\n- src/hooks/useAuth.ts: 인증 훅\n',
    '✅ 좋은 예 불러오기':'# 빌드 · 테스트\n\n- 빌드: `pnpm build` (Node 20 필요)\n- 테스트 1개만: `pnpm test -- -t "이름"`\n'
      +'- 커밋 전 `pnpm lint --fix`\n\n# 코드 스타일\n\n- 들여쓰기 2칸, 세미콜론 없음\n- 날짜는 UTC로 저장하고 표시할 때만 변환\n\n'
      +'# 워크플로\n\nIMPORTANT: 마이그레이션 파일은 직접 고치지 말고 `pnpm db:gen`으로 생성한다\n',
  };
  pgl.innerHTML='<div class="presets" id="clPre"></div>'
    +'<textarea id="clIn" aria-label="검사할 CLAUDE.md 내용" spellcheck="false" '
    +'placeholder="여기에 CLAUDE.md 내용을 붙여 넣으세요 — 위 버튼으로 예시를 불러올 수도 있습니다."></textarea>'
    +'<div class="gauge"><div class="lab"><b>파일 크기</b><span class="val" id="clSize"></span></div>'
    +'<div class="bar"><i id="clBar"></i></div></div>'
    +'<div class="finds" id="clFinds"></div><div class="sum" id="clSum"></div>'
    +'<div class="cav">규칙은 5장의 ✅/❌ 표를 기계로 옮긴 <b>어림 검사</b>입니다 — 걸리지 않았다고 좋은 지침은 아닙니다. '
    +'최종 판단은 언제나 <b>"이 줄을 지우면 Claude가 실수하게 되는가?"</b>입니다.</div>';
  const ta=pgl.querySelector('#clIn'), pre=pgl.querySelector('#clPre');
  const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  function lint(){
    const text=ta.value, lines=text?text.split('\n'):[];   // 빈 문자열도 split 하면 1줄이 된다
    const chars=text.replace(/\s/g,'').length;
    const toks=Math.round(chars/CHARS_PER_TOK);
    pgl.querySelector('#clSize').textContent=lines.length+'줄 · 약 '+toks.toLocaleString()+' 토큰';
    const bar=pgl.querySelector('#clBar'), pctRaw=lines.length/GOAL*100;
    bar.style.width=Math.min(100,pctRaw).toFixed(1)+'%';
    bar.classList.toggle('over',lines.length>GOAL);
    // 코드 블록 안은 지침이 아니라 예시다 — 규칙을 걸면 잡음만 생긴다
    const finds=[]; let fence=false;
    lines.forEach((ln,i)=>{
      if(/^\s*```/.test(ln)){fence=!fence;return;}
      if(fence||!ln.trim())return;
      for(const r of RULES) if(r.re.test(ln)){finds.push({n:i+1,ln:ln.trim(),k:r.k,why:r.why});break;}
    });
    const hasEmph=/IMPORTANT|YOU MUST/.test(text);
    pgl.querySelector('#clFinds').innerHTML=finds.map(f=>'<div class="f '+f.k+'">'
      +'<div class="hd"><span class="kind">'+KIND[f.k]+'</span><span class="ln">'+f.n+'행</span></div>'
      +'<div class="src">'+esc(f.ln.length>90?f.ln.slice(0,90)+'…':f.ln)+'</div>'
      +'<div class="why">'+f.why+'</div></div>').join('');
    const cut=finds.filter(f=>f.k==='cut').length, fix=finds.filter(f=>f.k==='fix').length;
    let sum;
    if(!text.trim()) sum='내용을 붙여 넣으면 줄 단위로 검사합니다.';
    else if(!cut&&!fix) sum='<span class="good">지울 줄이 안 보입니다.</span> 남은 것은 크기 관리입니다 — '
      +(lines.length>GOAL?'<b>'+GOAL+'줄을 넘었으니</b> 주제별로 쪼개거나 가끔 쓰는 내용은 스킬로 옮기세요.':'현재 <b>'+lines.length+'줄</b>로 목표('+GOAL+'줄) 안입니다.');
    else{
      sum='<b>지울 수 있는 줄 '+cut+'개</b>'+(fix?' · <b>고칠 줄 '+fix+'개</b>':'')+' · 남길 '+(lines.length-cut)+'줄.';
      if(cut) sum+=' 지우면 약 <b>'+Math.round(cut/Math.max(1,lines.length)*toks).toLocaleString()+' 토큰</b>이 매 세션 돌아옵니다.';
    }
    if(text.trim()&&!hasEmph) sum+='<br>잘 안 지켜지는 규칙이 있다면 <b>IMPORTANT</b>나 <b>YOU MUST</b>로 강조하면 준수율이 오릅니다.';
    pgl.querySelector('#clSum').innerHTML=sum;
  }
  Object.entries(SAMPLES).forEach(([name,body])=>{
    const b=document.createElement('button');b.type='button';b.textContent=name;
    b.addEventListener('click',()=>{ta.value=body;[...pre.children].forEach(c=>c.classList.remove('on'));b.classList.add('on');lint();});
    pre.appendChild(b);
  });
  const clr=document.createElement('button');clr.type='button';clr.textContent='🧹 지우기';
  clr.addEventListener('click',()=>{ta.value='';[...pre.children].forEach(c=>c.classList.remove('on'));lint();});
  pre.appendChild(clr);
  ta.addEventListener('input',()=>{[...pre.children].forEach(c=>c.classList.remove('on'));lint();});
  lint();
}

// ===== 플레이그라운드 · 프롬프트 튜너 (Opus 5.5 · Sonnet 5.5 · Fable 5.1) =====
// 규칙은 14장의 Opus 5.5 플레이북 + Sonnet 5.5 공식 가이드 + Fable 5.1 공식 지침을 검사기로 옮긴 것이다.
const pgpt=document.querySelector('.pg-prompt');
if(pgpt){
  const CHARS_PER_TOK=1.5;
  const P_RULES=[
    {k:'cut',re:/(반드시\s*)?(모든\s*)?(결과|코드|작업)(를|을)?\s*(재?검증|재검토|다시\s*확인|더블\s*체크|스스로\s*검증)/i,
      why:'<b>과잉 검증 지시</b> — 최신 모델(Opus 5.5·Sonnet 5.5·Fable 5.1)은 스스로 검증 루프를 돕니다. "다시 확인하라"는 지시는 과잉 검증과 토큰 낭비만 부릅니다([14장 1부](#ch14)).',
      fix:s=>s.replace(/(반드시\s*)?(모든\s*)?(결과|코드|작업)(를|을)?\s*(재?검증|재검토|다시\s*확인|더블\s*체크|스스로\s*검증)[^.\n]*[.\n]?/gi,'')},
    {k:'warn',re:/(사고|생각|thinking)(을|를)?\s*(끄|중단|생략|하지\s*마|off)/i,
      why:'<b>thinking 비활성화 위험</b> — 사고를 끄면 XML 태그 누수 및 도구 호출 오류가 발생합니다. 끄지 말고 effort를 low로 낮추거나 between_tools를 활용하세요([14장 1부·3부](#ch14)).',
      fix:s=>s.replace(/(사고|생각|thinking)(을|를)?\s*(끄|중단|생략|하지\s*마|off)[^.\n]*[.\n]?/gi,'effort를 low로 낮춰 비용을 통제하고 thinking은 유지하세요.\n')},
    {k:'add',re:/(순서대로|차례대로|하나씩\s*읽고|파일\s*\d+개)/i,
      why:'<b>병렬 도구 호출 넛지 권장</b> — 독립적인 파일 읽기나 탐색은 병렬로 동시 실행하도록 안내하면 응답 대기 시간이 대폭 줄어듭니다([14장 4부 2번](#ch14)).',
      fix:s=>s+'\nTip: 독립적인 파일 읽기나 검색 도구는 가능한 한 병렬로 동시에 호출하세요.'},
    {k:'add',re:/(전체\s*리팩토링|알아서|에이전트\s*루프|끝까지\s*수행)/i,
      why:'<b>간결한 진행 상태 공유 지침</b> — 긴 자율 루프에서 "주요 단계마다 1~2줄로 진행 상황을 공유하라"를 명시하면 중도 개입과 침묵을 막습니다([14장 3부·4부](#ch14)).',
      fix:s=>s+'\n각 마일스톤 완료 시 1~2줄의 간결한 진행 상황을 사용자에게 보고하세요.'},
    {k:'cut',re:/(파일\s*전체(를|를\s*다시)?\s*(작성|생성|출력|써줘)|전체\s*코드)/i,
      why:'<b>전체 파일 재작성 지양</b> — 변경된 함수/블록만 타겟 편집(Search/Replace)하도록 명시해야 컨텍스트 낭비와 오류를 막습니다([14장 4부 4번](#ch14)).',
      fix:s=>s.replace(/(파일\s*전체(를|를\s*다시)?\s*(작성|생성|출력|써줘)|전체\s*코드)/gi,'변경된 특정 함수 및 블록만 타겟 수정')},
    {k:'opt',re:/(자세히|상세히|친절하게|초보자도\s*알기\s*쉽게|풍부하게)/i,
      why:'<b>장황함 유발 표현</b> — 최신 모델은 기본 서술이 충분히 풍부합니다. 불필요한 비유를 빼고 밀도 높은 간결한 답변을 요구하세요([14장 1부 1번](#ch14)).',
      fix:s=>s.replace(/(자세히|상세히|친절하게|초보자도\s*알기\s*쉽게|풍부하게)/gi,'간결하고 밀도 높은 핵심 위주로')}
  ];
  const P_KIND={cut:'과잉 지시 제거',add:'지침 보강 권장',warn:'품질 위험 주의',opt:'장황 완화',good:'최적'};
  const P_SAMPLES={
    '⚠️ 과잉 검증 & 장황형':'기존 코드를 모두 분석한 뒤 파일 전체를 다시 작성해줘. 답변은 초보자도 알기 쉽게 아주 상세히 설명하고, 모든 작업이 끝나면 스스로 코드를 재검증하고 확인해줘.',
    '⚠️ 도구 병렬 누락':'src/auth.ts 읽고 난 뒤 순서대로 src/user.ts랑 src/session.ts도 하나씩 읽고 오류를 찾아줘.',
    '⚠️ 에이전트 진행 침묵':'이 프로젝트의 전체 리팩토링 작업을 에이전트 루프로 알아서 끝까지 수행해줘. thinking은 끄고 돌려.',
    '✨ 최적화 Fable 5.1 예시':'목표: src/api/client.ts 내 timeout 재시도 로직 추가.\n- 독립적인 파일 읽기·검색 도구는 병렬로 호출하세요.\n- 변경이 필요한 함수 블록만 타겟 편집(Search/Replace)하세요.\n- 각 마일스톤 완료 시 1줄로 간결한 진행 상황을 보고하세요.\n- 불필요한 수식어 없이 밀도 높은 핵심 설명만 제공하세요.'
  };

  pgpt.innerHTML='<div class="presets" id="cpPre"></div>'
    +'<div class="fld-row">'
    +'<label><b>대상 모델:</b> <select id="cpModel" aria-label="튜닝 대상 모델">'
    +'<option value="opus-5-5">Claude Opus 5.5 (최신 플래그십 코딩 표준)</option>'
    +'<option value="sonnet-5-5">Claude Sonnet 5.5 (고속 코딩 · 실무 표준)</option>'
    +'<option value="fable-5-1">Claude Fable 5.1 (최고 지능 프런티어)</option>'
    +'<option value="opus-5">Claude Opus 5 (이전 세대 플래그십)</option>'
    +'</select></label>'
    +'</div>'
    +'<textarea id="cpIn" aria-label="튜닝할 프롬프트 내용" spellcheck="false" placeholder="프롬프트를 입력하거나 위 버튼으로 샘플을 불러오세요. 최신 모델(Opus 5.5·Sonnet 5.5·Fable 5.1) 실전 지침 기반으로 즉시 분석합니다."></textarea>'
    +'<div class="gauge"><div class="lab"><b>프롬프트 분석</b><span class="val" id="cpStatus"></span></div></div>'
    +'<div class="finds" id="cpFinds"></div>'
    +'<div class="tuned-wrap" id="cpTunedWrap" style="display:none">'
    +'<div class="tuned-hd"><b>🪄 추천 튜닝 프롬프트:</b><button type="button" class="copy-btn" id="cpCopyBtn">📋 프롬프트 복사</button></div>'
    +'<div class="tuned-box" id="cpTunedBox"></div>'
    +'</div>'
    +'<div class="cav">14장 공식 프롬프트 가이드(Opus 5.5 플레이북 + Sonnet 5.5 공식 가이드 + Fable 5.1 공식 지침) 기반의 <b>어림 진단기</b>입니다. 실제 작업 특성에 맞게 조정해 사용하세요.</div>';

  const ta=pgpt.querySelector('#cpIn'), pre=pgpt.querySelector('#cpPre'), sel=pgpt.querySelector('#cpModel');
  const statusEl=pgpt.querySelector('#cpStatus'), findsEl=pgpt.querySelector('#cpFinds');
  const tunedWrap=pgpt.querySelector('#cpTunedWrap'), tunedBox=pgpt.querySelector('#cpTunedBox'), copyBtn=pgpt.querySelector('#cpCopyBtn');

  function tune(){
    const text=ta.value.trim();
    if(!text){
      statusEl.textContent='프롬프트 대기 중';
      findsEl.innerHTML='';
      tunedWrap.style.display='none';
      return;
    }
    const chars=text.length, toks=Math.round(chars/CHARS_PER_TOK);
    const finds=[]; let tuned=text;
    P_RULES.forEach(r=>{
      if(r.re.test(text)){
        finds.push({k:r.k,why:r.why});
        tuned=r.fix(tuned);
      }
    });
    tuned=tuned.replace(/\n{3,}/g,'\n\n').trim();

    if(finds.length===0){
      statusEl.textContent='🟢 최적화 완료 ('+toks+' 토큰)';
      findsEl.innerHTML='<div class="f good"><div class="hd"><span class="kind">최적</span></div>'
        +'<div class="why"><b>14장 프롬프트 원칙을 충족합니다!</b> 과잉 검증 지시가 없고, 불필요한 장황함 유발 표현이 배제된 깔끔한 프롬프트입니다.</div></div>';
      tunedWrap.style.display='none';
    } else {
      statusEl.textContent='⚠️ '+finds.length+'건 개선 권장 ('+toks+' 토큰)';
      findsEl.innerHTML=finds.map(f=>'<div class="f '+f.k+'">'
        +'<div class="hd"><span class="kind">'+(P_KIND[f.k]||'안내')+'</span></div>'
        +'<div class="why">'+f.why+'</div></div>').join('');
      tunedBox.textContent=tuned;
      tunedWrap.style.display='block';
    }
  }

  copyBtn.addEventListener('click',()=>{
    navigator.clipboard.writeText(tunedBox.textContent).then(()=>{
      const orig=copyBtn.textContent;
      copyBtn.textContent='✓ 복사 완료';
      setTimeout(()=>{copyBtn.textContent=orig;},1500);
    });
  });

  Object.entries(P_SAMPLES).forEach(([name,body])=>{
    const b=document.createElement('button');b.type='button';b.textContent=name;
    b.addEventListener('click',()=>{
      ta.value=body;
      [...pre.children].forEach(c=>c.classList.remove('on'));
      b.classList.add('on');
      tune();
    });
    pre.appendChild(b);
  });

  const clr=document.createElement('button');clr.type='button';clr.textContent='🧹 지우기';
  clr.addEventListener('click',()=>{
    ta.value='';
    [...pre.children].forEach(c=>c.classList.remove('on'));
    tune();
  });
  pre.appendChild(clr);

  ta.addEventListener('input',()=>{
    [...pre.children].forEach(c=>c.classList.remove('on'));
    tune();
  });
  sel.addEventListener('change',tune);
  tune();
}

// ===== 플레이그라운드 · 컨텍스트 예산 =====
const pgx=document.querySelector('.pg-ctx');
if(pgx){
  // 컨텍스트 창은 3장 모델 표와 같아야 한다. 표를 고치면 여기도 같이 고칠 것.
  const WIN=[['claude-opus-5-5',1000000,'Opus 5.5'],['claude-fable-5-1',1000000,'Fable 5.1'],
             ['claude-sonnet-5-5',1000000,'Sonnet 5.5'],['claude-sonnet-5',1000000,'Sonnet 5'],['claude-haiku-4-5',200000,'Haiku 4.5']];
  // [id, 이름, 최대, 색, 줄이는 방법(없으면 조절 대상이 아님)]
  const SEG=[
    ['sys','시스템 프롬프트 · 내장 도구',40000,'--c1',''],
    ['md','CLAUDE.md · 기억 파일',40000,'--c2','200줄 목표로 줄이고, 가끔만 쓰는 내용은 스킬로 옮기세요'],
    ['mcp','MCP 도구 정의',80000,'--c3','안 쓰는 MCP 서버를 끄세요. CLI로 되는 일은 CLI + 스킬이 상주 비용 0입니다'],
    ['out','파일 · 도구 출력',400000,'--c4','고출력 탐색은 서브에이전트로 격리하면 요약만 돌아옵니다'],
    ['hist','대화 기록',400000,'--c5','/compact 로 요약하거나, 작업이 바뀌면 /clear 로 리셋하세요'],
  ];
  const P={ // 시나리오 프리셋 — [sys, md, mcp, out, hist]
    '🌱 세션 시작':[15000,5000,8000,4000,2000],
    '🔨 한창 작업 중':[15000,8000,12000,60000,45000],
    '🥵 긴 세션 · MCP 여러 개':[15000,25000,60000,260000,180000],
    '🧊 압축 직후':[15000,8000,12000,8000,20000],
  };
  pgx.innerHTML='<div class="presets" id="cxPre"></div>'
    +'<div class="fld"><div class="lab"><b>모델 (컨텍스트 창)</b></div><select id="cxModel" aria-label="모델"></select></div>'
    +SEG.map(([id,nm,max])=>'<div class="fld"><div class="lab"><b>'+nm+'</b><span class="val" id="cx'+id+'V"></span></div>'
      +'<input id="cx'+id+'" aria-label="'+nm+' 토큰 수" type="range" min="0" max="'+max+'" step="1000" value="0"></div>').join('')
    +'<div class="out"><div class="big" id="cxBig"></div><div class="sub" id="cxSub"></div>'
    +'<div class="stack" id="cxStack"></div><div class="lg" id="cxLg"></div></div>'
    +'<div class="levers" id="cxLev"></div><div class="advice" id="cxAdv"></div>'
    +'<div class="cav">절대 수치는 세션마다 다릅니다 — 내 세션의 진짜 값은 <b>/context</b>로 보세요. '
    +'여기서 볼 것은 금액이 아니라 <b>무엇이 예산을 먹고 있는가</b>입니다.</div>';
  const sel=pgx.querySelector('#cxModel');
  WIN.forEach(([id,w,nm])=>{const o=document.createElement('option');o.value=id;
    o.textContent=nm+' — '+(w/1000).toLocaleString()+'K';sel.appendChild(o);});
  sel.value='claude-opus-5-5';
  const inp=Object.fromEntries(SEG.map(([id])=>[id,pgx.querySelector('#cx'+id)]));
  const pre=pgx.querySelector('#cxPre'), stack=pgx.querySelector('#cxStack'), lg=pgx.querySelector('#cxLg');
  const k=v=>(v>=1000?Math.round(v/1000).toLocaleString()+'K':v.toLocaleString());
  function setAll(vals){SEG.forEach(([id],i)=>{inp[id].value=vals[i];});}
  function draw(){
    const win=(WIN.find(w=>w[0]===sel.value) || WIN[0])[1];
    const vals=SEG.map(([id])=>+inp[id].value);
    const total=vals.reduce((a,b)=>a+b,0);
    SEG.forEach(([id],i)=>{pgx.querySelector('#cx'+id+'V').textContent=k(vals[i])+' 토큰';});
    const pct=total/win*100, over=total>win;
    const big=pgx.querySelector('#cxBig');
    big.textContent=k(total)+' / '+k(win)+'  ('+pct.toFixed(1)+'%)';
    big.classList.toggle('over',over);
    pgx.querySelector('#cxSub').textContent=over?'컨텍스트 창을 '+k(total-win)+' 넘었습니다'
      :'남은 여유 '+k(win-total);
    // 누적 막대 — 칸 사이를 2px 띄워 색만으로 구분하지 않게 한다
    const denom=Math.max(total,win);
    stack.innerHTML=SEG.map(([id,nm,mx,c],i)=>'<i style="flex:0 0 '+(vals[i]/denom*100).toFixed(2)
      +'%;background:var('+c+')"></i>').join('')
      +(over?'':'<i class="free" style="flex:1 1 auto"></i>');
    lg.innerHTML=SEG.map(([id,nm,mx,c],i)=>'<span class="key" style="background:var('+c+')"></span>'
      +'<span class="nm">'+nm+'</span><span class="amt">'+k(vals[i])+'</span>'
      +'<span class="pct">'+(total?(vals[i]/total*100).toFixed(0):0)+'%</span>').join('');
    // 판정 — 가장 많이 먹는 칸을 지목하고, 그 칸을 줄이는 방법을 알려 준다
    let top=0; vals.forEach((v,i)=>{if(v>vals[top])top=i;});
    let adv='';
    if(over) adv+='<span class="warn">창을 넘었습니다.</span> 넘치면 자동 압축이 걸려 오래된 맥락이 요약으로 대체됩니다 — '
      +'무엇이 요약될지는 고를 수 없으니, 넘기 전에 직접 줄이는 편이 낫습니다.<br>';
    adv+='지금 가장 많이 먹는 것은 <b>'+SEG[top][1]+'</b>('+(total?(vals[top]/total*100).toFixed(0):0)+'%)입니다. ';
    adv+=SEG[top][4]?SEG[top][4]+'.':'이건 줄일 수 없는 고정 비용입니다 — 나머지에서 아끼세요.';
    adv+='<br><b>성능 저하는 절벽이 아니라 완만한 하강입니다</b> — "아직 창을 안 넘었으니 괜찮다"가 아니라, '
      +'채울수록 앞선 지시를 잊기 시작합니다.';
    pgx.querySelector('#cxAdv').innerHTML=adv;
  }
  // 레버 — 12장의 3대 기법과 10장의 CLI 권고를 그대로 눌러 본다
  const LEV=[
    ['/compact 실행','hist',v=>Math.round(v*0.25)],
    ['탐색을 서브에이전트로 격리','out',()=>1500],
    ['MCP → CLI + 스킬','mcp',()=>0],
  ];
  const lev=pgx.querySelector('#cxLev');
  LEV.forEach(([label,id,fn])=>{const b=document.createElement('button');b.type='button';b.textContent=label;
    b.addEventListener('click',()=>{inp[id].value=fn(+inp[id].value);
      [...pre.children].forEach(c=>c.classList.remove('on'));draw();});lev.appendChild(b);});
  Object.entries(P).forEach(([name,vals])=>{const b=document.createElement('button');b.type='button';b.textContent=name;
    b.addEventListener('click',()=>{setAll(vals);[...pre.children].forEach(c=>c.classList.remove('on'));b.classList.add('on');draw();});
    pre.appendChild(b);});
  [sel,...Object.values(inp)].forEach(e=>e.addEventListener('input',()=>{
    [...pre.children].forEach(c=>c.classList.remove('on'));draw();}));
  setAll(P['🔨 한창 작업 중']); pre.children[1].classList.add('on'); draw();
}

// ===== 플레이그라운드 · 권한 규칙 시뮬레이터 =====
// 판정 규칙은 code.claude.com/docs/en/permissions 의 서술을 옮긴 것이고, 2장 "권한 규칙" 절과
// 같이 움직인다. 한쪽만 고치면 어긋난다.
const pgp=document.querySelector('.pg-perm');
if(pgp){
  // 경로 앵커를 보여 주기 위한 고정 좌표
  const HOME='/home/me', PROJ='/home/me/app', UCFG=HOME+'/.claude';
  // 문서에 명시된 내장 래퍼 목록(설정으로 못 바꾼다). 벗긴 뒤에 매칭한다.
  const WRAP=['timeout','time','nice','nohup','stdbuf','command','builtin','noglob'];
  // 읽기 전용 명령 세트(발췌) — 모든 모드에서 규칙 없이 통과한다
  const RO=['ls','cat','echo','pwd','head','tail','grep','find','wc','which','diff','stat','du','cd'];
  // git 은 하위 명령으로 갈린다 — 읽기용만 통과하고 push·commit 은 규칙을 탄다
  const ROGIT=['status','log','diff','show','blame','branch','tag','describe','rev-parse','ls-files'];
  const isRO=c=>{const t=c.split(/\s+/); return RO.indexOf(t[0])>=0||(t[0]==='git'&&ROGIT.indexOf(t[1])>=0);};
  // 반대로 실행기는 안 벗겨진다 — 접두 규칙이 내부 명령까지 통째로 허용해 버린다
  const RUNNERS=['npx','docker exec','devbox run','mise exec','direnv exec'];
  const V={deny:['🚫 차단','deny'],ask:['❓ 항상 물어봄','ask'],allow:['✅ 자동 승인','allow'],
           readonly:['✅ 규칙 없이 통과','readonly'],prompt:['💬 기본 권한 흐름','prompt']};
  const P={
    '🪤 넓은 deny 에 예외 뚫기':{src:'project',
      rules:{deny:['Bash(aws *)'],allow:['Bash(aws s3 ls)','Bash(npm run *)']},
      reqs:['Bash: aws s3 ls','Bash: aws s3 rm s3://bucket/key','Bash: npm run build']},
    '🔤 " *" 의 단어 경계':{src:'project',
      rules:{deny:['Bash(rm *)','Bash(ls*)'],allow:['Bash(npm run *)']},
      reqs:['Bash: rm -rf build','Bash: rmdir tmp','Bash: ls -la','Bash: lsof -i :3000']},
    '⛓ 복합 명령 · 래퍼':{src:'project',
      rules:{allow:['Bash(npm test *)','Bash(devbox run *)']},
      reqs:['Bash: npm test -- -t auth','Bash: timeout 30 npm test','Bash: npm test && rm -rf build',
            'Bash: devbox run rm -rf .','Bash: npx rimraf build']},
    '📁 경로 앞 "/" 는 설정 기준':{src:'user',
      rules:{deny:['Read(/secrets/**)','Read(.env)']},
      reqs:['Read: secrets/key.pem','Read: ~/.claude/secrets/key.pem','Read: src/app/.env','Edit: .env']},
  };
  const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const cd=s=>'<code>'+esc(s)+'</code>';
  const rxEsc=s=>s.replace(/[.+?^${}()|[\]\\]/g,'\\$&');

  // 복합 명령 구분자 — 조각마다 따로 매칭해야 한다
  const subs=c=>c.split(/\s*(?:&&|\|\||\|&|;|\||&|\n)\s*/).map(s=>s.trim()).filter(Boolean);
  function unwrap(c){
    let s=c;
    for(let i=0;i<6;i++){
      const m=s.match(/^([A-Za-z_][\w-]*)\s+([\s\S]*)$/);
      if(!m) break;
      if(WRAP.indexOf(m[1])>=0){
        // 조회 형식 command -v 는 명령을 실행하지 않으므로 벗기지 않는다
        if((m[1]==='command'||m[1]==='builtin')&&/^-[vV](?:\s|$)/.test(m[2])) break;
        // 래퍼 자신의 인수도 먹는다 — timeout 30 / nice -n 10 / stdbuf -o0
        let rest=m[2];
        while(/^(?:-{1,2}[\w-]+(?:=\S+)?|\d+(?:\.\d+)?[smhd]?)\s+/.test(rest)) rest=rest.replace(/^\S+\s+/,'');
        s=rest; continue;
      }
      if(m[1]==='xargs'&&!/^-/.test(m[2])){ s=m[2]; continue; }  // 플래그 없는 xargs 만 벗겨진다
      break;
    }
    return s;
  }
  function bashRe(spec){
    let s=spec.trim(), bd=false;
    if(/:\*$/.test(s)) s=s.slice(0,-2)+' *';            // :* 는 끝에서만 " *" 와 같다
    if(/\s\*$/.test(s)){ bd=true; s=s.replace(/\s+\*$/,''); }
    return new RegExp('^'+s.split('*').map(rxEsc).join('.*')+(bd?'(?:\\s[\\s\\S]*)?':'')+'$');
  }
  function pathInfo(spec,src,kind){
    let p=spec.trim(), base, anyDepth=false;
    if(p.slice(0,2)==='//'){ base=''; p=p.slice(1); }              // // 만 파일시스템 루트
    else if(p.slice(0,2)==='~/'){ base=HOME; p=p.slice(1); }
    else if(p[0]==='/'){ base=(src==='user'?UCFG:PROJ); }          // 앞 / 는 설정 파일 기준
    else { anyDepth=p.slice(0,2)!=='./'; p='/'+p.replace(/^\.\//,''); base=PROJ; }
    const bare=anyDepth&&p.slice(1).indexOf('/')<0;                // 맨 이름은 어느 깊이에서나(.env == **/.env)
    // 한 세그먼트짜리 디렉터리 패턴(secrets/**)은 deny·ask 에서만 깊이가 열린다.
    // allow 의 Edit(src/**) 는 cwd 의 src 한 곳뿐이다 — 규칙 종류로 갈리는 유일한 자리다.
    const seg=anyDepth&&kind!=='allow'&&/^\/[^\/*]+\/\*\*$/.test(p);
    if(bare||seg) p='/**'+p;
    // 글롭은 이스케이프 전에 처리해야 한다 — rxEsc 는 * 를 건드리지 않으므로
    // "이스케이프한 뒤 \\* 를 찾아 바꾸기"는 아무것도 못 찾고 * 를 정규식 반복자로 흘려보낸다.
    const full=base+p; let rx='';
    for(let i=0;i<full.length;i++){
      if(full[i]==='*'&&full[i+1]==='*'){                          // ** 는 깊이 무제한
        if(rx.slice(-1)==='/') rx=rx.slice(0,-1)+'(?:/[\\s\\S]*)?';// /** 는 0단계(부모 자신)도 포함
        else rx+='[\\s\\S]*';
        i++; continue;
      }
      if(full[i]==='*'){ rx+='[^/]*'; continue; }                  // * 한 개는 한 세그먼트 안에서만
      rx+=rxEsc(full[i]);
    }
    return {re:new RegExp('^'+rx+'$'),
      desc:bare
        ?cd(base)+' 아래 <b>어느 깊이에서나</b> 맞습니다 — 맨 이름은 gitignore 규칙대로 '+cd(spec)+' = '+cd('**/'+spec)+' 입니다.'
        :seg
        ?cd(base)+' 아래 <b>어느 깊이에서나</b> 맞습니다 — 한 세그먼트짜리 디렉터리 패턴은 <b>deny·ask 에서만</b> 깊이가 열립니다(같은 규칙을 allow 에 적으면 '+cd(base+'/'+spec.trim().replace(/^\.\//,''))+' 한 곳뿐입니다).'
        :cd(full)+' 를 가리킵니다.'};
  }
  const abs=p=>p.slice(0,2)==='~/'?HOME+p.slice(1):(p[0]==='/'?p:PROJ+'/'+p.replace(/^\.\//,''));

  function matchRule(rule,req,src,kind){
    const m=String(rule).match(/^\s*([A-Za-z_*][\w*]*)\s*(?:\(([\s\S]*)\))?\s*$/);
    if(!m) return {bad:true};
    const tool=m[1], spec=m[2];
    const hasSpec=spec!==undefined&&spec.trim()!=='';
    const whole=!hasSpec||spec.trim()==='*';                        // Bash 와 Bash(*) 는 같은 규칙이다
    // 본문 필드를 파라미터로 적은 규칙은 무시되고 시작 시 경고가 난다
    if(hasSpec&&/^(?:command|file_path|path|url|notebook_path)\s*:/.test(spec))
      return {ignored:'는 <b>본문 필드를 파라미터로 적은 규칙</b>이라 Claude Code 가 읽지 않고 시작 시 경고합니다 — 복합 명령으로 우회되기 때문입니다. <code>Bash(rm *)</code>처럼 적으세요.'};
    // 파일 권한은 Read·Edit 규칙으로만 확인한다 — 다른 도구에 적은 경로 규칙은 받아들이고도 보지 않는다
    if(hasSpec&&!whole&&/^(?:Write|NotebookEdit|Glob|MultiEdit)$/.test(tool)&&!/^\w+\s*:/.test(spec))
      return {ignored:'는 경로 규칙인데 파일 권한은 <b>Read·Edit 규칙으로만</b> 확인합니다 — 규칙을 받아들이고도 보지 않고 시작 시 경고합니다. <code>Edit(...)</code>·<code>Read(...)</code>로 옮겨 적으세요.'};
    // Read deny 는 같은 경로의 Edit·Write 까지 막는다(NotebookEdit 은 예외).
    // 경로를 준 규칙만 그렇다 — 범위 없는 deny 는 Read 도구 자체를 뺄 뿐 Edit 은 남는다.
    const covers=(kind==='deny'&&tool==='Read'&&!whole&&(req.tool==='Edit'||req.tool==='Write'));
    // 도구 이름의 글롭도 split 으로 처리한다(rxEsc 가 * 를 남기므로 사후 치환은 안 먹는다)
    if(!new RegExp('^'+tool.split('*').map(rxEsc).join('[\\s\\S]*')+'$').test(req.tool)&&!covers) return {};
    if(whole)
      return {hit:true,why:'범위 없이 도구만 가리키는 규칙이라 <b>'+esc(req.tool)+' 호출 전체</b>에 맞습니다'
        +(hasSpec?'(<code>'+esc(tool)+'(*)</code>는 <code>'+esc(tool)+'</code>와 같습니다)':'')+'.'
        +(kind==='deny'?' 이런 deny 는 도구를 <b>컨텍스트에서 아예 제거</b>합니다 — Claude 는 존재조차 모릅니다.':'')};
    if(req.tool==='Bash'||req.tool==='PowerShell'){
      const re=bashRe(spec), parts=subs(req.arg), un=parts.map(unwrap);
      const hits=un.map(c=>re.test(c)), wrapped=un.some((c,i)=>c!==parts[i]);
      const wnote=wrapped?' 래퍼를 벗긴 뒤 '+cd(un.join(' ; '))+'로 비교했습니다.':'';
      if(kind==='allow'){
        if(hits.every(Boolean)) return {hit:true,
          why:(parts.length>1?'복합 명령의 <b>조각 '+parts.length+'개가 모두</b> 맞습니다.':'명령이 맞습니다.')+wnote};
        if(hits.some(Boolean)) return {partial:true};
        return {};
      }
      const i=hits.indexOf(true);
      if(i>=0) return {hit:true,why:(parts.length>1
        ?'복합 명령의 조각 '+cd(parts[i])+'가 맞습니다 — <b>조각 하나만 맞아도 호출 전체가 막힙니다.</b>'
        :'명령이 맞습니다.')+wnote};
      return {};
    }
    if(tool==='Read'||tool==='Edit'){
      const pi=pathInfo(spec,src,kind);
      if(!pi.re.test(abs(req.arg))) return {};
      return {hit:true,why:'이 규칙은 '+pi.desc+(covers
        ?' 그리고 <b>Read deny 는 같은 경로의 Edit·Write 까지 막습니다</b> — 아무 도구도 못 바꾸게 하려면 <code>Edit</code> deny 를 따로 적으세요(NotebookEdit 은 Read 규칙이 안 걸립니다).'
        :'')};
    }
    // 그 밖의 도구는 param:value 형태 — deny·ask 전용이다.
    // WebFetch 의 domain: 만 예외인데, 그건 파라미터 규칙이 아니라 WebFetch 자신의 지정자 문법이라 그렇다.
    const pm=spec.match(/^([\w]+)\s*:\s*([\s\S]*)$/);
    if(!pm) return {};
    if(kind==='allow'&&!(tool==='WebFetch'&&pm[1]==='domain'))
      return {ignored:'는 <b>allow 에 적은 파라미터 규칙</b>이라 동작하지 않습니다 — 파라미터 하나가 맞았다고 호출 전체가 안전하다고 볼 수 없어서, <code>Tool(param:value)</code> 형태는 deny·ask 에서만 쓸 수 있습니다.'};
    return new RegExp('^'+spec.split('*').map(rxEsc).join('[\\s\\S]*')+'$').test(req.arg)
      ? {hit:true,why:'입력 파라미터가 규칙과 같습니다.'} : {};
  }
  function judge(rules,req,src){
    let partial=null; const ignored=[];
    for(const kind of ['deny','ask','allow'])
      for(const rule of (rules[kind]||[])){
        const r=matchRule(rule,req,src,kind);
        if(r.ignored){ ignored.push([rule,r.ignored]); continue; }
        if(r.bad) continue;
        if(r.hit) return {v:kind,rule:rule,why:r.why,ignored:ignored};
        if(r.partial&&!partial) partial=rule;
      }
    if(req.tool==='Bash'){
      const un=subs(req.arg).map(unwrap);
      if(un.length&&un.every(isRO))
        return {v:'readonly',ignored:ignored,
          why:'<b>읽기 전용 명령 세트</b>라 규칙이 없어도 어떤 모드에서든 프롬프트 없이 실행됩니다. 굳이 allow 에 적을 필요가 없고, 반대로 <b>물어보게 만들려면 ask·deny 에 적어야</b> 합니다.'};
    }
    return {v:'prompt',ignored:ignored,rule:partial,
      why:partial?'allow 의 '+cd(partial)+'는 <b>복합 명령의 일부에만</b> 맞아 승인이 되지 않습니다 — 규칙은 <b>조각마다 따로</b> 맞아야 합니다.'
        :'맞는 규칙이 없어 <b>권한 모드에 따른 기본 흐름</b>을 탑니다(default 모드면 프롬프트).'};
  }

  pgp.innerHTML='<div class="presets" id="pmPre"></div>'
    +'<div class="fld"><div class="lab"><b>규칙을 적은 곳</b>'
    +'<span class="hint">경로 규칙의 앞 <code>/</code>가 프로젝트 루트냐 <code>~/.claude</code>냐를 바꿉니다</span></div>'
    +'<select id="pmSrc" aria-label="권한 규칙을 적은 설정 파일">'
    +'<option value="project">프로젝트 · .claude/settings.json</option>'
    +'<option value="user">사용자 · ~/.claude/settings.json</option></select></div>'
    +'<div class="fld"><div class="lab"><b>permissions 규칙</b><span class="hint">settings.json 을 그대로 붙여도 됩니다</span></div>'
    +'<textarea id="pmRules" aria-label="permissions 권한 규칙 JSON" spellcheck="false"></textarea></div>'
    +'<div class="fld"><div class="lab"><b>Claude 가 시도하는 호출</b><span class="hint">한 줄에 하나 · 도구: 인수</span></div>'
    +'<textarea id="pmReqs" aria-label="판정할 도구 호출 목록" spellcheck="false"></textarea></div>'
    +'<div id="pmErr"></div><div class="rows" id="pmRows"></div><div class="sum" id="pmSum"></div>'
    +'<div class="cav">작업 디렉터리는 <code>'+PROJ+'</code>, 홈은 <code>'+HOME+'</code>로 가정합니다. '
    +'실제 Claude Code 판정의 <b>부분집합</b>입니다 — 환경변수 할당·PowerShell 별칭·MCP 서버 규칙·오토 모드 분류기는 단순화했거나 빠져 있습니다. '
    +'규칙을 강제하는 주체는 모델이 아니라 <b>Claude Code</b>라는 점도 기억하세요.</div>';
  const pre=pgp.querySelector('#pmPre'), sel=pgp.querySelector('#pmSrc');
  const taR=pgp.querySelector('#pmRules'), taQ=pgp.querySelector('#pmReqs');

  function run(){
    const src=sel.value; let rules=null, err='';
    try{
      const o=JSON.parse(taR.value||'{}');
      const p=(o&&typeof o==='object'&&o.permissions)?o.permissions:(o||{});
      rules={deny:p.deny||[],ask:p.ask||[],allow:p.allow||[]};
    }catch(e){ err='규칙을 JSON 으로 읽을 수 없습니다 — '+e.message; }
    pgp.querySelector('#pmErr').innerHTML=err?'<div class="err">⚠ '+esc(err)+'</div>':'';
    if(!rules){ pgp.querySelector('#pmRows').innerHTML=''; pgp.querySelector('#pmSum').innerHTML=
      '규칙을 고치는 중이라면 괄호·쉼표를 확인하세요. 판정은 JSON 이 읽히는 순간 다시 계산됩니다.'; return; }
    const reqs=taQ.value.split('\n').map(l=>l.trim()).filter(Boolean).map(l=>{
      const m=l.match(/^([A-Za-z_][\w]*)\s*:\s*([\s\S]+)$/);
      return m?{tool:m[1],arg:m[2].trim()}:{tool:'Bash',arg:l};
    });
    const res=reqs.map(q=>({q:q,j:judge(rules,q,src)}));
    pgp.querySelector('#pmRows').innerHTML=res.map(({q,j})=>{
      const [label,cls]=V[j.v];
      return '<div class="r '+cls+'"><div class="hd"><span class="v">'+label+'</span>'
        +'<code class="q">'+esc(q.tool+': '+q.arg)+'</code></div>'
        +'<div class="wy">'+(j.rule&&j.v!=='prompt'?'<b>'+(j.v==='deny'?'deny':j.v==='ask'?'ask':'allow')+'</b> 의 '+cd(j.rule)+'가 먼저 맞았습니다. ':'')
        +j.why+'</div></div>';
    }).join('');
    // 함정 진단 — 왜 이 판정이 놀라운지 짚어 준다
    const tips=[], n=v=>res.filter(r=>r.j.v===v).length;
    const shadowed=res.filter(({q,j})=>j.v==='deny'&&(rules.allow||[]).some(r=>matchRule(r,q,src,'allow').hit));
    if(shadowed.length) tips.push('<span class="warn">allow 에 있어도 deny 가 이깁니다</span> — '+shadowed.length
      +'건이 그 경우입니다. 평가는 <b>deny → ask → allow 순이고 먼저 맞는 것이 이기며, 구체성은 순서를 바꾸지 않습니다.</b> 예외를 두려면 deny 를 좁게 적으세요.');
    const askWin=res.filter(({q,j})=>j.v==='ask'&&(rules.allow||[]).some(r=>matchRule(r,q,src,'allow').hit));
    if(askWin.length) tips.push('ask 에 맞은 '+askWin.length+'건은 <b>더 구체적인 allow 가 있어도</b> 물어봅니다.');
    // 실행기는 "명령의 앞머리"일 때만 위험하다 — 인수 안에 이름이 스쳐 지나가는 것과 구별한다
    const isRunner=c=>RUNNERS.some(r=>c===r||c.indexOf(r+' ')===0);
    const risky=res.filter(({q,j})=>j.v==='allow'&&q.tool==='Bash'&&subs(q.arg).map(unwrap).some(isRunner));
    if(risky.length) tips.push('<span class="warn">실행기는 래퍼처럼 벗겨지지 않습니다</span> — '
      +cd(risky[0].q.arg)+' 가 자동 승인됐습니다. <code>npx</code>·<code>docker exec</code>·<code>devbox run</code> 류는 뒤에 오는 <b>아무 명령이나</b> 실행하므로, 접두 규칙 대신 <code>Bash(devbox run npm test)</code>처럼 내부 명령까지 못 박으세요.');
    // 앵커 함정 — 앞 / 로 시작하는 경로 규칙이 있는데 프로젝트 파일이 안 걸렸다면 십중팔구 이것이다
    const anchored=[].concat(rules.deny,rules.ask).filter(r=>/^(?:Read|Edit)\(\/(?!\/)/.test(String(r)));
    const missed=res.filter(({q,j})=>j.v==='prompt'&&(q.tool==='Read'||q.tool==='Edit'));
    if(anchored.length&&missed.length) tips.push('경로 규칙 앞의 <code>/</code>는 파일시스템 루트가 아니라 <b>규칙을 적은 설정 파일 기준</b>입니다 — 지금 출처가 '
      +(src==='user'?cd(UCFG):cd(PROJ))+' 라서 '+cd(anchored[0])+'는 그 아래만 막습니다. '
      +(src==='user'?'모든 프로젝트에 걸리게 하려면 <code>//</code>(절대 경로)나 <code>~/</code>(홈)을 쓰세요.':'출처를 사용자 설정으로 바꿔 보면 같은 규칙이 다른 곳을 가리키는 것이 보입니다.'));
    // 무시되는 규칙은 조용히 안 맞는 것처럼 보인다 — 이유를 규칙마다 붙여 준다
    const ign=new Map(); res.forEach(r=>(r.j.ignored||[]).forEach(([rule,why])=>ign.set(rule,why)));
    if(ign.size) tips.push('<span class="warn">적용되지 않는 규칙 '+ign.size+'개</span> — '
      +[...ign].map(([rule,why])=>cd(rule)+why).join(' · '));
    let sum;
    if(!reqs.length) sum='아래 칸에 호출을 한 줄씩 적으면 판정합니다 — 예: <code>Bash: rm -rf build</code>, <code>Read: .env</code>.';
    else{
      sum='<b>차단 '+n('deny')+' · 물어봄 '+n('ask')+' · 자동 승인 '+n('allow')
        +' · 규칙 없이 통과 '+n('readonly')+' · 기본 흐름 '+n('prompt')+'</b>'
        +' (규칙 deny '+rules.deny.length+' · ask '+rules.ask.length+' · allow '+rules.allow.length+'개)';
      if(tips.length) sum+='<br>'+tips.join('<br>');
    }
    pgp.querySelector('#pmSum').innerHTML=sum;
  }
  function load(name){
    const p=P[name];
    sel.value=p.src;
    taR.value=JSON.stringify({permissions:p.rules},null,2);
    taQ.value=p.reqs.join('\n');
    run();
  }
  Object.keys(P).forEach(name=>{
    const b=document.createElement('button');b.type='button';b.textContent=name;
    b.addEventListener('click',()=>{[...pre.children].forEach(c=>c.classList.remove('on'));b.classList.add('on');load(name);});
    pre.appendChild(b);
  });
  [sel,taR,taQ].forEach(el=>el.addEventListener('input',()=>{
    [...pre.children].forEach(c=>c.classList.remove('on'));run();}));
  load(Object.keys(P)[0]); pre.children[0].classList.add('on');
}

// ===== 플레이그라운드 · 에이전트 하네스 & 오케스트레이션 시뮬레이터 =====
const pgh = document.querySelector('.pg-harness');
if (pgh) {
  pgh.innerHTML = '<div class="ph-top">'
    + '<div class="ph-title">🔄 에이전트 하네스 & 오케스트레이션 루프</div>'
    + '<div class="ph-topos" role="group" aria-label="루프 토폴로지 선택">'
    + '<button type="button" class="on" data-topo="single" aria-label="단일 루프 토폴로지">단일 루프</button>'
    + '<button type="button" data-topo="parallel" aria-label="병렬 팬아웃 토폴로지">병렬 팬아웃</button>'
    + '<button type="button" data-topo="twostage" aria-label="2단계 하네스 토폴로지">2단계 하네스</button>'
    + '</div></div>'
    + '<div class="ph-flow" id="phFlow" aria-label="하네스 실행 파이프라인 단계"></div>'
    + '<div class="ph-controls">'
    + '<div class="ph-actions">'
    + '<button type="button" class="ph-btn primary" id="phStepBtn" aria-label="하네스 다음 1스텝 실행">▶ 1스텝 실행</button>'
    + '<button type="button" class="ph-btn" id="phAutoBtn" aria-label="하네스 자동 완주">⚡ 자동 완주</button>'
    + '<button type="button" class="ph-btn ghost" id="phResetBtn" aria-label="하네스 상태 초기화">🔄 초기화</button>'
    + '</div>'
    + '<div class="ph-faults">'
    + '<label class="ph-check"><input type="checkbox" id="phFaultTest" aria-label="테스트 실패 장애 주입"><span>💣 테스트 실패 주입 (Exit 1)</span></label>'
    + '<label class="ph-check"><input type="checkbox" id="phLeakCtx" aria-label="컨텍스트 미격리 누출 주입"><span>⚠️ 컨텍스트 미격리 누출</span></label>'
    + '</div></div>'
    + '<div class="ph-stats" id="phStats"></div>'
    + '<div class="ph-console">'
    + '<div class="ph-c-header"><span>터미널 실행 로그</span><span class="ph-status idle" id="phStatusBadge">대기 중</span></div>'
    + '<div class="ph-c-body" id="phLog" tabindex="0" role="region" aria-label="하네스 실행 로그"></div></div>'
    + '<div class="ph-insight" id="phInsight"></div>';

  const flowEl = pgh.querySelector('#phFlow'),
        stepBtn = pgh.querySelector('#phStepBtn'),
        autoBtn = pgh.querySelector('#phAutoBtn'),
        resetBtn = pgh.querySelector('#phResetBtn'),
        faultTest = pgh.querySelector('#phFaultTest'),
        leakCtx = pgh.querySelector('#phLeakCtx'),
        statsEl = pgh.querySelector('#phStats'),
        statusBadge = pgh.querySelector('#phStatusBadge'),
        logEl = pgh.querySelector('#phLog'),
        insightEl = pgh.querySelector('#phInsight');

  const TOPOS = {
    single: {
      name: '단일 선형 루프',
      nodes: [
        { id: 'plan', title: '계획 수립', sub: 'CLAUDE.md / Spec' },
        { id: 'exec', title: '도구 실행', sub: 'Edit / Bash' },
        { id: 'gate', title: '검증 게이트', sub: 'pytest exit code' },
        { id: 'done', title: '루프 완료', sub: 'Success Exit 0' }
      ],
      insight: '<b>단일 에이전트 루프:</b> 리드 에이전트가 직접 코드를 고치고 테스트를 돌립니다. 실패 시 에러 출력을 먹고 자체 수정을 시도합니다. 단순 작업에 최적이지만 컨텍스트가 한 대화에 쌓입니다.'
    },
    parallel: {
      name: '병렬 팬아웃 (Lead + Subagents)',
      nodes: [
        { id: 'lead_plan', title: 'Lead 분할', sub: 'Task Dispatch' },
        { id: 'fan_out', title: '서브에이전트', sub: '2기 동시 병렬' },
        { id: 'synthesis', title: '결과 통합', sub: '요약 패치 수집' },
        { id: 'gate', title: '검증 게이트', sub: '전체 회귀 테스트' },
        { id: 'done', title: '루프 완료', sub: 'Success Exit 0' }
      ],
      insight: '<b>병렬 팬아웃:</b> Lead가 작업을 쪼개고 서브에이전트가 독립 컨텍스트에서 병렬 실행합니다. <b>컨텍스트 격리</b>가 핵심이며, 서브에이전트의 원본 터미널 출력이 아닌 요약된 패치(1.5K)만 Lead로 회수되어야 컨텍스트 폭증을 막습니다.'
    },
    twostage: {
      name: '2단계 하네스 (Plan → Fresh Exec)',
      nodes: [
        { id: 'stage1', title: '1단계: Plan', sub: 'Read-only 세션' },
        { id: 's1_gate', title: '1단계 승인', sub: '설계 검증 통과' },
        { id: 'fresh', title: '세션 초기화', sub: 'Spec만 전달 (0K)' },
        { id: 'stage2', title: '2단계: Exec', sub: '구현 & 테스트' },
        { id: 'done', title: '최종 완료', sub: '전체 검증 완료' }
      ],
      insight: '<b>2단계 하네스:</b> 탐색·계획 단계(1단계)에서 수만 토큰을 썼더라도, 구현 단계(2단계)는 <b>완전히 깨끗한 새 세션</b>에 스펙 문서만 들고 시작합니다. 오염된 컨텍스트 없는 최고 속도/품질 코딩이 가능합니다.'
    }
  };

  let curTopo = 'single';
  let curStep = 0;
  let curIter = 1;
  const MAX_ITER = 3;
  let tokens = 18500;
  let logs = [];
  let isRunning = false;

  function renderNodes() {
    const topo = TOPOS[curTopo];
    flowEl.innerHTML = topo.nodes.map((n, i) => {
      let cls = 'ph-node';
      if (i < curStep) cls += ' done';
      else if (i === curStep) cls += (statusBadge.classList.contains('fail') ? ' failed' : ' active');
      return '<div class="' + cls + '" data-idx="' + i + '">'
        + '<span class="n-title">' + (i < curStep ? '✓ ' : '') + esc(n.title) + '</span>'
        + '<span class="n-sub">' + esc(n.sub) + '</span>'
        + '</div>';
    }).join('');
  }

  function appendLog(msg, type = 'info') {
    const time = new Date().toLocaleTimeString('ko-KR', { hour12: false });
    let prefix = '<span style="color:#7f7c72">[' + time + ']</span> ';
    if (type === 'lead') prefix += '<b style="color:var(--accent)">[Lead]</b> ';
    else if (type === 'sub') prefix += '<b style="color:var(--accent2)">[Subagent]</b> ';
    else if (type === 'gate') prefix += '<b style="color:#a87fd0">[Gate]</b> ';
    else if (type === 'fail') prefix += '<b style="color:#d05a4e">[FAIL]</b> ';
    else if (type === 'pass') prefix += '<b style="color:#3aa76d">[PASS]</b> ';
    else prefix += '<b style="color:#a7a396">[Harness]</b> ';
    logs.push(prefix + msg);
    logEl.innerHTML = logs.join('<br>');
    logEl.scrollTop = logEl.scrollHeight;
  }

  function renderStats() {
    const isLeak = leakCtx.checked;
    const maxT = 1000000;
    const pct = ((tokens / maxT) * 100).toFixed(1);
    statsEl.innerHTML = '<span>컨텍스트 소모: <b>' + tokens.toLocaleString() + ' / ' + (maxT / 1000) + 'K</b> 토큰 (' + pct + '%)</span>'
      + '<span>루프 반복: <b>' + curIter + ' / ' + MAX_ITER + '회</b></span>'
      + '<span>샌드박스 격리: <b>' + (isLeak ? '<span style="color:#d05a4e">누출 (OFF)</span>' : '<span style="color:#3aa76d">격리 (ON)</span>') + '</b></span>';
    insightEl.innerHTML = TOPOS[curTopo].insight;
  }

  function resetHarness() {
    curStep = 0;
    curIter = 1;
    tokens = curTopo === 'single' ? 18500 : (curTopo === 'parallel' ? 22000 : 12000);
    logs = [];
    statusBadge.className = 'ph-status idle';
    statusBadge.textContent = '대기 중';
    logEl.innerHTML = '<span style="color:#7f7c72">// 조작 버튼을 누르면 하네스 시뮬레이션이 시작됩니다.</span>';
    renderNodes();
    renderStats();
  }

  function stepHarness() {
    const topo = TOPOS[curTopo];
    const total = topo.nodes.length;
    if (curStep >= total - 1 && statusBadge.textContent === '완료') {
      return false;
    }

    statusBadge.className = 'ph-status running';
    statusBadge.textContent = '실행 중';

    if (curTopo === 'single') {
      if (curStep === 0) {
        appendLog('작업 명세 분석: auth_service.py 세션 만료 버그 수정 계획 수립', 'lead');
        tokens += 4200;
        curStep = 1;
      } else if (curStep === 1) {
        appendLog('Edit 도구 호출: TokenValidator 만료 검증 timestamp 로직 패치', 'lead');
        tokens += 6800;
        curStep = 2;
      } else if (curStep === 2) {
        appendLog('Bash 도구 호출: pytest tests/test_auth.py 실행', 'gate');
        if (faultTest.checked) {
          appendLog('Exit code 1: AssertionError - test_token_expiry() 실패!', 'fail');
          statusBadge.className = 'ph-status fail';
          statusBadge.textContent = '게이트 실패 (Exit 1)';
          if (curIter < MAX_ITER) {
            appendLog('하네스 자동 개입: 에러 트레이스백을 프롬프트에 주입하고 수정 루프 재시도 (Iter ' + (curIter + 1) + '/' + MAX_ITER + ')', 'lead');
            curIter++;
            tokens += 5100;
            curStep = 1; // 재시도 루프
            faultTest.checked = false; // 1회 교정 후 다음 시도에서 해결
          } else {
            appendLog('최대 반복 횟수(' + MAX_ITER + '회) 초과: 하네스가 무한 루프를 차단하고 사람에게 개입 요청', 'fail');
            statusBadge.className = 'ph-status fail';
            statusBadge.textContent = '루프 차단';
            renderNodes();
            renderStats();
            return false;
          }
        } else {
          appendLog('14 passed in 0.38s (Exit code 0)', 'pass');
          tokens += 1200;
          curStep = 3;
        }
      } else if (curStep === 3) {
        appendLog('검증 게이트 완벽 통과. 태스크 완료 및 하네스 정상 종료.', 'pass');
        statusBadge.className = 'ph-status done';
        statusBadge.textContent = '완료';
        renderNodes();
        renderStats();
        return false;
      }
    } else if (curTopo === 'parallel') {
      if (curStep === 0) {
        appendLog('Lead: 대규모 작업을 2개 독립 태스크(API 스키마, DB 마이그레이션)로 분할', 'lead');
        tokens += 3500;
        curStep = 1;
      } else if (curStep === 1) {
        appendLog('Harness: 서브에이전트 2기 생성 (Agent-1: schema, Agent-2: db)', 'info');
        tokens += 1800;
        curStep = 2;
      } else if (curStep === 2) {
        if (leakCtx.checked) {
          appendLog('⚠️ 격리 해제: 서브에이전트 raw 로그 45,000 토큰이 Lead 메인 컨텍스트로 무차별 쏟아짐!', 'fail');
          tokens += 48000;
        } else {
          appendLog('Agent-1 & 2: 독립 서브쉘에서 작업 완료 후 요약 diff(1,400 토큰)만 회수', 'sub');
          tokens += 2800;
        }
        curStep = 3;
      } else if (curStep === 3) {
        appendLog('Lead: 수집된 패치 통합 및 의존성 충돌 검사 완료', 'lead');
        tokens += 3200;
        curStep = 4;
      } else if (curStep === 4) {
        appendLog('Gate: 통합 회귀 테스트 실행 — All 42 tests passed ✓', 'pass');
        tokens += 1500;
        curStep = 5;
        statusBadge.className = 'ph-status done';
        statusBadge.textContent = '완료';
        renderNodes();
        renderStats();
        return false;
      }
    } else if (curTopo === 'twostage') {
      if (curStep === 0) {
        appendLog('1단계 하네스(Plan): Read-only 세션에서 전체 아키텍처 및 spec.md 문서 작성', 'lead');
        tokens += 16500;
        curStep = 1;
      } else if (curStep === 1) {
        appendLog('1단계 게이트: 설계 무결성 및 보안 검토 통과 (Exit 0)', 'pass');
        tokens += 2000;
        curStep = 2;
      } else if (curStep === 2) {
        appendLog('세션 전환: 1단계 탐색 기록(18K)을 버리고, 깨끗한 Fresh 세션에 spec.md만 전달', 'info');
        tokens = 2500; // Fresh session reset!
        curStep = 3;
      } else if (curStep === 3) {
        appendLog('2단계 하네스(Exec): 신선한 컨텍스트에서 TDD 구현 및 단위 코드 작성', 'lead');
        tokens += 8400;
        curStep = 4;
      } else if (curStep === 4) {
        appendLog('2단계 게이트: linter + 회귀 테스트 통과. 전체 2단계 하네스 완주.', 'pass');
        tokens += 1800;
        curStep = 5;
        statusBadge.className = 'ph-status done';
        statusBadge.textContent = '완료';
        renderNodes();
        renderStats();
        return false;
      }
    }

    renderNodes();
    renderStats();
    return true;
  }

  pgh.querySelectorAll('.ph-topos button').forEach(b => {
    b.addEventListener('click', () => {
      pgh.querySelectorAll('.ph-topos button').forEach(btn => btn.classList.remove('on'));
      b.classList.add('on');
      curTopo = b.dataset.topo;
      resetHarness();
    });
  });

  stepBtn.addEventListener('click', () => { stepHarness(); });
  resetBtn.addEventListener('click', () => { resetHarness(); });
  autoBtn.addEventListener('click', () => {
    if (isRunning) return;
    isRunning = true;
    autoBtn.disabled = true;
    stepBtn.disabled = true;
    function runNext() {
      const more = stepHarness();
      if (more && isRunning) setTimeout(runNext, 450);
      else {
        isRunning = false;
        autoBtn.disabled = false;
        stepBtn.disabled = false;
      }
    }
    runNext();
  });

  resetHarness();
}

// ===== 이용약관 · 개인정보처리방침 · 저장소 설정 =====
const legalModal=document.getElementById('legalModal');
const legalTitle=document.getElementById('legalTitle');
const LEGAL_NAMES={terms:'이용약관',privacy:'개인정보처리방침',storage:'저장소 설정'};
let legalPrevFocus=null;

function showLegal(tab){
  legalModal.querySelectorAll('.legal-pane').forEach(p=>p.hidden = p.dataset.pane!==tab);
  legalModal.querySelectorAll('.legal-tabs button').forEach(b=>b.classList.toggle('on',b.dataset.tab===tab));
  legalTitle.textContent=LEGAL_NAMES[tab]||'';
  legalModal.querySelector('.legal-body').scrollTop=0;
  if(tab==='storage') renderPrefs();
}
function openLegal(tab){
  legalPrevFocus=document.activeElement;
  showLegal(tab);
  legalModal.classList.add('open');
  document.getElementById('legalClose').focus();
}
function closeLegal(){
  legalModal.classList.remove('open');
  if(legalPrevFocus&&legalPrevFocus.focus) legalPrevFocus.focus({preventScroll:true});
  legalPrevFocus=null;
}
// 모달이 열려 있는 동안 Tab 포커스가 뒤 페이지로 새지 않도록 가둔다
const FOCUSABLE='a[href],button:not([disabled]):not([hidden]),input:not([disabled]):not([hidden]),select:not([disabled]):not([hidden]),textarea:not([disabled]):not([hidden]),[tabindex]:not([tabindex="-1"])';
function trapFocus(e){
  if(e.key!=='Tab') return;
  const box=[legalModal,sModal].find(m=>m&&m.classList.contains('open'));
  if(!box) return;
  const items=[...box.querySelectorAll(FOCUSABLE)].filter(el=>el.offsetParent!==null);
  if(!items.length) return;
  const first=items[0], last=items[items.length-1];
  if(e.shiftKey && (document.activeElement===first || !box.contains(document.activeElement))){
    e.preventDefault(); last.focus();
  } else if(!e.shiftKey && (document.activeElement===last || !box.contains(document.activeElement))){
    e.preventDefault(); first.focus();
  }
}
document.addEventListener('keydown',trapFocus);

document.querySelectorAll('[data-legal]').forEach(b=>b.addEventListener('click',()=>openLegal(b.dataset.legal)));
legalModal.querySelectorAll('[data-tab]').forEach(b=>b.addEventListener('click',()=>showLegal(b.dataset.tab)));
document.getElementById('legalClose').addEventListener('click',closeLegal);
legalModal.addEventListener('click',e=>{ if(e.target===legalModal) closeLegal(); });
document.addEventListener('keydown',e=>{ if(e.key==='Escape'&&legalModal.classList.contains('open')) closeLegal(); });
// ?legal=terms 처럼 열린 상태로 공유할 수 있게 한다
(function(){
  const t=new URLSearchParams(location.search).get('legal');
  if(t&&LEGAL_NAMES[t]) openLegal(t);
})();

// --- 저장소 설정 스위치 ---
function renderPrefs(){
  legalModal.querySelectorAll('.sw[data-pref]').forEach(sw=>{
    sw.setAttribute('aria-checked', prefs[sw.dataset.pref]?'true':'false');
  });
  const kept=[];
  Object.entries(STORE_KEYS).concat([['prefs',PREF_KEY]]).forEach(([,k])=>{
    let v=null; try{ v=localStorage.getItem(k); }catch(_){}
    if(v!=null) kept.push(k+' ('+v.length+'자)');
  });
  document.getElementById('swState').innerHTML = kept.length
    ? '현재 이 브라우저에 저장된 항목: <b>'+kept.join('</b>, <b>')+'</b>'
    : '현재 이 브라우저에 저장된 항목이 없습니다.';
}
function setPref(name,on){
  prefs[name]=on;
  savePrefs();
  const key=STORE_KEYS[name];
  if(!on){
    try{ localStorage.removeItem(key); }catch(_){}
    if(name==='bookmarks'){ bmSet.clear(); renderBookmarks(); }
    if(name==='progress'){ readSet.clear(); renderProgress(); }
    if(name==='quiz'){
      for(const k in quizState) delete quizState[k];
      document.querySelectorAll('.quiz-q').forEach(clearQuizQ);
      document.querySelectorAll('.quiz-retry').forEach(b=>b.hidden=true);
      renderQuizChip(); renderProgress();
    }
  }else{
    // 다시 켜면 지금 상태부터 저장한다
    if(name==='theme'){ try{ localStorage.setItem('cc-theme',root.getAttribute('data-theme')); }catch(_){} }
    if(name==='progress') LSset('cc_read',[...readSet]);
    if(name==='bookmarks') LSset('cc_bookmarks',[...bmSet]);
    if(name==='quiz') LSset('cc_quiz',quizState);
    renderProgress();
  }
  renderPrefs();
}
legalModal.querySelectorAll('.sw[data-pref]').forEach(sw=>{
  sw.addEventListener('click',()=>setPref(sw.dataset.pref, sw.getAttribute('aria-checked')!=='true'));
});
document.getElementById('swClearAll').addEventListener('click',()=>{
  if(!confirm('이 브라우저에 저장된 진도·퀴즈·테마·북마크·설정값을 모두 삭제합니다. 계속할까요?')) return;
  Object.values(STORE_KEYS).concat([PREF_KEY]).forEach(k=>{ try{localStorage.removeItem(k);}catch(_){} });
  readSet.clear();
  for(const k in quizState) delete quizState[k];
  document.querySelectorAll('.quiz-q').forEach(clearQuizQ);
  document.querySelectorAll('.quiz-retry').forEach(b=>b.hidden=true);
  bmSet.clear(); bmOnly=false; renderBookmarks();
  Object.assign(prefs,{theme:true,progress:true,quiz:true,bookmarks:true,ack:true});
  savePrefs();
  renderQuizChip(); renderProgress(); restartTop(); renderPrefs();
});

// 인쇄 전에 모달·배너를 닫아 둔다(열려 있으면 지면 첫 장을 가린다)
document.getElementById('printBtn')?.addEventListener('click',()=>{
  closeLegal(); closeSearch(); consentEl.classList.remove('show');
  window.print();
});

// --- 최초 방문 안내 ---
const consentEl=document.getElementById('consent');
function ackConsent(){ prefs.ack=true; savePrefs(); consentEl.classList.remove('show'); }
if(!prefs.ack) consentEl.classList.add('show');
document.getElementById('consentOk').addEventListener('click',ackConsent);
document.getElementById('consentPrefs').addEventListener('click',()=>{ ackConsent(); openLegal('storage'); });

// --- PWA Service Worker 등록 ---
if('serviceWorker' in navigator && (location.protocol==='https:' || location.hostname==='localhost' || location.hostname==='127.0.0.1')){
  window.addEventListener('load', ()=>{ navigator.serviceWorker.register('/sw.js').catch(()=>{}); });
}
</script>
</body>
</html>"""

if __name__ == "__main__":
    build()
