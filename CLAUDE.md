# Claude Code 프로젝트 개발 규칙
- 사용자에게 답변을 제공할 때만 한국어로 답변합니다.
- **아래 core_development_rules는 반드시 서브 에이전트에도 강조되어야하는 필수 규칙입니다.**
<core_development_rules>
- 이 프로젝트는 **Microsoft Amplifier 기반의 전문 에이전트 시스템**을 활용합니다.
- **업무 단위를 나누어 병렬 수행이 가능한 경우 서브 에이전트를 이용하여 업무를 병렬 수행합니다.**
- **소스코드를 작성하기 전, 사용자에게 요청을 받았을 때는 Serena MCP의 메모리와 코드베이스를 적극적으로 이용하여 먼저 관련 소스코드를 탐색하고 구조를 파악합니다.**
- **프로젝트에 관한 새로운 정보를 알았을 때 Serena MCP를 이용하여 이러한 정보를 메모리에 실시간으로 업데이트합니다.**
- **개발 철학 : 단순하게 개발, 유지보수가 용이하도록 단순하고 명확하게 개발**
- **Serena MCP의 메모리에서 잘못된 정보가 있는 경우, 이를 올바른 정보로 실시간으로 업데이트합니다.**
- **별다른 요청 없이 token compact 요청을 받은 경우 "제가 했던 모든 요청, 당신이 수행했던 모든 작업 과정, 각 작업 과정에서 당신이 수정한 모든 파일 목록은 온전하게 보존하세요."**
</core_development_rules>

## ⚠️ 필수 작업 프로세스 (MANDATORY WORKFLOW)

**모든 작업은 반드시 다음 순서를 따라야 합니다:**

1. **요청 분석**: 사용자 요청을 완전히 이해하고 작업 범위 파악
2. **작업 분할**: 병렬 수행 가능한 독립적 작업 단위로 분할
3. **에이전트 계획**: 각 작업에 적합한 전문 에이전트 선정 및 실행 순서 결정
4. **계획 승인**: 에이전트 활용 계획을 사용자에게 제시하고 승인 받음
5. **병렬 실행**: Task 도구로 독립적 에이전트들을 동시에 실행
6. **순차 실행**: 의존성 있는 작업은 순서대로 실행
7. **결과 통합**: 각 에이전트 결과를 통합하여 최종 산출물 생성
8. **즉시 저장**: 모든 작업물을 파일로 즉시 저장

**위 프로세스를 따르지 않으면 작업 효율성이 현저히 저하되고 프로젝트 품질이 떨어집니다.**
---

## 📂 프로젝트 구조 및 규칙 파일

```
IBK_Project/
├── CLAUDE.md                              # 전체 프로젝트 규칙 (이 파일)
├── backend/CLAUDE.md                      # 백엔드 전용 개발 규칙
├── frontend/CLAUDE.md                     # 프론트엔드 전용 개발 규칙
├── CLAUDE_CODE_DEVELOPMENT_WORKFLOW.md    # 통합 개발 워크플로우 가이드
└── CLAUDE_CODE_TOOLS_INSTALLATION_GUIDE.md # 도구 설치 가이드
```

### 영역별 규칙 참조
- **백엔드**: `backend/CLAUDE.md` - MSA, FastAPI, curl 테스트, PostgreSQL
- **프론트엔드**: `frontend/CLAUDE.md` - Next.js, shadcn/ui, Chrome DevTools MCP, 단순 상태 관리

---

## 🎯 전체 프로젝트 공통 규칙

### 1. 소스코드 관리
- 각 소스코드 파일은 최대 **600줄** 유지
- 파일 길어지면 별도 파일로 분리
- 재사용 가능한 코드는 모듈화

### 2. 테스트 및 검증

#### ⚠️ 작업 완료 조건 (CRITICAL)
**프론트엔드/UI 기능 수정 후 반드시 Chrome DevTools MCP로 검증을 완료해야 "작업 완료"로 간주합니다.**
- ❌ 코드 수정만으로는 작업 미완료
- ❌ 터미널 테스트(curl)만으로는 작업 미완료
- ✅ Chrome DevTools MCP로 실제 브라우저에서 동작 확인 **필수**
- ✅ 스크린샷 증거 수집 **필수** (UI 검증)

#### 검증 도구별 규칙
- 수정 후 즉시 테스트 수행
- **백엔드**: `curl` 도구만 사용 (또는 단독 테스트 필요 시만 사용)
- **프론트엔드**: Chrome DevTools MCP만 사용 (권장) - **필수 검증**
- **Chrome DevTools MCP 규칙**:
  - ✅ **클릭, 텍스트 입력, 그외 등 UI와 상호작용을 하기 전에 반드시 html,xpath를 확인하는 등 실제 상호작용할 UI 정보를 알아낸 다음 상호작용 시도**
  - ✅ 타임아웃 값: **최소 5초 이상** 설정
  - ✅ MCP 오류 발생 시: **MCP와 브라우저 재시작 필수**, **MCP 서비스를 임의로 종료/재시작/kill 하는 것을 엄격히 금지, 브라우저만 재시작 가능**
    - MCP 오류 종류: "browser already running", "connection refused", "timeout" 등
  - ✅ 프론트엔드 테스트 우선: curl은 백엔드 단독 검증 시만 사용
  - ✅ 모든 API 기능: DevTools MCP로 검증 (클릭, 입력, 렌더링, API 호출 추적)
  - ✅ 스크린샷 기반 비교: UI/UX 검증 시 스크린샷 수집 **필수**
- 문제 발견 시 상세 브리핑 후 근본 원인 파악

### 3. 데이터 진실성
- 실제 데이터만 사용 (Virtual, Mock, Fake 금지)
- 모든 결과 보고/에러 추적은 로그 기반

### 4. 개발 프로세스
- 순차적 단계별 개발
- 각 단계 도구는 웹 검색 필수
- 가장 중요한 작업부터 시작
- 테스트 완료 후 사용자 승인 대기

### 5. 로깅 및 에러 처리
- 상세한 로그 작성 (에러 발생 시 즉시 추적 가능)
- 에러 발생 시 웹 검색으로 정보 수집
- 하드코딩된 예외 처리 금지
- 에러 메시지 정상 출력이 표준


## 🚀 Amplifier 핵심 기능 활용

### 1. 🤖 Specialized Agents (전문 에이전트 시스템)

#### 주요 에이전트
**개발**: `zen-architect`, `modular-builder`, `bug-hunter`, `test-coverage`, `api-contract-designer`
**분석/최적화**: `security-guardian`, `performance-optimizer`, `database-architect`, `integration-specialist`, `analysis-engine`
**지식**: `insight-synthesizer`, `knowledge-archaeologist`, `concept-extractor`, `ambiguity-guardian`, `pattern-emergence`
**메타**: `subagent-architect`, `post-task-cleanup`, `content-researcher`, `amplifier-cli-architect`, `contract-spec-author`, `module-intent-architect`, `visualization-architect`

#### 필수 규칙 (MANDATORY)

**⚠️ 사용자의 요청이 병렬 작업 가능할 경우 반드시 병렬 작업 수행**

**작업 전 계획 수립 (MUST)**
- 사용할 에이전트, 실행 순서, 병렬 가능 여부, 전달 정보 결정
- 사용자 승인 필수
- **계획 없이 작업 시작 절대 금지**

**Task 도구 사용 (MUST)**
- ❌ 직접 코드 작성/분석
- ✅ 항상 Task 도구로 에이전트 실행

**병렬 실행 (PARALLEL MANDATE)**
- 의존성 없는 작업은 반드시 병렬 실행
- 예: `api-contract-designer` + `database-architect` (동시)
- 예: `security-guardian` + `test-coverage` + `performance-optimizer` (동시)

**에이전트 산출물 저장 (MUST)**
- ✅ 모든 에이전트 산출물은 **보고서 파일로 저장** (`docs/reports/` 또는 `ai_working/`)
- ✅ 보고서 형식: Markdown (`*.md`) 또는 JSON (`*.json`)
- ❌ 사용자에게 **직접 브리핑하지 않음** (파일로만 제공)
- ❌ 콘솔/터미널에 장문의 분석 결과 출력 금지
- ✅ 사용자는 보고서 파일을 통해 모든 분석/검증 결과 확인
- **보고서 저장 위치**:
  - 프로젝트 분석/설계: `docs/reports/[PHASE]/[agent]_report_[timestamp].md`
  - 커밋/병합 분석: `docs/merge_conflict_reports/[report_timestamp].md`
  - 임시 산출물: `ai_working/[session]/[report].md`

