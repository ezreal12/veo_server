# TEST REPORT: TC-VIDEO-002 Get Video Details

**Test Case ID**: TC-VIDEO-002
**Date**: 2025-12-20
**Status**: ❌ BLOCKED
**Tester**: Claude Code Agent

---

## 1. Test Objective

생성된 비디오의 상세 정보 조회 기능 검증

---

## 2. Prerequisites

- ❌ TC-VIDEO-001 성공 (비디오 생성)
- ✅ JWT access_token 보유

---

## 3. Request Details

```
GET /api/v1/videos/{video_id}
```

---

## 4. Test Status

**BLOCKED** - TC-VIDEO-001 실패로 인해 조회할 비디오 객체가 존재하지 않음

---

## 5. Expected Response

```json
{
  "data": {
    "id": "<UUID>",
    "user_id": "<UUID>",
    "title": "Test Video 1",
    "prompt": "A cat running in the park",
    "status": "pending",
    "duration_seconds": 5,
    "credit_cost": 50,
    "created_at": "2025-12-20T..."
  }
}
```

---

## 6. Conclusion

테스트 실행 불가. TC-VIDEO-001 성공 후 재테스트 필요.
