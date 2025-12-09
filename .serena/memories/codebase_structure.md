# Codebase Structure

## Current Structure
```
veo_server/
├── .claude/                    # Claude Code 설정 및 에이전트
│   ├── agents/amplifier/       # Amplifier 전문 에이전트들
│   ├── commands/               # 사용자 정의 슬래시 커맨드
│   └── tools/amplifier/        # Amplifier 도구들
├── .serena/                    # Serena MCP 메모리 디렉토리
├── docs/                       # 문서 및 보고서
└── CLAUDE.md                   # 프로젝트 개발 규칙

## Planned Structure (설계 중)
```
veo_server/
├── backend/                    # 백엔드 소스코드
│   ├── app/                    # FastAPI 애플리케이션
│   │   ├── api/                # API 엔드포인트
│   │   ├── core/               # 핵심 설정 및 보안
│   │   ├── models/             # 데이터베이스 모델
│   │   ├── schemas/            # Pydantic 스키마
│   │   ├── services/           # 비즈니스 로직
│   │   └── utils/              # 유틸리티 함수
│   ├── tests/                  # 테스트 코드
│   └── CLAUDE.md               # 백엔드 개발 규칙
├── frontend/                   # 프론트엔드 (향후 계획)
├── docs/                       # 문서
│   ├── reports/                # 에이전트 보고서
│   └── architecture/           # 아키텍처 문서
└── ai_working/                 # 임시 작업 디렉토리
```

## Module Organization
- 각 모듈은 단일 책임 원칙 준수
- 최대 600줄 제한으로 파일 크기 관리
- 명확한 계층 구조 (API Layer → Service Layer → Data Layer)
