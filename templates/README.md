# 스타터 템플릿 · Starter templates (MIT)

필요한 파일만 프로젝트 루트에 같은 경로로 복사하세요. 기존 설정이 있으면 필요한 항목만 병합하세요.

Copy selected files to the same paths under your project root. Merge entries into existing settings.

| 장 / Chapter | 파일 / File | 용도 / Use |
|---|---|---|
| 6 | [CLAUDE.md](CLAUDE.md) | 꺾쇠 부분에 프로젝트 규칙과 명령 작성 / Replace placeholders with project rules and commands |
| 7 | [code-reviewer.md](.claude/agents/code-reviewer.md) | 읽기 전용 코드 리뷰 / Read-only code review |
| 9 | [settings.json](.claude/settings.json) | Edit 또는 Write 성공 후 파일 자동 포맷 / Format the file after a successful Edit or Write |

`.claude/settings.json`의 훅 명령은 강의 9장 매처 예시(`jq -r '.tool_input.file_path' | xargs npx prettier --write`)를 안전하게 다듬어 빈 경로를 거르고 로컬 Prettier를 사용합니다.
9장 예시는 파일을 다시 씁니다. 프로젝트 루트에서 실행하며 `jq`와 로컬 `node_modules/.bin/prettier`가 필요합니다.

The hook command in `.claude/settings.json` is a safer variant of the Chapter 9 matcher example (`jq -r '.tool_input.file_path' | xargs npx prettier --write`) that skips empty paths and uses local Prettier.
The chapter 9 hook rewrites files. Run from the project root with `jq` and a local `node_modules/.bin/prettier` available.
