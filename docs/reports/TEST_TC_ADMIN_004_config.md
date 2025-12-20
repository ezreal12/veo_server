# E2E TEST REPORT: TC-ADMIN-004 - System Configuration

**Test Case ID**: TC-ADMIN-004
**Test Type**: E2E with curl (Backend API)
**Date**: 2025-12-20
**Status**: ❌ FAIL

## 1. Test Objective

시스템 설정 관리 (Create/Update) 기능 검증

## 2. Prerequisites

- ✅ Admin 계정 생성 완료
- ✅ Admin JWT 토큰 획득 완료
- ✅ Database table `system_configs` created

## 3. Request Details (curl)

- **Method**: POST
- **URL**: `http://127.0.0.1:8001/api/v1/admin/config`
- **Headers**:
  - `Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyX2lkIjoiMTlhMmU1ZjUtMGFhNC00MWI3LWEyM2EtYTgyODUzOTNiOWYxIiwicm9sZSI6ImFkbWluIiwiZXhwIjoxNzY2MjI5MTk1LCJpYXQiOjE3NjYyMjgyOTUsImlzcyI6InZlby1zZXJ2ZXIiLCJ0eXBlIjoiYWNjZXNzIn0.m88TIxRYdjYr4PQmzaFUwNxC6FIZEJmbaHOWqWaNxiE`
  - `Content-Type: application/json`
- **Body**:
```json
{
  "key": "max_video_duration",
  "value": "300",
  "description": "Maximum video duration in seconds"
}
```

## 4. Response Details

- **Status Code**: 500 Internal Server Error
- **Response Time**: < 100ms
- **Headers**:
  - `server: uvicorn`
  - `content-type: application/json`
- **Body**:
```json
{
  "error": {
    "code": "INTERNAL_ERROR",
    "message": "Internal server error",
    "details": {}
  },
  "timestamp": "2025-12-20T11:02:11.513086+00:00",
  "request_id": "req_768e2f24f87b"
}
```

## 5. Validation Results

- ❌ **HTTP Status Code**: Expected 201, Got 500
- ❌ **Config Created**: Not created due to error
- ❌ **Config Key**: Not verified
- ❌ **Config Value**: Not verified
- ❌ **Description**: Not verified

## 6. Authorization & RBAC Verification

- ✅ **Admin JWT Token**: Valid
- ✅ **Admin Role**: Confirmed
- ❌ **Admin Access**: 500 error (internal issue)
- ⚠️ **Non-admin Test**: Not performed

## 7. Root Cause Analysis

**Problem**: AdminService.manage_system_config() fails

**Possible Issues**:
1. JSONB column type mismatch (value sent as string "300" instead of JSON)
2. SQLAlchemy model configuration issue
3. Database constraint violation

**API expects**: `value` as JSON/Dict type
**Test sent**: `value` as string "300"

**Correct Request Body Should Be**:
```json
{
  "key": "max_video_duration",
  "value": {"seconds": 300},
  "description": "Maximum video duration in seconds"
}
```

OR

Router should handle string-to-JSON conversion

## 8. curl Evidence

**curl Command**:
```bash
curl -s -w "\nHTTP_CODE:%{http_code}\n" -X POST http://127.0.0.1:8001/api/v1/admin/config \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"key":"max_video_duration","value":"300","description":"Maximum video duration in seconds"}'
```

**curl Output**:
```
{"error":{"code":"INTERNAL_ERROR","message":"Internal server error","details":{}},"timestamp":"2025-12-20T11:02:11.513086+00:00","request_id":"req_768e2f24f87b"}
HTTP_CODE:500
```

## 9. Database Verification

**Table Structure**:
```sql
CREATE TABLE system_configs (
    id UUID PRIMARY KEY,
    key VARCHAR(255) NOT NULL UNIQUE,
    value JSONB NOT NULL,
    description TEXT,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL
);
```

**Record Count** (should be 0):
```bash
$ docker exec veo_server_postgres psql -U postgres -d veo_db -c "SELECT COUNT(*) FROM system_configs;"
 count
-------
     0
(1 row)
```

## 10. Conclusion

**Test Result**: ❌ FAIL

**Reason**: API endpoint returned 500 Internal Server Error

**Additional Issue**: Test case provided incorrect data type for `value` field
- SystemConfig.value is JSONB, not string
- API should either:
  1. Accept string and convert to JSON
  2. Validate input and return 400 Bad Request with clear error message

**Impact**:
- System configuration cannot be managed
- Cannot set runtime parameters
- Configuration management workflow is broken

**Next Steps**:
1. Fix AdminService.manage_system_config() error handling
2. Add input validation for value field type
3. Update API documentation to clarify value must be JSON
4. Re-run test with correct JSON value
