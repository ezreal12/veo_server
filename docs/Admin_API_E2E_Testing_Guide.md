# Admin API E2E 테스트 가이드
## Chrome DevTools MCP를 이용한 엔드-투-엔드 테스트

**작성일**: 2025-12-20
**버전**: 1.0
**대상**: QA 엔지니어, 개발자
**테스트 도구**: Chrome DevTools MCP (브라우저 기반)

---

## 1. 개요

### 1.1 목표
Admin API의 5개 엔드포인트를 Chrome DevTools MCP를 사용하여 **실제 브라우저 환경**에서 E2E 테스트합니다.

### 1.2 테스트 범위

| # | 엔드포인트 | HTTP 메소드 | 기능 |
|---|-----------|-----------|------|
| 1 | `/admin/actions` | POST | 관리자 작업 로그 생성 |
| 2 | `/admin/actions/history` | GET | 작업 이력 조회 |
| 3 | `/admin/users/{id}` | PUT | 사용자 관리 (활성화/비활성화/삭제) |
| 4 | `/admin/config` | POST | 시스템 설정 관리 |
| 5 | `/admin/features` | POST | Feature Flags 관리 |

### 1.3 필수 조건
- ✅ Chrome/Chromium 브라우저 설치
- ✅ Chrome DevTools MCP 설정 완료
- ✅ VEO Server API 실행 중 (포트 8001)
- ✅ PostgreSQL 데이터베이스 실행 중
- ✅ Admin 계정 생성 완료
- ✅ Admin JWT 토큰 획득

---

## 2. 사전 준비

### 2.1 Admin 계정 생성

**절차**:
```bash
# 1단계: 일반 사용자로 회원가입
curl -X POST http://127.0.0.1:8001/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@veoserver.com",
    "password": "adminpass123",
    "username": "admin_user"
  }'

# 응답에서 user_id 저장
# {
#   "data": {
#     "id": "<ADMIN_USER_ID>",
#     "email": "admin@veoserver.com",
#     ...
#   }
# }
```

**2단계: PostgreSQL에서 Admin 역할 설정**
```sql
-- PostgreSQL 접속 후 실행
UPDATE users SET role = 'admin' WHERE email = 'admin@veoserver.com';
COMMIT;
```

**3단계: Admin으로 로그인**
```bash
curl -X POST http://127.0.0.1:8001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@veoserver.com",
    "password": "adminpass123"
  }'

# 응답에서 access_token 저장
# {
#   "data": {
    "access_token": "<ADMIN_TOKEN>",
    ...
#   }
# }
```

### 2.2 Chrome DevTools MCP 설정

**Chrome DevTools MCP 초기화**:
```
1. Claude Code에서 Chrome DevTools MCP 활성화
2. new_page() 로 브라우저 창 열기
3. POST Man이나 curl로 프리플라이트 요청 확인
```

**사용 가능 도구**:
- `navigate_page()` - 페이지 이동
- `take_snapshot()` - HTML 구조 캡처 (UID 식별용)
- `click()` - 요소 클릭
- `fill()` - 입력 필드 작성
- `take_screenshot()` - 시각적 검증
- `list_console_messages()` - JavaScript 에러 감지
- `list_network_requests()` - API 호출 확인
- `get_network_request()` - 상세 요청/응답 분석
- `evaluate_script()` - JavaScript 실행 (최후 수단)

---

## 3. Admin API 엔드포인트별 테스트

### 3.1 TC-ADMIN-001: 관리자 작업 로그 생성

**엔드포인트**: `POST /api/v1/admin/actions`

**테스트 시나리오**:

#### 시나리오 A: 정상 요청 (201 Created)

**Phase 1: UI 준비**
```
1. Chrome 탭 열기: http://127.0.0.1:8001/api/v1/admin/actions
2. take_snapshot() 실행 → HTML 구조 확인
3. POST 요청 양식 요소 UID 식별
```

**Phase 2: 데이터 입력 및 요청**
```bash
# curl로 POST 요청 (또는 fetch API 사용)
curl -X POST http://127.0.0.1:8001/api/v1/admin/actions \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "action_type": "USER_DISABLE",
    "target_resource": "user",
    "target_id": "<TARGET_USER_ID>",
    "reason": "Test action log creation"
  }'
```

**Phase 3: 실시간 검증**
```
1. take_screenshot() → 응답 화면 캡처
2. list_console_messages() → JS 에러 없는지 확인
   ✅ No JavaScript Errors
3. list_network_requests() → API 요청 확인
   ✅ POST /api/v1/admin/actions → 201 Created
4. get_network_request() → 응답 본문 검증
   {
     "data": {
       "id": "<LOG_ID>",
       "admin_id": "<ADMIN_ID>",
       "action_type": "USER_DISABLE",
       "target_resource": "user",
       "target_id": "<TARGET_USER_ID>",
       "reason": "Test action log creation",
       "created_at": "2025-12-20T..."
     }
   }
```

**검증 체크리스트**:
- ✅ **Visual Verification**: 응답 JSON 표시
- ✅ **No JavaScript Errors**: 콘솔 에러 없음
- ✅ **API Calls Correct**: POST 요청, 상태 코드 201
- ✅ **Data Rendering**: 응답 필드 완전
- ✅ **User Flow Complete**: 로그 생성 성공

---

#### 시나리오 B: 권한 검증 (403 Forbidden)

**Phase 1: 일반 사용자 토큰 준비**
```bash
# 일반 사용자로 로그인 하여 토큰 획득
curl -X POST http://127.0.0.1:8001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "normaluser@test.com",
    "password": "password123"
  }'
# → $USER_TOKEN 저장
```

**Phase 2: 일반 사용자 토큰으로 요청**
```bash
curl -X POST http://127.0.0.1:8001/api/v1/admin/actions \
  -H "Authorization: Bearer $USER_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "action_type": "USER_DISABLE",
    "target_resource": "user",
    "target_id": "<TARGET_USER_ID>",
    "reason": "Test"
  }'
```

**Phase 3: 에러 검증**
```
1. list_network_requests() → 요청 확인
   ❌ 상태 코드 403 Forbidden
2. get_network_request() → 응답 본문
   {
     "error": "INSUFFICIENT_PERMISSIONS",
     "message": "Admin access required",
     "status_code": 403
   }
3. ✅ RBAC 권한 검증 작동
```

---

### 3.2 TC-ADMIN-002: 작업 이력 조회

**엔드포인트**: `GET /api/v1/admin/actions/history`

**테스트 시나리오**:

#### 시나리오 A: 정상 조회 (200 OK)

```bash
# 관리자 토큰으로 요청
curl -X GET "http://127.0.0.1:8001/api/v1/admin/actions/history?limit=10&offset=0" \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```

**검증**:
```
1. 상태 코드 200 OK ✅
2. 응답 형식:
   {
     "data": [
       {
         "id": "<ACTION_ID>",
         "admin_id": "<ADMIN_ID>",
         "action_type": "USER_DISABLE",
         "target_resource": "user",
         "target_id": "<TARGET_USER_ID>",
         "reason": "...",
         "created_at": "2025-12-20T..."
       },
       ...
     ]
   }
3. 작업 이력이 최신순으로 정렬됨 ✅
```

#### 시나리오 B: 필터링 테스트

```bash
# action_type 필터 적용
curl -X GET "http://127.0.0.1:8001/api/v1/admin/actions/history?action_type=USER_DISABLE&limit=5" \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```

**검증**:
```
- 응답의 모든 action_type이 "USER_DISABLE" ✅
- limit=5로 지정 → 최대 5개 결과 반환 ✅
```

---

### 3.3 TC-ADMIN-003: 사용자 관리

**엔드포인트**: `PUT /api/v1/admin/users/{user_id}`

**테스트 시나리오**:

#### 시나리오 A: 사용자 비활성화

```bash
curl -X PUT "http://127.0.0.1:8001/api/v1/admin/users/<TARGET_USER_ID>" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "action": "disable",
    "reason": "Suspicious activity detected"
  }'
```

**검증**:
```
1. 상태 코드 200 OK ✅
2. 응답:
   {
     "data": {
       "id": "<USER_ID>",
       "email": "user@example.com",
       "status": "inactive",  ← inactive로 변경됨
       "created_at": "2025-12-20T...",
       "updated_at": "2025-12-20T..." ← 방금 갱신됨
     }
   }
3. 데이터베이스 확인:
   SELECT is_active FROM users WHERE id = '<TARGET_USER_ID>';
   → false ✅
```

#### 시나리오 B: 사용자 활성화

```bash
curl -X PUT "http://127.0.0.1:8001/api/v1/admin/users/<TARGET_USER_ID>" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "action": "enable",
    "reason": "Appeal accepted"
  }'
```

**검증**:
```
1. 상태 코드 200 OK ✅
2. status 필드가 "active"로 변경됨 ✅
```

#### 시나리오 C: 사용자 삭제

```bash
curl -X PUT "http://127.0.0.1:8001/api/v1/admin/users/<TARGET_USER_ID>" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "action": "delete",
    "reason": "User requested account deletion"
  }'
```

**검증**:
```
1. 상태 코드 200 OK ✅
2. 응답: 삭제된 사용자 정보 반환
3. DB 확인:
   SELECT COUNT(*) FROM users WHERE id = '<TARGET_USER_ID>';
   → 0 (사용자 완전 삭제) ✅
```

---

### 3.4 TC-ADMIN-004: 시스템 설정 관리

**엔드포인트**: `POST /api/v1/admin/config`

**테스트 시나리오**:

#### 시나리오 A: 설정 생성

```bash
curl -X POST "http://127.0.0.1:8001/api/v1/admin/config" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "video_generation_timeout",
    "value": {
      "timeout_seconds": 300,
      "retry_count": 3
    },
    "description": "Video generation timeout settings"
  }'
```

**검증**:
```
1. 상태 코드 201 Created ✅
2. 응답:
   {
     "data": {
       "id": "<CONFIG_ID>",
       "key": "video_generation_timeout",
       "value": {"timeout_seconds": 300, "retry_count": 3},
       "description": "Video generation timeout settings",
       "created_at": "2025-12-20T...",
       "updated_at": "2025-12-20T..."
     }
   }
```

#### 시나리오 B: 설정 업데이트

```bash
curl -X POST "http://127.0.0.1:8001/api/v1/admin/config" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "key": "video_generation_timeout",
    "value": {
      "timeout_seconds": 600,  ← 300에서 600으로 변경
      "retry_count": 5         ← 3에서 5로 변경
    },
    "description": "Updated timeout settings"
  }'
```

**검증**:
```
1. 상태 코드 200 OK (또는 201) ✅
2. value가 새로운 값으로 업데이트됨 ✅
3. updated_at이 현재 시간으로 갱신됨 ✅
```

---

### 3.5 TC-ADMIN-005: Feature Flags 관리

**엔드포인트**: `POST /api/v1/admin/features`

**테스트 시나리오**:

#### 시나리오 A: Feature Flag 활성화

```bash
curl -X POST "http://127.0.0.1:8001/api/v1/admin/features" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "enable_veo_2_model",
    "enabled": true,
    "description": "Enable VEO-2 model for video generation"
  }'
```

**검증**:
```
1. 상태 코드 201 Created ✅
2. 응답:
   {
     "data": {
       "id": "<FLAG_ID>",
       "name": "enable_veo_2_model",
       "enabled": true,
       "description": "Enable VEO-2 model for video generation",
       "created_at": "2025-12-20T...",
       "updated_at": "2025-12-20T..."
     }
   }
```

#### 시나리오 B: Feature Flag 비활성화

```bash
curl -X POST "http://127.0.0.1:8001/api/v1/admin/features" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "enable_veo_2_model",
    "enabled": false,  ← true에서 false로 변경
    "description": "Disable VEO-2 model temporarily for maintenance"
  }'
```

**검증**:
```
1. 상태 코드 200 OK (또는 201) ✅
2. enabled 필드가 false로 변경됨 ✅
3. updated_at이 현재 시간으로 갱신됨 ✅
```

---

## 4. DevTools MCP 검증 체크리스트

각 엔드포인트 테스트 후 다음 항목을 **모두 확인**해야 합니다:

### ✅ 7가지 필수 검증 항목

| # | 항목 | 확인 방법 | 상태 |
|---|------|---------|------|
| 1 | **Visual Verification** | `take_screenshot()` - 응답 JSON 시각적 확인 | |
| 2 | **No JavaScript Errors** | `list_console_messages()` - 콘솔 에러 없음 | |
| 3 | **API Calls Correct** | `list_network_requests()` - 올바른 엔드포인트, 상태 코드 | |
| 4 | **Data Rendering** | `get_network_request()` - 응답 필드 완전성 | |
| 5 | **User Flow Complete** | 엔드포인트별 비즈니스 로직 성공 (DB 확인) | |
| 6 | **Edge Cases Tested** | 권한 검증, 필드 검증, 리소스 없음 등 | |
| 7 | **Repeated 2-3 Times** | 일관된 동작 확인 (간헐적 오류 없음) | |

---

## 5. 트러블슈팅

### 문제 1: 타임아웃 오류

**증상**:
```
Error: Timeout waiting for element with uid="..."
```

**해결 방법**:
1. `wait_for()` 메소드 사용 (타임아웃 5초 이상)
2. `take_snapshot()` 재실행하여 UID 재확인
3. 타임아웃값을 100초로 증대 (최대값)

### 문제 2: 요소 선택자 오류

**증상**:
```
Error: No element found with uid="..."
```

**해결 방법**:
1. `take_snapshot()` 다시 실행
2. HTML 구조 재분석
3. 올바른 UID 확인
4. 최후 수단: `evaluate_script()`로 JavaScript 직접 실행

### 문제 3: 403 Forbidden 에러

**증상**:
```json
{
  "error": "INSUFFICIENT_PERMISSIONS",
  "message": "Admin access required",
  "status_code": 403
}
```

**원인**: Admin 토큰이 아님 또는 역할이 admin이 아님

**해결 방법**:
1. Admin 토큰 재획득
2. PostgreSQL에서 role 확인: `SELECT role FROM users WHERE email='admin@...'`
3. 필요시 UPDATE: `UPDATE users SET role='admin' WHERE email='...'`

### 문제 4: 권한 검증 실패

**증상**:
일반 사용자 토큰으로도 Admin 엔드포인트 접근 가능

**해결 방법**:
1. 라우터의 `verify_admin` 의존성 확인
2. JWT 페이로드에 `role` 필드 포함 확인
3. 서비스 레이어에서 역할 검증 재확인

---

## 6. 실행 체크리스트

### 테스트 전 확인

- [ ] PostgreSQL 실행 중
- [ ] VEO Server API 실행 중 (포트 8001)
- [ ] Admin 계정 생성 및 역할 설정 완료
- [ ] Admin JWT 토큰 획득
- [ ] Chrome DevTools MCP 활성화
- [ ] 테스트 사용자 3명 이상 생성 (User, Admin 용도)

### 테스트 실행

- [ ] TC-ADMIN-001: 관리자 작업 로그 생성 (정상, 권한 검증)
- [ ] TC-ADMIN-002: 작업 이력 조회 (필터링 포함)
- [ ] TC-ADMIN-003: 사용자 관리 (비활성화, 활성화, 삭제)
- [ ] TC-ADMIN-004: 시스템 설정 (생성, 업데이트)
- [ ] TC-ADMIN-005: Feature Flags (활성화, 비활성화)

### 검증 완료

- [ ] 모든 엔드포인트 정상 응답 (201/200/403)
- [ ] 권한 검증 정상 작동 (403 Forbidden)
- [ ] 데이터베이스 변경사항 검증
- [ ] 7가지 검증 항목 모두 통과
- [ ] 일관성 테스트 2-3회 반복

### 보고

- [ ] 테스트 결과 문서화
- [ ] 스크린샷 수집
- [ ] 발견된 이슈 기록
- [ ] 최종 테스트 보고서 작성

---

## 7. 부록: 빠른 참고

### Admin 계정 설정 (한 번에)

```bash
#!/bin/bash

# 1. 관리자 계정 생성
ADMIN_EMAIL="admin@veoserver.local"
ADMIN_PASSWORD="SecureAdminPass123!"

REG=$(curl -s -X POST http://127.0.0.1:8001/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"$ADMIN_EMAIL\",\"password\":\"$ADMIN_PASSWORD\",\"username\":\"admin\"}")

ADMIN_ID=$(echo $REG | jq -r '.data.id')
echo "✅ Admin 계정 생성: $ADMIN_ID"

# 2. 관리자 역할 설정 (PostgreSQL)
docker exec veo-postgres psql -U veoserver -d veo_db -c \
  "UPDATE users SET role='admin' WHERE id='$ADMIN_ID';"

# 3. 로그인하여 토큰 획득
LOGIN=$(curl -s -X POST http://127.0.0.1:8001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"$ADMIN_EMAIL\",\"password\":\"$ADMIN_PASSWORD\"}")

ADMIN_TOKEN=$(echo $LOGIN | jq -r '.data.access_token')
echo "✅ Admin 토큰: ${ADMIN_TOKEN:0:50}..."

# 4. 토큰 저장
echo "export ADMIN_TOKEN='$ADMIN_TOKEN'" > /tmp/admin_token.sh
source /tmp/admin_token.sh
```

### 한 줄 테스트

```bash
# 관리자 작업 로그 조회
curl -s http://127.0.0.1:8001/api/v1/admin/actions/history \
  -H "Authorization: Bearer $ADMIN_TOKEN" | jq '.data | length'

# → 작업 로그 개수 반환 (예: 3)
```

---

**문서 상태**: 완성 (Ready for QA Testing)
**최종 수정**: 2025-12-20
**담당자**: Claude (VEO Server Team)