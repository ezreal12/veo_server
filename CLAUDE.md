# Claude Code 프로젝트 개발 규칙
- 사용자에게 답변을 제공할 때만 한국어로 답변합니다.
- **서버 실행시 프론트엔드 서버에서 오류가 발생한다면 "improved-server-control.sh stop" 명령과 "start-dev.sh --auto" 명령을 순서대로 실행해주세요.**

---

## 필수 규칙: 모든 업무는 Claude Code Skills 기반 개발 필수

### 🔴 **강력한 강조 사항**

#### **1️⃣ 모든 업무 시작 전 스킬 탐색 필수**

```
✅ 올바른 방식:
  1. 업무 분석 (무엇을 해야 하는가?)
  2. 스킬 탐색 (관련된 Claude Code 스킬이 있는가?)
  3. 스킬 사용 (스킬이 있으면 반드시 사용)
  4. 업무 실행

❌ 잘못된 방식:
  1. 업무 분석
  2. 바로 코드 작성/수정 (스킬 확인 없음)

규칙: "No skill search, no task start"
      스킬 탐색 없이는 업무 시작 금지
```

#### **2️⃣ 핵심 3가지 스킬 필수 사용**

| 스킬 | 강제성 | 사용 시점 |
|------|-------|---------|
| **dispatching-parallel-agents** | 🔴 **필수** | 병렬 가능한 모든 작업 (단계/모듈 분리 가능한 경우) |
| **subagent-driven-development** | 🔴 **필수** | 순차적으로 작업해야 하는 경우 |
| **using-superpowers** | 🔴 **필수** | 모든 업무 시작 전 + 업무 단계 변화 시 (스킬 탐색) |

#### **3️⃣ 서브 에이전트도 동일하게 스킬 탐색 필수**

```
서브 에이전트 생성 시 반드시 포함할 지시사항:

"이 작업을 시작하기 전에:
 1. using-superpowers 스킬로 관련된 Claude Code 스킬 확인
 2. 찾은 스킬 전부 사용
 3. 스킬 사용 결과를 명확히 보고
 4. 그 후에 실제 작업 수행"
```

**예시**: dispatching-parallel-agents로 3개 버그 수정 시
```
Task 1 (버그 1 수정):
  → "이 버그 수정 전에 using-superpowers로 스킬 찾기"
  → 적절한 스킬 적용 (systematic-debugging, devtools-mcp-testing 등)
  → 스킬 사용 결과 보고 후 버그 수정

Task 2 (버그 2 수정):
  → "이 버그 수정 전에 using-superpowers로 스킬 찾기"
  → 적절한 스킬 적용
  → 스킬 사용 결과 보고 후 버그 수정

Task 3 (버그 3 수정):
  → "이 버그 수정 전에 using-superpowers로 스킬 찾기"
  → 적절한 스킬 적용
  → 스킬 사용 결과 보고 후 버그 수정
```

---

### 📋 **스킬 탐색 체크리스트** (모든 업무마다 필수)

- [ ] **Step 1**: 업무 유형 파악 (새 기능? 버그? 리팩토링? 등)
- [ ] **Step 2**: `using-superpowers` 개념으로 관련 스킬 탐색
- [ ] **Step 3**: 찾은 모든 스킬 나열
- [ ] **Step 4**: 각 스킬 사용 순서 결정
- [ ] **Step 5**: **병렬 가능한 작업 분석** (이 단계가 가장 중요!)
  - 업무를 세부 단계/모듈로 분리할 수 있는가?
  - 각 단계/모듈이 독립적으로 수행 가능한가?
  - 병렬 수행 가능한 부분이 있는가?
  - → 있으면 `dispatching-parallel-agents` + 각 에이전트에서 Step 1-7 반복
- [ ] **Step 6**: 스킬 사용 시작 (사용 공지 필수)
- [ ] **Step 7**: 스킬 적용 결과 명확히 보고
- [ ] **Step 8**: 실제 업무 수행

---

### ⚡ **중요: 업무 단계 변화 시 필수 검토** (이 규칙이 최우선!)

**모든 업무 단계가 바뀌거나 새로운 업무를 지시받을 때마다 다음 2가지를 반드시 검토하세요:**

#### **검토 1️⃣: 현재 단계에 적합한 스킬이 있는가?**

```
업무 단계 변화 시:
  1. 현재 단계 분석
  2. using-superpowers로 적합한 스킬 탐색 필수
  3. 스킬이 있으면 반드시 사용
  4. 없으면 코드 수행

❌ 잘못된 예:
  "이 단계는 간단하니까 스킬 없이 진행"

✅ 올바른 예:
  "이 단계 전에 스킬 탐색"
  → systematic-debugging 또는 devtools-mcp-testing 발견 → 사용
```

#### **검토 2️⃣: 현재 단계를 병렬로 수행할 수 있는 방법이 있는가?**

```
업무 단계 변화 시:
  1. 현재 단계를 세부 작업으로 분리할 수 있는가?
  2. 각 작업이 독립적인가?
  3. 병렬 수행이 가능한가?

❌ 잘못된 생각:
  "3개 이상의 독립적 버그가 아니니까 순차로 진행"
  → 2개의 독립적 부분도 병렬 가능!

✅ 올바른 생각:
  "이 단계를 세부 작업으로 나누면?"
  → 2개의 독립적 부분 발견 → dispatching-parallel-agents
  → 각 에이전트에서 Step 1-8 반복
```

**구체적 예시**:

```
무거운 업무: "배너 기능 개발"

❌ 잘못된 처리:
  "이건 1개 업무니까 순차로 진행"
  1. DB 스키마 설계 → API 구현 → UI 개발 → 통합 테스트

✅ 올바른 처리:
  1. 업무 분석 → 3개 독립 단계 발견
     - 단계 A: DB 스키마 설계
     - 단계 B: API 구현
     - 단계 C: UI 개발

  2. using-superpowers로 각 단계의 스킬 탐색

  3. 병렬 가능성 검토 → A, B 병렬 가능 (C는 B 완료 후)

  4. dispatching-parallel-agents 사용:
     - 에이전트 1: 단계 A 수행 (DB 스킬 탐색 → TDD 적용)
     - 에이전트 2: 단계 B 수행 (API 스킬 탐색 → TDD 적용)
     [A, B 동시 실행]

  5. A, B 완료 후 에이전트 3:
     - 단계 C 수행 (UI 스킬 탐색 → TDD 적용)

  6. 통합 테스트 (verification-before-completion)
```

---

### 🎯 **기본 시나리오별 스킬 사용**

**새 기능 개발 (백엔드)**:
```
using-superpowers
→ brainstorming (스킬 확인)
→ writing-plans (스킬 확인)
→ verification-before-completion (필수)
```

**새 기능 개발 (프론트엔드)**:
```
using-superpowers
→ brainstorming (스킬 확인)
→ writing-plans (스킬 확인)
→ devtools-mcp-testing (필수!) ← 프론트엔드 테스트
   - Phase 1: UI 상호작용 준비
   - Phase 2: UI 상호작용 실행
   - Phase 3: 실시간 검증
   - Phase 4: 에러 처리 (필요시)
   - Phase 5: JavaScript 실행 (필요시)
   - Verification Checklist: 7항목 모두 통과
→ verification-before-completion (필수)
```

**버그 수정 (3+ 독립적)**:
```
using-superpowers
→ dispatching-parallel-agents (필수)
→ 각 에이전트에서:
   - using-superpowers 다시 실행
   - systematic-debugging 또는 devtools-mcp-testing 적용
   - 결과 보고
→ verification-before-completion (필수)
```

**버그 수정 (의존성 있는)**:
```
using-superpowers
→ subagent-driven-development (필수)
→ 각 단계마다:
   - using-superpowers 다시 실행
   - systematic-debugging 또는 devtools-mcp-testing 적용
   - 코드 리뷰
   - 결과 보고
→ verification-before-completion (필수)
```

**🔴 중요: 프론트엔드 UI 기능 테스트 MUST-DO**

**프론트엔드가 포함된 모든 기능의 경우:**
```
❌ 이렇게 하지 마세요:
  1. 코드 수정 완료
  2. "작업 완료!" 선언
  3. (브라우저 테스트 없음)

✅ 이렇게 하세요:
  1. 코드 수정 완료
  2. devtools-mcp-testing 스킬 로드
  3. Phase 1-5 워크플로우 실행
  4. 7항목 Verification Checklist 통과 ← 매우 중요!
  5. "작업 완료!" 선언
```

**검증 체크리스트 (프론트엔드)**:
```
☑️ Visual Verification: 스크린샷으로 확인
☑️ No JavaScript Errors: 콘솔 에러 없음
☑️ API Calls Correct: 올바른 API 호출
☑️ Data Rendering: 올바른 데이터 표시
☑️ User Flow Complete: 모든 작업 완료
☑️ Edge Cases Tested: 예외 상황 테스트
☑️ Repeated 2-3 Times: 일관된 동작

→ 모두 통과 = 작업 진정한 "완료"
```

---

## 📂 프로젝트 구조 및 규칙 파일

```
IBK_Project/
├── CLAUDE.md                                  # 전체 프로젝트 규칙 (이 파일)
├── docs/CLAUDE_SKILLS_METHODOLOGY.md          # Claude Code Skills 기반 개발 방법론
├── backend/CLAUDE.md                          # 백엔드 전용 개발 규칙
├── frontend/CLAUDE.md                         # 프론트엔드 전용 개발 규칙
├── skills/                                    # Claude Code Skills (27개 설치)
└── docs/reports/skills_installation/          # 스킬 설치 리포트
```

### 영역별 규칙 참조
- **백엔드**: `backend/CLAUDE.md` - MSA, FastAPI, curl 테스트, PostgreSQL
- **프론트엔드**: `frontend/CLAUDE.md` - Next.js, shadcn/ui, Chrome DevTools MCP, 단순 상태 관리
- **스킬 방법론**: `docs/CLAUDE_SKILLS_METHODOLOGY.md` - 병렬 에이전트, TDD, 검증 규칙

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

#### 🔴 **필수 스킬: `devtools-mcp-testing`**

**모든 프론트엔드 기능 테스트 시 반드시 `devtools-mcp-testing` 스킬을 사용하세요.**

이 스킬은 DevTools MCP를 이용한 엄격한 UI 테스트 및 검증 방법론을 제공합니다:

**적용 범위** (다음의 경우 필수):
- ✅ 프론트엔드 UI 컴포넌트 구현
- ✅ 프론트엔드와 백엔드 통합 기능
- ✅ UI 관련 버그 수정
- ✅ 프론트엔드만 개발된 기능
- ✅ "프론트엔드가 연동되어 있거나, 프론트엔드만 개발된 모든 기능"

**제외 범위** (이 스킬을 사용하지 않음):
- ❌ 백엔드 API만 존재하고 프론트엔드 없는 기능

**스킬의 5-Phase 워크플로우**:

| Phase | 설명 | 주요 검증 |
|-------|------|---------|
| **Phase 1** | UI 상호작용 준비 | HTML 구조 캡처, 요소 UID 식별 |
| **Phase 2** | UI 상호작용 실행 | 클릭, 입력, 키 입력 등 사용자 작업 |
| **Phase 3** | 실시간 검증 | 스크린샷, JS 콘솔, 네트워크 모니터링 |
| **Phase 4** | 에러 처리 & 디버깅 | 타임아웃, 요소 미찾음, JS 에러, 잘못된 상태 |
| **Phase 5** | JavaScript 실행 | 최후 수단: 직접 DOM 조작 |

**스킬의 검증 체크리스트** (모두 통과해야 "완료"):
1. ✅ **Visual Verification**: 스크린샷으로 UI 변화 확인
2. ✅ **No JavaScript Errors**: `list_console_messages()` 오류 없음
3. ✅ **API Calls Correct**: 올바른 엔드포인트, 상태 코드 200
4. ✅ **Data Rendering**: 폼 필드/표시에 올바른 값
5. ✅ **User Flow Complete**: 모든 의도된 작업 완료
6. ✅ **Edge Cases Tested**: 잘못된 입력, 빈 상태, 오류 상태
7. ✅ **Repeated 2-3 Times**: 일관된 동작, 간헐적 아님

**사용 방법**:
```
1. using-superpowers로 스킬 확인
   → devtools-mcp-testing 발견

2. devtools-mcp-testing 스킬 로드
   → SKILL.md 로드

3. Core Testing Workflow (Phase 1-5) 실행
   → 각 Phase별 구체적 가이드 제공

4. Verification Checklist 검증
   → 7항목 모두 통과 시 "작업 완료"
```

**상세 가이드**: `.claude/skills/devtools-mcp-testing/SKILL.md`
- `references/devtools-mcp-workflow.md`: 19개 메소드 상세 레퍼런스
- `references/troubleshooting.md`: 5가지 이슈별 해결책

#### 검증 도구별 규칙
- 수정 후 즉시 테스트 수행
- **백엔드**: `curl` 도구만 사용 (또는 단독 테스트 필요 시만 사용)
- **프론트엔드**: Chrome DevTools MCP만 사용 (권장) - **필수 검증**
- **Chrome DevTools MCP 규칙** (devtools-mcp-testing 스킬에서 상세히 다룸):
  - ✅ **클릭, 텍스트 입력, 그외 등 UI와 상호작용을 하기 전에 반드시 html,xpath를 확인하는 등 실제 상호작용할 UI 정보를 알아낸 다음 상호작용 시도**
  - ✅ 타임아웃 값: **최소 5초 이상** 설정 (최대 100초까지 확대 가능)
  - ✅ **MCP 오류 대응 규칙** (devtools-mcp-testing 스킬 참조):
    - 타임아웃 오류 반복 시: 타임아웃값을 100초 이상의 최대값으로 증대
    - xpath/html을 재확인하여 올바른 선택자 검증
    - 그래도 실패하면 evaluate_script()로 JavaScript 직접 실행
    - 마지막 수단: close_page() → new_page()로 브라우저 재시작
    - 자세한 가이드: devtools-mcp-testing 스킬 → troubleshooting.md
  - ✅ 프론트엔드 테스트 우선: curl은 백엔드 단독 검증 시만 사용
  - ✅ 모든 API 기능: DevTools MCP로 검증 (클릭, 입력, 렌더링, API 호출 추적)
  - ✅ 스크린샷 기반 비교: UI/UX 검증 시 스크린샷 수집 **필수**
- 문제 발견 시 상세 브리핑 후 근본 원인 파악 (devtools-mcp-testing 스킬 Phase 4 참조)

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

### 6. 프로젝트 실행 및 관리

#### 🚀 개발 환경 시작

**자동 시작 (권장)**
```bash
./start-dev.sh --auto
# 또는
./quick-start.sh
```

**수동 시작**
```bash
./start-dev.sh  # 프론트엔드 실행 방식 선택 가능
```

#### 📊 서비스 상태 확인

```bash
./improved-server-control.sh status
# 출력: 모든 서비스 상태 및 접속 URL
```

#### 🛠️ 서비스 관리 명령어

| 명령어 | 기능 | 용도 |
|--------|------|------|
| `start` | 모든 서비스 시작 | 서버 부팅 후 첫 시작 |
| `stop` | 모든 서비스 중단 | 서버 종료 전 |
| `restart` | 모든 서비스 재시작 | 문제 발생시 (가장 많이 사용) |
| `clean` | 포트 충돌 정리 | 포트 오류시 |
| `logs` | 백엔드 로그 실시간 조회 | 문제 원인 파악 |

**사용법**
```bash
./improved-server-control.sh status     # 상태 확인
./improved-server-control.sh restart    # 재시작 (99% 문제 해결)
./improved-server-control.sh clean      # 포트 정리 후 재시작
./improved-server-control.sh stop       # 전체 중지
./improved-server-control.sh logs       # 로그 확인
```

#### 🌐 서비스 포트 정보

| 서비스 | 포트 | 접속 URL | 설명 |
|--------|------|---------|------|
| **Nginx (리버스 프록시)** | **80** | **http://localhost** | **권장 - 프론트엔드 + API 라우팅** |
| 프론트엔드 (로컬 npm dev) | 3000 | http://localhost:3000 | 개발 서버 (Nginx 뒤에서 실행) |
| 사용자 서비스 | 18001 | http://localhost:18001/docs | Docker 컨테이너 |
| 채팅 서비스 | 18002 | http://localhost:18002/docs | Docker 컨테이너 |
| 연구 서비스 | 18003 | http://localhost:18003/docs | Docker 컨테이너 |
| 콘텐츠 서비스 | 18004 | http://localhost:18004/docs | Docker 컨테이너 |
| Redis | 16379 | 내부 통신용 | Docker 컨테이너 |

#### 🚨 응급상황 대응 (3단계)

**문제 발생시 아래 순서대로 실행:**

```bash
# 1단계: 포트 정리 (90% 문제 해결)
./improved-server-control.sh clean

# 2단계: 전체 재시작 (99% 문제 해결)
./improved-server-control.sh restart

# 3단계: 그래도 안 되면 로그 확인
./improved-server-control.sh logs
docker-compose logs -f <service-name>
```

#### 💡 개발 중 테스트 및 검증

**백엔드 API 테스트**
```bash
# 서비스 상태 확인
./improved-server-control.sh status

# API 테스트 방법 1: Nginx 리버스 프록시 (권장 - 포트 80)
curl http://localhost/api/v1/users            # 사용자 목록
curl http://localhost/api/v1/chat/v2/sessions # 채팅 세션

# API 테스트 방법 2: 직접 백엔드 서비스 (개발/디버깅용)
curl http://localhost:18001/api/v1/users      # 사용자 서비스
curl http://localhost:18002/api/v1/chat       # 채팅 서비스
curl http://localhost:18003/api/v1/research   # 연구 서비스
curl http://localhost:18004/api/v1/content    # 콘텐츠 서비스
curl http://localhost:18001/health            # 헬스체크

# 로그 확인
docker-compose logs -f user-service
docker-compose logs -f nginx
```

**프론트엔드 개발 (Hot Reload)**
```bash
cd frontend
npm run dev
# 코드 수정 후 자동으로 반영됨
```

**서비스 재시작**
```bash
# 특정 서비스만 재시작
docker-compose restart user-service
docker-compose restart chat-service

# 전체 재시작
./improved-server-control.sh restart
```

#### ⚠️ 주의사항

- ❌ Docker 명령어 직접 사용 금지: `docker stop`, `docker rm` 등
- ❌ 포트를 수동으로 죽이지 않기: `kill -9` 등
- ❌ 여러 명령어를 동시에 실행하지 않기
- ✅ 항상 `improved-server-control.sh` 스크립트만 사용
- ✅ 명령어 완료 후 `status` 명령으로 상태 확인

#### 📚 추가 정보

- **상세 가이드**: `README.md` 참조
- **초보 운영자 가이드**: README.md의 "🆘 초보 운영자를 위한 문제해결 가이드"
- **API 문서**: 각 서비스의 `/docs` 엔드포인트 접속

---

## 🚀 Claude Code Skills 기반 개발 (병렬/서브 에이전트 중심)

### 📊 설치 현황
**27개 스킬 설치 완료** - 병렬 에이전트, TDD, 검증 기반 개발 방법론

---

### ⭐ 핵심 3가지 스킬

| 스킬 | 사용 시점 | 특징 |
|------|---------|------|
| **dispatching-parallel-agents** | 3+ 독립적 문제 | 병렬 실행 (동시 다중 에이전트) |
| **subagent-driven-development** | 단계별 순차 개발 | 순차 실행 (각 단계마다 리뷰) |
| **using-superpowers** | 모든 작업 전 | 관련 스킬 확인 (필수) |

**선택 기준**:
- **3+ 독립적 문제 + 공유 상태 없음** → `dispatching-parallel-agents` (병렬)
- **단계별 순차 + 코드 리뷰 필요** → `subagent-driven-development` (순차)

---

### 🔴 필수 규칙 3가지

**Rule 1**: 모든 작업 전 `using-superpowers` 실행 (스킬 확인 필수)

**Rule 2**: 프로덕션 코드 작성 전 반드시 계획/설계 수행 (writing-plans 스킬 참조)
- 구현 전 전략 수립
- 아키텍처/구조 설계
- 단계별 실행 계획 수립

**Rule 3**: 작업 완료 주장 전 반드시 실제 검증 수행 (증거 필수)
- 테스트 결과, 빌드 성공, UI 스크린샷, 버그 재현 등 증거 포함
- 프론트엔드: devtools-mcp-testing 스킬로 검증 필수

---

### 📋 빠른 가이드

**새 기능 개발 (백엔드)**:
```
using-superpowers → brainstorming → writing-plans
→ requesting-code-review → verification-before-completion
```

**새 기능 개발 (프론트엔드) ⭐ MUST-USE devtools-mcp-testing**:
```
using-superpowers → brainstorming → writing-plans
→ 🔴 devtools-mcp-testing (필수!) - Phase 1-5 워크플로우
→ requesting-code-review → verification-before-completion
```

**버그 수정 (3+ 독립적)**:
```
dispatching-parallel-agents (각 버그마다 에이전트)
→ systematic-debugging 또는 devtools-mcp-testing
→ verification-before-completion (모든 버그 확인)
```

**버그 수정 (의존성 있는)**:
```
subagent-driven-development (단계별 순차)
→ systematic-debugging + devtools-mcp-testing
→ verification-before-completion
```

**🔴 핵심: 프론트엔드 기능 = devtools-mcp-testing 필수**

프론트엔드/UI 기능이 조금이라도 포함되면 반드시 `devtools-mcp-testing` 스킬을 사용하세요:
- ✅ Phase 1-5 워크플로우
- ✅ 7항목 Verification Checklist
- ✅ 4가지 에러 처리 시나리오
- ✅ 5가지 이슈별 트러블슈팅

**스킬 위치**: `.claude/skills/devtools-mcp-testing/SKILL.md`

---

### 📚 상세 문서

**전체 스킬 가이드**: `docs/CLAUDE_SKILLS_METHODOLOGY.md`
- 27개 스킬 전체 분류
- 스킬 의존성 및 워크플로우
- 학습 경로 및 예시

**설치 리포트**: `docs/reports/skills_installation/FINAL_INSTALLATION_REPORT.md`

---

## 🎯 **devtools-mcp-testing 스킬** (프론트엔드 필수)

### 📍 스킬 위치
`.claude/skills/devtools-mcp-testing/SKILL.md`

### 📋 스킬 구성
1. **SKILL.md** - 핵심 가이드 (217줄)
   - Phase 1-5 워크플로우
   - 4가지 에러 처리 시나리오
   - 7항목 검증 체크리스트

2. **references/devtools-mcp-workflow.md** - 메소드 레퍼런스 (451줄)
   - 19개 DevTools MCP 메소드
   - 각 메소드 상세 설명 및 예제
   - 3가지 실전 패턴

3. **references/troubleshooting.md** - 문제 해결 (641줄)
   - 5가지 일반적 문제
   - 45개 단계별 해결책
   - 근본 원인 분석 가이드

### 🔴 **필수 사항 (MUST-DO)**

프론트엔드/UI 기능이 포함된 모든 작업:
```
✅ 반드시 devtools-mcp-testing 스킬 사용
✅ Phase 1-5 워크플로우 실행
✅ 7항목 Verification Checklist 모두 통과
✅ 오류 없을 때까지 반복 테스트
```

### 📊 검증 체크리스트
```
1. Visual Verification - 스크린샷 확인
2. No JavaScript Errors - 콘솔 에러 없음
3. API Calls Correct - API 호출 정확성
4. Data Rendering - 데이터 표시 정확성
5. User Flow Complete - 사용자 흐름 완성
6. Edge Cases Tested - 예외 상황 테스트
7. Repeated 2-3 Times - 일관된 동작
```

모두 통과해야 "작업 완료"

### 🔗 참고 문서
- **검증 보고서**: `DEVTOOLS_MCP_TESTING_SKILL_VERIFICATION_REPORT.md`
- **스킬 실전 가이드**: `.claude/skills/devtools-mcp-testing/SKILL.md` 참조

---
