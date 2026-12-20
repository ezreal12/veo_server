# VEO Server

Last updated: 2026-12-20

Google Veo, OpenAI Sora 연동을 전제로 구성된 FastAPI 기반 비디오 생성·크레딧 관리 API 서버.

## 주요 기능 / 용도

- FastAPI 애플리케이션(`app/main.py`)과 라우터 5개로 구성된 백엔드 API 서버
  - 인증(`/auth`): 회원가입, 로그인, 토큰 갱신, 로그아웃, 관리자 확인
  - 비디오(`/videos`): 비디오 생성, 생성 시작, 상태 조회, 목록, 삭제, 렌더링 처리
  - 크레딧(`/credits`): 잔액 조회, 충전, 사용, 거래 내역
  - 결제(`/payments`): 결제 생성·확인·환불, 결제 내역, 구독 관리 (Stripe 관련 필드/설정 포함)
  - 관리자(`/admin`): 관리자 액션 기록, 사용자 관리, 시스템 설정, 기능 플래그
- 헬스 체크 엔드포인트 `GET /` (`{"status": "healthy", "version": "0.1.0"}`)
- Swagger UI `/docs`, ReDoc `/redoc`, OpenAPI `/openapi.json`
- SQLAlchemy 비동기 모델(User, Credit, Video, Payment, System), Pydantic 스키마, 서비스 레이어, Alembic 디렉터리 및 `docs/migrations/` SQL 스크립트
- pytest 기반 테스트 디렉터리(`tests/unit`, `tests/integration`, `tests/e2e`)

## 사용법 / 실행 방법

```bash
pip install -r requirements.txt
cp .env.example .env
# .env에 POSTGRES_PASSWORD, JWT_SECRET_KEY 등 필수 값을 설정
alembic upgrade head
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

- `docs/TESTING.md` 기준 테스트 실행:

```bash
pip install -r requirements.txt -r requirements-test.txt
pytest tests/ -v
pytest tests/ -v --cov=app --cov-report=html
```

## API 경로 요약

| Prefix | 주요 엔드포인트 |
|---|---|
| `/auth` | `POST /register`, `POST /login`, `GET /me`, `POST /refresh`, `POST /logout`, `GET /admin/verify` |
| `/videos` | `POST /create`, `POST /{video_id}/generate`, `GET /{video_id}/generation/status`, `GET ""`, `DELETE /{video_id}`, `POST /{video_id}/render` |
| `/credits` | `GET /balance`, `POST /add`, `POST /use`, `GET /history` |
| `/payments` | `POST /create`, `POST /{payment_id}/confirm`, `POST /{payment_id}/refund`, `GET /history`, `POST /subscription` |
| `/admin` | `POST /actions`, `GET /actions/history`, `PUT /users/{user_id}`, `POST /config`, `POST /features` |

## 저장소 구조

```
app/
  main.py        FastAPI 진입점
  core/          설정(config), DB(database), 의존성, 보안, 예외, 로깅
  models/        SQLAlchemy 모델 (user, credit, video, payment, system, types)
  schemas/       Pydantic 스키마
  routers/       API 라우터 (auth, videos, credits, payments, admin)
  services/      서비스 로직 (auth, video, credit, payment, admin)
  utils/         상수, 변환, 헬퍼, 검증기
alembic/         Alembic 마이그레이션 환경 및 버전
docs/            테스트 가이드, 계획/보고서, SQL 마이그레이션
tests/           unit / integration / e2e 테스트 및 공용 fixture
ai_working/      작업 메모
.env.example     환경 변수 템플릿
requirements.txt / requirements-test.txt / pyproject.toml / pytest.ini
```

## 요구사항 / 주의사항

- Python `>=3.11` (`pyproject.toml`)
- `app/core/config.py`의 `Settings`는 `.env`에서 설정을 읽으며 `POSTGRES_PASSWORD`와 `JWT_SECRET_KEY`가 필수 항목이다.
- `.env.example`에는 PostgreSQL, Redis, JWT, Google Veo, OpenAI Sora, Stripe, Celery, SMTP, 파일 저장소 관련 키가 템플릿으로 들어 있다. 실제 비밀 값은 커밋하지 않는다.
- 외부 API(Google Veo, OpenAI Sora) 호출 로직은 현재 `app/` 코드에서 확인되지 않으며, 관련 설정 키와 모델 상수(`app/utils/constants.py`)만 존재한다.
- `alembic/versions/7a3b1e4953cb_add_phase_7_models_user_credit_video_.py`의 `upgrade()`는 현재 `pass` 상태다.
- 저장소에 Dockerfile은 없다.
- `pytest.ini`는 커버리지 80% 미만 시 실패하도록 설정되어 있다(`--cov-fail-under=80`).
