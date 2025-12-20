# TEST REPORT: TC-VIDEO-003 Start Video Generation

**Test Case ID**: TC-VIDEO-003
**Date**: 2025-12-20
**Status**: ❌ BLOCKED
**Tester**: Claude Code Agent

---

## 1. Test Objective

비디오 생성 프로세스 시작 및 상태 전이 검증

---

## 2. Prerequisites

- ❌ TC-VIDEO-001 성공 (비디오 생성)
- ✅ JWT access_token 보유

---

## 3. Request Details

```
POST /api/v1/videos/{video_id}/generate
```

---

## 4. Test Status

**BLOCKED** - TC-VIDEO-001 실패로 인해 생성 시작할 비디오 객체가 존재하지 않음

---

## 5. Expected Response

```json
{
  "data": {
    "id": "<UUID>",
    "status": "generating",
    "job_id": "<job_id>",
    "progress": 0
  }
}
```

---

## 6. Conclusion

테스트 실행 불가. TC-VIDEO-001 성공 후 재테스트 필요.
