# TEST REPORT: User Login

**Test Case ID**: TC-AUTH-003
**Date**: 2025-12-20
**Status**: ✅ PASS

## 1. Test Objective

로그인 API 호출 시 200 OK 응답 및 JWT 토큰 발급 검증

## 2. Request Details

- **Method**: POST
- **URL**: `http://127.0.0.1:8001/api/v1/auth/login`
- **Headers**:
  - `Content-Type: application/json`
- **Body**:
```json
{
  "email": "testuser001@example.com",
  "password": "TestPassword123"
}
```

## 3. Response Details

- **Status Code**: 200 OK
- **Response Time**: 0.273853s (274ms)
- **Body**:
```json
{
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyX2lkIjoiNjExZDRlMDctMTkxYy00NDhiLWJhNDctMWQ3YjllOTg5Yzg3Iiwicm9sZSI6InVzZXIiLCJleHAiOjE3NjYyMjkyMTIsImlhdCI6MTc2NjIyODMxMiwiaXNzIjoidmVvLXNlcnZlciIsInR5cGUiOiJhY2Nlc3MifQ.5-Gr_0PgE0sr3ESgiqSk3UVRiF9gqk2h9uYlmUYFnxM",
    "token_type": "bearer",
    "expires_in": 900,
    "user_id": "611d4e07-191c-448b-ba47-1d7b9e989c87"
  }
}
```

## 4. Validation Results

- ✅ **HTTP 상태 코드 200**: 성공 (200 OK)
- ✅ **access_token 포함**: JWT 형식 토큰 반환
  - 토큰: `eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...` (유효한 JWT 형식)
- ✅ **token_type = "bearer"**: 정확한 값 반환
- ✅ **expires_in 포함**: `900` (15분 = 900초)
- ✅ **user_id 포함**: `611d4e07-191c-448b-ba47-1d7b9e989c87` (TC-AUTH-001에서 생성한 사용자 ID와 일치)

### JWT 토큰 디코딩 결과

**Header**:
```json
{
  "alg": "HS256",
  "typ": "JWT"
}
```

**Payload**:
```json
{
  "user_id": "611d4e07-191c-448b-ba47-1d7b9e989c87",
  "role": "user",
  "exp": 1766229212,
  "iat": 1766228312,
  "iss": "veo-server",
  "type": "access"
}
```

- ✅ **exp (만료 시간) 포함**: `1766229212` (Unix timestamp)
- ✅ **iat (발행 시간) 포함**: `1766228312` (Unix timestamp)
- ✅ **iss (발행자) 포함**: `veo-server`
- ✅ **type 포함**: `access` (액세스 토큰 타입)
- ✅ **role 포함**: `user` (사용자 역할)

## 5. Error Analysis

**에러 없음** - 모든 검증 항목 통과

**추가 관찰**:
- JWT 토큰이 올바른 구조와 필드를 포함하고 있음
- 토큰 만료 시간이 15분 (900초)로 적절하게 설정됨
- user_id가 TC-AUTH-001에서 생성한 사용자 ID와 정확히 일치
- 응답 시간 274ms로 양호한 성능

## 6. Screenshots/Evidence

**실행 명령**:
```bash
curl -X POST http://127.0.0.1:8001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "testuser001@example.com", "password": "TestPassword123"}'
```

**출력 결과**:
```
HTTP Status: 200
Response Time: 0.273853s

{
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyX2lkIjoiNjExZDRlMDctMTkxYy00NDhiLWJhNDctMWQ3YjllOTg5Yzg3Iiwicm9sZSI6InVzZXIiLCJleHAiOjE3NjYyMjkyMTIsImlhdCI6MTc2NjIyODMxMiwiaXNzIjoidmVvLXNlcnZlciIsInR5cGUiOiJhY2Nlc3MifQ.5-Gr_0PgE0sr3ESgiqSk3UVRiF9gqk2h9uYlmUYFnxM",
    "token_type": "bearer",
    "expires_in": 900,
    "user_id": "611d4e07-191c-448b-ba47-1d7b9e989c87"
  }
}
```

**저장된 토큰**:
```
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyX2lkIjoiNjExZDRlMDctMTkxYy00NDhiLWJhNDctMWQ3YjllOTg5Yzg3Iiwicm9sZSI6InVzZXIiLCJleHAiOjE3NjYyMjkyMTIsImlhdCI6MTc2NjIyODMxMiwiaXNzIjoidmVvLXNlcnZlciIsInR5cGUiOiJhY2Nlc3MifQ.5-Gr_0PgE0sr3ESgiqSk3UVRiF9gqk2h9uYlmUYFnxM
```
(TC-AUTH-005에서 사용 예정)

## 7. Conclusion

- **테스트 결과**: ✅ PASS
- **예상 결과와 실제 결과 비교**: 완벽히 일치
  - 예상: 200 OK, JWT 토큰 발급 (access_token, token_type, expires_in)
  - 실제: 200 OK, 모든 필수 필드 포함된 JWT 토큰 발급
- **이슈 여부**: 없음
- **비고**:
  - JWT 토큰 구조 정상 (Header, Payload, Signature)
  - 토큰 만료 시간 15분으로 적절
  - 사용자 ID 정확히 매칭됨
  - 응답 시간 274ms로 우수한 성능
  - access_token이 TC-AUTH-005에서 사용될 예정
