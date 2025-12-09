# Data Flow Patterns

## Video Generation Flow
1. 사용자 요청 → VideoRouter
2. 인증 확인 (get_current_user)
3. 크레딧 잔액 확인 (CreditService)
4. 크레딧 차감 (트랜잭션 시작)
5. 외부 API 호출 (GoogleVeoProvider 또는 OpenAISoraProvider)
6. 성공 시: 생성 ID 저장, 트랜잭션 커밋
7. 실패 시: 크레딧 복원 (롤백)
8. 응답 반환: `{ "video_id": "...", "status": "processing", "poll_url": "..." }`

## Credit Purchase Flow
1. 충전 요청 → PaymentService
2. 결제 게이트웨이 호출 → 결제 URL 반환
3. 사용자 결제 완료
4. Webhook 수신 (POST /payment/webhook)
5. 결제 검증
6. DB 트랜잭션 시작
   - Payment 레코드 생성
   - CreditService.add_credit() 호출
7. 트랜잭션 커밋
8. 응답 반환: `{ "status": "success", "new_balance": ... }`

## Credit Deduction Flow
1. VideoService → CreditService.deduct_credit()
2. DB 트랜잭션 시작
3. Optimistic Locking으로 잔액 조회 (version 컬럼)
4. 잔액 충분 확인
5. 잔액 차감 + version 증가
6. CreditTransaction 레코드 생성
7. 트랜잭션 커밋
8. 캐시 무효화 (Redis)

## Error Handling Flow
1. 에러 발생 (Service Layer)
2. 커스텀 예외 throw (BusinessException)
3. 전역 예외 핸들러 catch
4. 로그 기록 (structlog)
5. 표준화된 에러 응답 반환
   - `{ "error": "INSUFFICIENT_CREDIT", "message": "..." }`
