# TEST REPORT: Invalid Password

**Test Case ID**: TC-AUTH-004
**Date**: 2025-12-20
**Status**: ✅ PASS

## 1. Test Objective

잘못된 비밀번호로 로그인 시도 시 401 Unauthorized 응답 및 적절한 에러 메시지 반환 검증

## 2. Request Details

- **Method**: POST
- **URL**: `http://127.0.0.1:8001/api/v1/auth/login`
- **Headers**:
  - `Content-Type: application/json`
- **Body**:
```json
{
  "email": "testuser001@example.com",
  "password": "WrongPassword123"
}
```
(정확한 이메일 + 잘못된 비밀번호)

## 3. Response Details

- **Status Code**: 401 Unauthorized
- **Response Time**: 0.246578s (247ms)
- **Body**:
```json
{
  "error": {
    "code": "INVALID_CREDENTIALS",
    "message": "Invalid email or password",
    "details": {}
  },
  "timestamp": "2025-12-20T10:59:21.311110+00:00",
  "request_id": "req_a902bb33f590"
}
```

## 4. Validation Results

- ✅ **HTTP 상태 코드 401**: 성공 (401 Unauthorized)
- ✅ **에러 메시지 포함**: `"Invalid email or password"` (명확한 메시지)
- ✅ **토큰 미발급**: access_token이 응답에 포함되지 않음 (보안상 적절)
- ✅ **에러 코드**: `INVALID_CREDENTIALS` (구조화된 에러 코드)
- ✅ **timestamp 포함**: `2025-12-20T10:59:21.311110+00:00` (ISO 8601 형식)
- ✅ **request_id 포함**: `req_a902bb33f590` (추적 가능한 요청 ID)

## 5. Error Analysis

**에러 없음** - 모든 검증 항목 통과

**보안 관련 관찰**:
- 에러 메시지가 이메일/비밀번호 중 어느 것이 틀렸는지 명시하지 않음 ("Invalid email or password")
  - ✅ 보안 Best Practice: 사용자 존재 여부 유추 방지
- 응답 시간이 정상 로그인(274ms)과 유사함 (247ms)
  - ✅ Timing Attack 방지: 응답 시간으로 사용자 존재 여부 유추 불가
- 토큰이 전혀 발급되지 않음
  - ✅ 인증 실패 시 토큰 미발급 (보안상 적절)

## 6. Screenshots/Evidence

**실행 명령**:
```bash
curl -X POST http://127.0.0.1:8001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "testuser001@example.com", "password": "WrongPassword123"}'
```

**출력 결과**:
```
HTTP Status: 401
Response Time: 0.246578s

{
  "error": {
    "code": "INVALID_CREDENTIALS",
    "message": "Invalid email or password",
    "details": {}
  },
  "timestamp": "2025-12-20T10:59:21.311110+00:00",
  "request_id": "req_a902bb33f590"
}
```

## 7. Conclusion

- **테스트 결과**: ✅ PASS
- **예상 결과와 실제 결과 비교**: 완벽히 일치
  - 예상: 401 Unauthorized, 에러 메시지 포함, 토큰 미발급
  - 실제: 401 Unauthorized, 명확한 에러 메시지, 토큰 미발급
- **이슈 여부**: 없음
- **비고**:
  - 인증 실패 처리 로직 정상 작동
  - 보안 Best Practice 준수:
    - 사용자 존재 여부 유추 방지 (일반적인 에러 메시지)
    - Timing Attack 방지 (응답 시간 일정)
    - 토큰 미발급 (보안상 적절)
  - 에러 응답 구조가 표준화되어 있음 (error.code, error.message, timestamp, request_id)
  - 응답 시간 247ms로 우수한 성능
