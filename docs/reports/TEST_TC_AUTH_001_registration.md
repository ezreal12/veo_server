# TEST REPORT: User Registration

**Test Case ID**: TC-AUTH-001
**Date**: 2025-12-20
**Status**: ✅ PASS

## 1. Test Objective

회원가입 API 호출 시 201 Created 응답 및 사용자 데이터 정확한 반환 검증

## 2. Request Details

- **Method**: POST
- **URL**: `http://127.0.0.1:8001/api/v1/auth/register`
- **Headers**:
  - `Content-Type: application/json`
- **Body**:
```json
{
  "email": "testuser001@example.com",
  "password": "TestPassword123",
  "username": "testuser001"
}
```

## 3. Response Details

- **Status Code**: 201 Created
- **Response Time**: 0.241332s (241ms)
- **Headers**: application/json
- **Body**:
```json
{
  "data": {
    "created_at": "2025-12-20T10:57:14.658751Z",
    "updated_at": "2025-12-20T10:57:14.658751Z",
    "id": "611d4e07-191c-448b-ba47-1d7b9e989c87",
    "email": "testuser001@example.com",
    "username": "testuser001",
    "is_active": true,
    "phone_number": null
  }
}
```

## 4. Validation Results

- ✅ **HTTP 상태 코드 201**: 성공 (201 Created 반환)
- ✅ **user_id (UUID) 포함**: `611d4e07-191c-448b-ba47-1d7b9e989c87` (유효한 UUID 형식)
- ✅ **이메일 정확한 값 반환**: `testuser001@example.com` (요청값과 일치)
- ✅ **username 정확한 값 반환**: `testuser001` (요청값과 일치)
- ✅ **created_at timestamp 포함**: `2025-12-20T10:57:14.658751Z` (ISO 8601 형식)
- ✅ **is_active 필드**: `true` (기본값 정상)
- ✅ **phone_number 필드**: `null` (선택적 필드 정상)

## 5. Error Analysis

**에러 없음** - 모든 검증 항목 통과

## 6. Screenshots/Evidence

**실행 명령**:
```bash
curl -X POST http://127.0.0.1:8001/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "testuser001@example.com", "password": "TestPassword123", "username": "testuser001"}'
```

**출력 결과**:
```
HTTP Status: 201
Response Time: 0.241332s

{
  "data": {
    "created_at": "2025-12-20T10:57:14.658751Z",
    "updated_at": "2025-12-20T10:57:14.658751Z",
    "id": "611d4e07-191c-448b-ba47-1d7b9e989c87",
    "email": "testuser001@example.com",
    "username": "testuser001",
    "is_active": true,
    "phone_number": null
  }
}
```

## 7. Conclusion

- **테스트 결과**: ✅ PASS
- **예상 결과와 실제 결과 비교**: 완벽히 일치
  - 예상: 201 Created, user 데이터 반환
  - 실제: 201 Created, 모든 필수 필드 포함된 user 데이터 반환
- **이슈 여부**: 없음
- **비고**:
  - 응답 시간 241ms로 우수한 성능
  - UUID 형식 정상
  - Timestamp ISO 8601 표준 준수
  - 사용자 ID `611d4e07-191c-448b-ba47-1d7b9e989c87` 저장 (후속 테스트에서 사용)
