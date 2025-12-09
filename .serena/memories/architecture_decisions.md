# Architecture Decisions

## Core Architecture
**선택**: Modular Monolith (모듈화된 모놀리식)

### 이유
1. 프로젝트 초기 단계 - 복잡한 MSA 인프라 불필요
2. 개발 속도 우선 - 단일 배포 단위
3. 디버깅 용이성 - 단일 프로세스 내 전체 플로우 추적
4. 명확한 모듈 경계 - 향후 MSA 전환 가능하도록 설계

## Layer Architecture
```
API Layer (Routers)
    ↓
Service Layer (Business Logic)
    ↓
Data Layer (Models & Repositories)
    ↓
Core Infrastructure Layer (Logging, Auth, Config, Error Handler)
```

## Core Modules
1. **Authentication Module**: JWT 기반 인증, RBAC
2. **Video Generation Module**: 외부 API 연동 (Google Veo, OpenAI Sora)
3. **Credit Management Module**: 크레딧 잔액, 차감/충전, 트랜잭션 관리
4. **Payment Module**: 결제 게이트웨이 연동
5. **Admin Module**: 관리자 전용 기능

## Technology Stack
- **Backend**: FastAPI (Python 3.x)
- **Database**: PostgreSQL (ACID 트랜잭션)
- **Cache/Session**: Redis
- **ORM**: SQLAlchemy (비동기 지원)
- **Authentication**: JWT + bcrypt

## External API Integration
- **공통 인터페이스**: BaseVideoProvider 추상 클래스
- **팩토리 패턴**: 모델명으로 Provider 선택
- **재시도 로직**: Exponential backoff (최대 3회)
- **타임아웃**: 외부 API 호출 최대 60초

## Security
- **인증**: JWT (Access 15분, Refresh 7일)
- **인가**: RBAC (user, admin)
- **비밀번호**: bcrypt 해싱
- **Rate Limiting**: IP 기반 + 사용자 기반

## Database Schema
- users: 사용자 정보
- credits: 크레딧 잔액 (Optimistic Locking)
- credit_transactions: 크레딧 사용/충전 내역
- videos: 비디오 생성 기록
- payments: 결제 내역

## Scalability
- Stateless API 서버 (세션은 Redis)
- Load Balancer (Nginx) 뒤 수평 확장 가능
- 캐싱 전략: 사용자 세션, 크레딧 잔액, 비디오 상태

## Deployment
- 환경: Development, Staging, Production
- CI/CD: 린트 → 테스트 → Docker 빌드 → 배포
- Blue-Green Deployment (무중단 배포)
