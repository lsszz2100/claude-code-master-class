Claude Code에서 모델은 `/model`로 선택하고 추론 강도는 지원되는 경우 `/effort`로 조절합니다. 모델 이름, 사용 가능 여부와 가격은 자주 바뀌므로 이 장에서는 확인 가능한 공식 안내와 선택 절차를 중심으로 설명합니다.

## 최신 모델 확인

Anthropic의 [모델 개요](https://platform.claude.com/docs/en/models/overview)는 현재 모델 ID, 컨텍스트 크기, 출력 한도와 가격을 안내합니다. 모델이 새로 나오거나 계정·제공자에 따라 사용 가능 여부가 달라질 수 있으므로, 강의의 고정 표보다 공식 페이지를 우선 확인하세요.

공식 개요 페이지에 현재 표시된 최신 모델은 다음과 같습니다.

| 모델 | API 모델 ID | 공식 안내에서 강조하는 용도 |
| --- | --- | --- |
| Claude Fable 5.2 | `claude-fable-5-2` | 복잡한 추론과 장기 실행 에이전트 작업 |
| Claude Opus 5.5 | `claude-opus-5-5` | 장기 코딩 작업과 지식 업무 |
| Claude Sonnet 5.5 | `claude-sonnet-5-5` | 속도와 지능의 균형 |
| Claude Haiku 5.5 | `claude-haiku-5-5` | 분류·추출·라우팅 등 대량·저지연 업무 |

모델별 최신 수치와 제공 범위는 [모델 개요](https://platform.claude.com/docs/en/models/overview) 및 [가격 안내](https://platform.claude.com/docs/en/about-claude/pricing)를 확인하세요. API 모델 ID와 Claude Code에서 입력하는 별칭은 서로 다를 수 있습니다.

## Claude Code에서 모델 선택

현재 세션에서 `/model`을 입력하면 선택 가능한 모델을 확인할 수 있습니다. 이름이나 별칭을 직접 입력할 수도 있지만, 별칭은 버전·계정·제공자에 따라 달라질 수 있으므로 [Claude Code 모델 설정 안내](https://code.claude.com/docs/en/model-config)를 확인하세요.

```text
/model
```

`/model`은 세션에서 사용할 모델을 바꾸는 명령입니다. 팀·계정의 허용 모델 목록이나 제공자 설정이 선택을 제한할 수 있습니다. 새 세션의 기본 모델 설정 및 대체 모델 설정도 위 공식 문서를 참고하세요.

## Effort와 추론

일부 모델과 배포 환경은 `effort` 설정을 지원합니다. 지원 단계와 기본값은 모델 및 제공자에 따라 다릅니다. `/effort`를 입력해 현재 세션에서 제공되는 선택지를 확인한 뒤, 작업에 필요한 수준을 고르세요. 모든 모델이 같은 단계를 지원한다고 가정하지 마세요.

```text
/effort
```

높은 effort는 더 많은 추론 자원을 사용할 수 있지만, 결과가 항상 더 정확하거나 비용 효율적이라고 보장하지는 않습니다. 작은 변경에는 낮은 단계부터 사용하고, 복잡하거나 위험도가 높은 작업은 테스트·검토 결과를 기준으로 조정하세요.

## 빠른 모드와 비용

빠른 모드의 지원 모델, 이용 가능 여부와 과금은 바뀔 수 있습니다. 현재 동작은 [Claude Code 모델 설정](https://code.claude.com/docs/en/model-config)과 [Anthropic 가격 안내](https://platform.claude.com/docs/en/about-claude/pricing)에서 확인한 뒤 사용하세요. 속도 배수나 추가 비용을 공식 문서 확인 없이 일반화하지 마세요.

## 모델 선택 실무 절차

1. 작업의 난도·지연 허용치·비용 한도를 정합니다.
2. `/model`에서 계정에 실제 표시되는 모델을 선택합니다.
3. 지원되는 경우 `/effort`를 설정합니다.
4. 결과를 테스트하고, 품질·속도·비용을 측정해 설정을 조정합니다.
5. 모델 ID나 가격을 문서에 적을 때는 공식 자료와 확인 날짜를 함께 기록합니다.

## 핵심 정리

- 현재 모델과 가격은 [Anthropic 모델 개요](https://platform.claude.com/docs/en/models/overview)에서 확인합니다.
- Claude Code의 선택·별칭·폴백 설정은 [공식 모델 설정 문서](https://code.claude.com/docs/en/model-config)를 기준으로 합니다.
- 기능·수치가 공식 페이지에서 확인되지 않으면 사실처럼 단정하지 말고 미확인으로 남깁니다.
