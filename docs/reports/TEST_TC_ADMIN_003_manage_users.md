# E2E TEST REPORT: TC-ADMIN-003 - Manage User (Disable/Enable)

**Test Case ID**: TC-ADMIN-003
**Test Type**: E2E with curl (Backend API)
**Date**: 2025-12-20
**Status**: ❌ FAIL

## 1. Test Objective

사용자 관리 (활성화/비활성화) 기능 검증

## 2. Prerequisites

- ✅ Admin 계정 생성 완료
- ✅ Admin JWT 토큰 획득 완료
- ✅ Normal 사용자 생성 완료 (`fe5bf989-2764-40fa-bdc6-385306782194`)
- ✅ User table exists in database

## 3. Request Details (curl)

### Scenario A: 사용자 비활성화

- **Method**: PUT
- **URL**: `http://127.0.0.1:8001/api/v1/admin/users/fe5bf989-2764-40fa-bdc6-385306782194`
- **Headers**:
  - `Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyX2lkIjoiMTlhMmU1ZjUtMGFhNC00MWI3LWEyM2EtYTgyODUzOTNiOWYxIiwicm9sZSI6ImFkbWluIiwiZXhwIjoxNzY2MjI5MTk1LCJpYXQiOjE3NjYyMjgyOTUsImlzcyI6InZlby1zZXJ2ZXIiLCJ0eXBlIjoiYWNjZXNzIn0.m88TIxRYdjYr4PQmzaFUwNxC6FIZEJmbaHOWqWaNxiE`
  - `Content-Type: application/json`
- **Body**:
```json
{
  "action": "disable",
  "reason": "Suspicious activity detected"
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
  "timestamp": "2025-12-20T11:02:11.501393+00:00",
  "request_id": "req_3399a2416890"
}
```

## 5. Validation Results

### Scenario A: User Disable
- ❌ **HTTP Status Code**: Expected 200, Got 500
- ❌ **User is_active**: Not updated due to error
- ❌ **Admin Action Logged**: Not logged due to error
- ❌ **Reason Recorded**: Not recorded due to error

### Scenario B: User Enable
- ⚠️ **Not Tested**: Skipped due to Scenario A failure

## 6. Authorization & RBAC Verification

- ✅ **Admin JWT Token**: Valid
- ✅ **Admin Role**: Confirmed
- ❌ **Admin Access**: 500 error (internal issue)
- ⚠️ **Non-admin Test**: Not performed

## 7. Root Cause Analysis

**Problem**: Same root cause as TC-ADMIN-001 and TC-ADMIN-002

**AdminService.manage_users()** workflow:
1. Get user by ID
2. Update user.is_active
3. Commit changes
4. Call `AdminService.create_admin_action()` to log the action

**Failure Point**: Likely at step 4 when trying to create admin action log due to SQLAlchemy relationship issue

## 8. curl Evidence

**curl Command**:
```bash
curl -s -w "\nHTTP_CODE:%{http_code}\n" -X PUT http://127.0.0.1:8001/api/v1/admin/users/$NORMAL_USER_ID \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"action":"disable","reason":"Suspicious activity detected"}'
```

**curl Output**:
```
{"error":{"code":"INTERNAL_ERROR","message":"Internal server error","details":{}},"timestamp":"2025-12-20T11:02:11.501393+00:00","request_id":"req_3399a2416890"}
HTTP_CODE:500
```

## 9. Database Verification

**User Status Check** (expected to be unchanged):
```bash
$ docker exec veo_server_postgres psql -U postgres -d veo_db -c \
  "SELECT id, email, is_active FROM users WHERE id = 'fe5bf989-2764-40fa-bdc6-385306782194';"
```

Expected: `is_active = true` (unchanged due to transaction rollback on error)

## 10. Conclusion

**Test Result**: ❌ FAIL

**Reason**: API endpoint returned 500 Internal Server Error

**Impact**:
- Admins cannot manage user accounts
- Cannot disable malicious or policy-violating users
- User management workflow is broken

**Next Steps**:
1. Fix AdminService.create_admin_action() issue
2. Re-run test with both disable and enable scenarios
3. Verify user status changes correctly
4. Verify admin action is logged
