# TEST REPORT: Duplicate Email Registration

**Test Case ID**: TC-AUTH-002
**Date**: 2025-12-20
**Status**: ✅ PASS

## 1. Test Objective

중복 이메일로 회원가입 시도 시 409 Conflict 응답 및 적절한 에러 메시지 반환 검증

## 2. Request Details

### 첫 번째 가입 (성공 예상)

- **Method**: POST
- **URL**: `http://127.0.0.1:8001/api/v1/auth/register`
- **Headers**:
  - `Content-Type: application/json`
- **Body**:
```json
{
  "email": "duplicatetest@example.com",
  "password": "Password123",
  "username": "duplicate1"
}
```

### 두 번째 가입 (중복 이메일 - 실패 예상)

- **Method**: POST
- **URL**: `http://127.0.0.1:8001/api/v1/auth/register`
- **Headers**:
  - `Content-Type: application/json`
- **Body**:
```json
{
  "email": "duplicatetest@example.com",
  "password": "DifferentPass123",
  "username": "duplicate2"
}
```

## 3. Response Details

### 첫 번째 가입 응답

- **Status Code**: 201 Created
- **Response Time**: 0.242757s (243ms)
- **Body**:
```json
{
  "data": {
    "created_at": "2025-12-20T10:57:47.434632Z",
    "updated_at": "2025-12-20T10:57:47.434632Z",
    "id": "cef104a1-5742-49ce-a828-2102e18a9061",
    "email": "duplicatetest@example.com",
    "username": "duplicate1",
    "is_active": true,
    "phone_number": null
  }
}
```

### 두 번째 가입 응답 (중복 이메일)

- **Status Code**: 409 Conflict
- **Response Time**: 0.007833s (8ms)
- **Body**:
```json
{
  "error": {
    "code": "USER_ALREADY_EXISTS",
    "message": "Email duplicatetest@example.com already registered",
    "details": {
      "email": ""
    }
  },
  "timestamp": "2025-12-20T10:57:52.659912+00:00",
  "request_id": "req_6ced3b02ddb8"
}
```

## 4. Validation Results

- ✅ **첫 번째 가입 HTTP 상태 코드 201**: 성공 (201 Created)
- ✅ **두 번째 가입 HTTP 상태 코드 409**: 성공 (409 Conflict)
- ✅ **에러 메시지 포함**: `"Email duplicatetest@example.com already registered"` (명확한 메시지)
- ✅ **에러 코드**: `USER_ALREADY_EXISTS` (구조화된 에러 코드)
- ✅ **timestamp 포함**: `2025-12-20T10:57:52.659912+00:00` (ISO 8601 형식)
- ✅ **request_id 포함**: `req_6ced3b02ddb8` (추적 가능한 요청 ID)
- ✅ **첫 번째 가입 데이터 정상**: user_id, email, username 모두 포함

## 5. Error Analysis

**에러 없음** - 모든 검증 항목 통과

**추가 관찰**:
- 중복 체크 성능 매우 우수 (8ms)
- 첫 번째 가입과 두 번째 가입 간 응답 시간 차이: 243ms vs 8ms
  - 중복 체크는 데이터베이스 삽입 없이 빠르게 처리됨
- 에러 응답 구조가 표준화되어 있음 (error 객체 + timestamp + request_id)

## 6. Screenshots/Evidence

**첫 번째 가입 명령**:
```bash
curl -X POST http://127.0.0.1:8001/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "duplicatetest@example.com", "password": "Password123", "username": "duplicate1"}'
```

**첫 번째 가입 결과**:
```
HTTP Status: 201
Response Time: 0.242757s

{
  "data": {
    "created_at": "2025-12-20T10:57:47.434632Z",
    "updated_at": "2025-12-20T10:57:47.434632Z",
    "id": "cef104a1-5742-49ce-a828-2102e18a9061",
    "email": "duplicatetest@example.com",
    "username": "duplicate1",
    "is_active": true,
    "phone_number": null
  }
}
```

**두 번째 가입 명령 (중복 이메일)**:
```bash
curl -X POST http://127.0.0.1:8001/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "duplicatetest@example.com", "password": "DifferentPass123", "username": "duplicate2"}'
```

**두 번째 가입 결과 (409 Conflict)**:
```
HTTP Status: 409
Response Time: 0.007833s

{
  "error": {
    "code": "USER_ALREADY_EXISTS",
    "message": "Email duplicatetest@example.com already registered",
    "details": {
      "email": ""
    }
  },
  "timestamp": "2025-12-20T10:57:52.659912+00:00",
  "request_id": "req_6ced3b02ddb8"
}
```

## 7. Conclusion

- **테스트 결과**: ✅ PASS
- **예상 결과와 실제 결과 비교**: 완벽히 일치
  - 예상: 첫 번째 가입 201 Created, 두 번째 가입 409 Conflict
  - 실제: 첫 번째 가입 201 Created, 두 번째 가입 409 Conflict
- **이슈 여부**: 없음
- **비고**:
  - 중복 이메일 검증 로직 정상 작동
  - 에러 메시지가 구조화되어 있고 명확함 (error.code, error.message, timestamp, request_id)
  - 중복 체크 성능 우수 (8ms)
  - 보안: 중복 이메일 시도 시 기존 사용자 정보 노출하지 않음
