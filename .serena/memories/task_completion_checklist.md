# Task Completion Checklist

## When Task is Completed

### 1. Testing
- **Backend**: `curl` 명령어로 API 엔드포인트 테스트
- **Frontend**: Chrome DevTools MCP로 실제 브라우저 동작 확인 **필수**
- **스크린샷 증거** 수집 필수 (UI 검증)

### 2. Code Quality
- Linting 명령어 실행 (향후 설정 예정)
- Type checking 실행 (향후 설정 예정)
- 코드 리뷰 완료

### 3. Documentation
- 에이전트 산출물을 보고서 파일로 저장
  - 위치: `docs/reports/[PHASE]/[agent]_report_[timestamp].md`
  - 형식: Markdown (`.md`) 또는 JSON (`.json`)

### 4. User Approval
- 테스트 완료 후 사용자 승인 대기
- **커밋은 사용자가 명시적으로 요청할 때만 수행**

## Critical Rules
- ❌ 코드 수정만으로는 작업 미완료
- ✅ 반드시 테스트 + 검증 완료 후 작업 완료
- ✅ 모든 산출물은 파일로 저장 (콘솔 출력 금지)
