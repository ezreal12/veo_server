# VEO Server - Module Intent Enhancements
## 비디오 파일 생명 주기 & 외부 API 타임아웃 대응

**Document Version**: 2.0
**Created**: 2025-12-07
**Author**: module-intent-architect (Claude Haiku 4.5)
**Project**: veo_server (Google Veo, OpenAI Sora Integration)
**Status**: Enhancement Specification for Missing Items

---

## 📋 Executive Summary

본 문서는 최종 설계 검증 보고서(final_design_validation_report.md)에서 식별된 **2개 핵심 누락 항목**을 상세히 설계합니다:

1. **비디오 파일 생명 주기 (Video File Lifecycle)** - 저장 위치, 만료 정책, 자동 삭제
2. **외부 API 타임아웃 대응 (External API Timeout Handling)** - 폴링 전략, 재시도 로직, 상태 추적

### 핵심 결정사항

| 항목 | 결정 | 근거 |
|------|------|------|
| **저장소** | 초기: 로컬, 프로덕션: AWS S3 | 확장성, 백업 보안 |
| **파일 만료** | 30일 (생성 후) | 스토리지 비용, 법적 보관 기한 |
| **만료 사전 알림** | 7일 전 (사용자 알림) | UX, 데이터 손실 방지 |
| **폴링 전략** | 비동기 + 백그라운드 폴링 | 사용자 경험, 확장성 |
| **폴링 간격** | 5초 (초기), 10초 (5분 후) | API 부하 vs 응답성 균형 |
| **폴링 타임아웃** | 5분 (300초) | 외부 API 일반적 응답 시간 |
| **에러 처리** | 예약 차감 → 확정 메커니즘 | 크레딧 손실 방지 |

---

## 1. 비디오 파일 생명 주기 설계

### 1.1 저장소 전략

#### 옵션 비교

| 특성 | 로컬 파일시스템 | AWS S3 |
|------|---------------|--------|
| **구현 복잡도** | ⭐ (매우 간단) | ⭐⭐⭐ (중간) |
| **확장성** | ⭐ (제한적) | ⭐⭐⭐⭐⭐ (무한) |
| **비용** | ⭐⭐⭐⭐⭐ (거의 없음) | ⭐⭐⭐ (월 $50-200) |
| **백업** | ⭐ (수동 필요) | ⭐⭐⭐⭐⭐ (자동) |
| **다중 서버** | ❌ (불가능) | ✅ (가능) |
| **CDN 연동** | ⭐ (복잡) | ⭐⭐⭐⭐ (용이) |
| **권장 사용 시기** | MVP 초기 단계 | 프로덕션 (안정성 중요) |

#### 권장 전략: **이단계 마이그레이션**

```
Phase 1 (MVP, 1-3개월):
  저장소: 로컬 파일시스템 (/data/videos/)
  이유: 빠른 구현, 초기 테스트

Phase 2 (프로덕션, 3개월+):
  저장소: AWS S3 (s3://veo-server/videos/)
  이유: 확장성, 안정성, CDN 연동
```

### 1.2 파일 저장 경로 구조

#### 로컬 파일시스템 (초기)

```
/data/videos/
├── {user_id}/                                    # 사용자별 디렉토리
│   ├── {job_id}_{timestamp}.mp4                 # 비디오 파일
│   ├── {job_id}_{timestamp}.json                # 메타데이터
│   └── ...
├── temp/                                         # 임시 다운로드 중인 파일
│   ├── {download_id}.mp4.tmp
│   └── ...
├── archived/                                     # 삭제 예정 파일 (아카이브)
│   ├── {job_id}_{timestamp}.mp4
│   └── ...
└── .cleanup/                                    # 정리 작업 로그
    ├── deleted_20251207.log
    └── ...
```

#### AWS S3 (프로덕션)

```
s3://veo-server/
├── videos/
│   ├── {user_id}/
│   │   ├── {job_id}_{timestamp}.mp4            # 비디오 파일
│   │   └── {job_id}_{timestamp}.json           # 메타데이터
│   └── ...
├── temp/
│   ├── {download_id}.mp4
│   └── ...
└── archived/
    └── {year}/{month}/
        ├── {job_id}_{timestamp}.mp4
        └── ...
```

### 1.3 파일 명명 규칙

```
기본 패턴: {job_id}_{unix_timestamp}_{sequence}.mp4

예시:
  550e8400-e29b-41d4-a716-446655440000_1733584800_01.mp4

파싱:
  - job_id: 550e8400-e29b-41d4-a716-446655440000 (36 chars)
  - timestamp: 1733584800 (10 digits) → 2025-12-07 10:00:00 UTC
  - sequence: 01 (비디오 시리즈 번호, 복수 출력 시)

이점:
  - 충돌 불가능 (UUID + 타임스탐프)
  - 시간순 정렬 가능
  - 파서 간단
  - 복수 생성 대응 가능
```

### 1.4 VideoJobs 테이블 스키마 확장

#### 기존 필드 (유지)

```sql
id UUID PRIMARY KEY
user_id UUID FOREIGN KEY
prompt TEXT
model VARCHAR(50)  -- 'google_veo', 'openai_sora'
status ENUM  -- 'requested', 'processing', 'completed', 'failed', 'expired'
created_at TIMESTAMP
```

#### 신규 필드 (추가 필요)

```sql
-- 파일 관리
video_url VARCHAR(2048)           -- S3/로컬 경로 또는 URL
file_size BIGINT                  -- 바이트 단위
file_path_local VARCHAR(2048)     -- 로컬 저장 경로 (프로덕션 전환 시 참고)
video_duration INTEGER            -- 초 단위

-- 생명 주기 관리
started_at TIMESTAMP              -- 비디오 생성 시작 시간
completed_at TIMESTAMP            -- 비디오 생성 완료 시간
expires_at TIMESTAMP              -- 파일 만료 예정 시간 (완료 후 +30일)
expiry_notified_at TIMESTAMP      -- 7일 전 알림 발송 시간
deleted_at TIMESTAMP              -- 실제 파일 삭제 시간

-- 에러 처리
error_message TEXT                -- 실패 원인
error_code VARCHAR(50)            -- 에러 코드
retry_count INTEGER DEFAULT 0     -- 재시도 횟수

-- 메타데이터
metadata JSON                     -- 외부 API 응답 저장
tags VARCHAR(500)[]               -- 사용자 태그 (선택)
```

#### SQL 마이그레이션

```sql
-- VideoJobs 테이블 확장
ALTER TABLE video_jobs ADD COLUMN video_url VARCHAR(2048);
ALTER TABLE video_jobs ADD COLUMN file_size BIGINT;
ALTER TABLE video_jobs ADD COLUMN video_duration INTEGER;
ALTER TABLE video_jobs ADD COLUMN started_at TIMESTAMP;
ALTER TABLE video_jobs ADD COLUMN completed_at TIMESTAMP;
ALTER TABLE video_jobs ADD COLUMN expires_at TIMESTAMP;
ALTER TABLE video_jobs ADD COLUMN expiry_notified_at TIMESTAMP;
ALTER TABLE video_jobs ADD COLUMN deleted_at TIMESTAMP;
ALTER TABLE video_jobs ADD COLUMN error_message TEXT;
ALTER TABLE video_jobs ADD COLUMN error_code VARCHAR(50);
ALTER TABLE video_jobs ADD COLUMN retry_count INTEGER DEFAULT 0;
ALTER TABLE video_jobs ADD COLUMN metadata JSON;

-- 인덱스 추가 (성능 최적화)
CREATE INDEX idx_video_jobs_expires_at ON video_jobs(expires_at)
  WHERE status != 'expired' AND deleted_at IS NULL;
CREATE INDEX idx_video_jobs_user_created ON video_jobs(user_id, created_at DESC);
```

### 1.5 생명 주기 타임라인

```
Day 0: 비디오 생성 완료
├─ Status: COMPLETED
├─ completed_at: NOW()
├─ expires_at: NOW() + 30days
└─ video_url: S3/로컬 경로 저장

Day 23: 자동 알림 발송 (7일 전)
├─ Cron Job: 매일 오전 9시 실행
├─ Query: expires_at = NOW() + 7days AND status = 'COMPLETED'
├─ Action: 사용자에게 알림 발송
└─ expiry_notified_at: NOW()

Day 30: 파일 만료
├─ Status: EXPIRED
├─ Cron Job: 매일 자정 실행
├─ Query: expires_at <= NOW() AND deleted_at IS NULL
└─ Action: 파일 삭제 예약

Day 30 + 1시간: 파일 실제 삭제
├─ 백그라운드 작업 실행
├─ Action: S3/로컬 파일 삭제
├─ deleted_at: NOW()
└─ Status: DELETED
```

#### 상태 다이어그램

```
┌──────────┐
│ REQUESTED│ (생성 요청 수신)
└────┬─────┘
     │ (외부 API 호출)
     ▼
┌──────────────┐
│ PROCESSING   │ (생성 중)
└────┬─────────┘
     │
     ├─► COMPLETED (생성 성공) ──► EXPIRED (30일 후) ──► DELETED
     │
     └─► FAILED (생성 실패)
```

### 1.6 백그라운드 작업 구현

#### 작업 1: 7일 전 만료 알림

```python
# app/tasks/video_cleanup.py

from celery import shared_task
from datetime import datetime, timedelta
from sqlalchemy import and_
from app.models import VideoJob, User
from app.services import NotificationService

@shared_task(name="notify_expiring_videos")
def notify_expiring_videos():
    """
    비디오 파일 만료 7일 전 사용자에게 알림 발송

    Cron 설정: 매일 오전 9시
      0 9 * * * (UTC)
    """
    # 1. 만료 예정 비디오 조회 (7일 이내)
    target_date = datetime.utcnow().date() + timedelta(days=7)

    expiring_videos = VideoJob.query.filter(
        and_(
            VideoJob.expires_at >= target_date.replace(hour=0, minute=0, second=0),
            VideoJob.expires_at < (target_date + timedelta(days=1)).replace(hour=0, minute=0, second=0),
            VideoJob.status == 'completed',
            VideoJob.expiry_notified_at.is_(None)  # 아직 알림 안 보낸 경우
        )
    ).all()

    # 2. 각 사용자에게 알림 발송
    notification_service = NotificationService()
    notified_count = 0

    for video_job in expiring_videos:
        user = User.query.get(video_job.user_id)

        try:
            # 이메일 발송
            notification_service.send_email(
                to=user.email,
                subject="Your video will expire soon",
                template="video_expiry_notification",
                context={
                    "user_name": user.name,
                    "video_prompt": video_job.prompt,
                    "expires_at": video_job.expires_at.isoformat(),
                    "remaining_days": 7
                }
            )

            # 인앱 알림 (선택)
            notification_service.send_in_app(
                user_id=video_job.user_id,
                message=f"Your video '{video_job.prompt[:50]}...' will expire in 7 days.",
                action_url=f"/videos/{video_job.id}"
            )

            # DB 업데이트
            video_job.expiry_notified_at = datetime.utcnow()
            db.session.commit()

            notified_count += 1

        except Exception as e:
            logger.error(f"Failed to notify user {user.id}: {e}")
            continue

    logger.info(f"Notified {notified_count} users about expiring videos")
    return {"notified": notified_count}
```

#### 작업 2: 파일 자동 삭제

```python
@shared_task(name="cleanup_expired_videos")
def cleanup_expired_videos():
    """
    만료된 비디오 파일 자동 삭제

    Cron 설정: 매일 자정
      0 0 * * * (UTC)

    프로세스:
      1. expires_at <= NOW() AND deleted_at IS NULL인 비디오 조회
      2. 각 파일 삭제 (S3 또는 로컬)
      3. DB 업데이트 (deleted_at 기록)
      4. 감사 로깅
    """
    now = datetime.utcnow()

    # 1. 삭제 대상 비디오 조회
    expired_videos = VideoJob.query.filter(
        and_(
            VideoJob.expires_at <= now,
            VideoJob.deleted_at.is_(None)
        )
    ).all()

    # 2. 삭제 작업
    storage_service = StorageService()
    deleted_count = 0
    failed_count = 0

    for video_job in expired_videos:
        try:
            # 파일 삭제
            storage_service.delete_file(video_job.video_url)

            # DB 업데이트
            video_job.deleted_at = now
            video_job.status = 'deleted'
            db.session.commit()

            # 감사 로깅
            logger.info(
                f"Deleted video: job_id={video_job.id}, "
                f"user_id={video_job.user_id}, "
                f"file_size={video_job.file_size}"
            )

            deleted_count += 1

        except FileNotFoundError:
            # 파일이 이미 없는 경우
            video_job.deleted_at = now
            video_job.status = 'deleted'
            db.session.commit()
            deleted_count += 1

        except Exception as e:
            logger.error(
                f"Failed to delete video: job_id={video_job.id}, error={e}"
            )
            failed_count += 1
            continue

    logger.info(
        f"Cleanup completed: deleted={deleted_count}, failed={failed_count}"
    )
    return {"deleted": deleted_count, "failed": failed_count}
```

#### 작업 3: 비정상 파일 정리 (선택)

```python
@shared_task(name="cleanup_orphaned_files")
def cleanup_orphaned_files():
    """
    DB에 없는 고아 파일 정리 (충돌 복구)

    시나리오:
      1. S3에는 파일 있으나 DB에 기록 없음
      2. 2주 이상 접근 없는 임시 파일
      3. 의도하지 않은 업로드 파일

    Cron 설정: 주 1회 (목요일 10:00 UTC)
      0 10 * * 4
    """
    storage_service = StorageService()

    # 1. S3의 모든 파일 나열
    all_files = storage_service.list_files("videos/")

    # 2. DB에 있는 파일 확인
    db_files = db.session.query(VideoJob.video_url).all()
    db_file_set = {f[0] for f in db_files}

    # 3. 고아 파일 확인
    orphaned_count = 0
    for file_path in all_files:
        if file_path not in db_file_set:
            # 2주 이상 오래된 파일만 삭제
            file_age = storage_service.get_file_age(file_path)
            if file_age > timedelta(days=14):
                try:
                    storage_service.delete_file(file_path)
                    orphaned_count += 1
                    logger.info(f"Deleted orphaned file: {file_path}")
                except Exception as e:
                    logger.warning(f"Failed to delete orphaned file {file_path}: {e}")

    logger.info(f"Cleanup orphaned: deleted={orphaned_count}")
    return {"deleted": orphaned_count}
```

### 1.7 저장소 추상화 (StorageService)

#### 인터페이스 설계

```python
# app/services/storage.py

from abc import ABC, abstractmethod
from typing import Optional, List
from datetime import datetime

class StorageProvider(ABC):
    """저장소 추상화 인터페이스"""

    @abstractmethod
    async def upload_file(
        self,
        file_path: str,
        content: bytes,
        metadata: dict = None
    ) -> dict:
        """파일 업로드"""
        pass

    @abstractmethod
    async def download_file(self, file_path: str) -> bytes:
        """파일 다운로드"""
        pass

    @abstractmethod
    async def delete_file(self, file_path: str) -> None:
        """파일 삭제"""
        pass

    @abstractmethod
    async def get_presigned_url(
        self,
        file_path: str,
        expires_in: int = 3600
    ) -> str:
        """일시적 다운로드 URL 생성"""
        pass

    @abstractmethod
    async def list_files(self, prefix: str) -> List[str]:
        """디렉토리 내 파일 나열"""
        pass

    @abstractmethod
    async def get_file_metadata(self, file_path: str) -> dict:
        """파일 메타데이터 조회"""
        pass


class LocalStorageProvider(StorageProvider):
    """로컬 파일시스템 구현"""

    def __init__(self, base_path: str = "/data/videos"):
        self.base_path = base_path

    async def upload_file(self, file_path: str, content: bytes, metadata: dict = None) -> dict:
        """로컬에 파일 저장"""
        full_path = f"{self.base_path}/{file_path}"
        os.makedirs(os.path.dirname(full_path), exist_ok=True)

        with open(full_path, 'wb') as f:
            f.write(content)

        return {
            "path": file_path,
            "size": len(content),
            "created_at": datetime.utcnow().isoformat()
        }

    async def get_presigned_url(self, file_path: str, expires_in: int = 3600) -> str:
        """로컬 파일: 직접 다운로드 URL"""
        # 로컬에서는 프록시 URL 반환
        return f"/api/v1/videos/download?file={file_path}&token={jwt_token}"


class S3StorageProvider(StorageProvider):
    """AWS S3 구현"""

    def __init__(self, bucket: str, region: str = "ap-northeast-2"):
        self.s3_client = boto3.client('s3', region_name=region)
        self.bucket = bucket

    async def upload_file(self, file_path: str, content: bytes, metadata: dict = None) -> dict:
        """S3에 파일 업로드"""
        try:
            self.s3_client.put_object(
                Bucket=self.bucket,
                Key=file_path,
                Body=content,
                ContentType='video/mp4',
                Metadata=metadata or {}
            )
            return {
                "path": file_path,
                "size": len(content),
                "url": f"https://{self.bucket}.s3.amazonaws.com/{file_path}"
            }
        except Exception as e:
            raise StorageException(f"S3 upload failed: {e}")

    async def get_presigned_url(self, file_path: str, expires_in: int = 3600) -> str:
        """S3 Presigned URL 생성"""
        try:
            url = self.s3_client.generate_presigned_url(
                'get_object',
                Params={'Bucket': self.bucket, 'Key': file_path},
                ExpiresIn=expires_in
            )
            return url
        except Exception as e:
            raise StorageException(f"Presigned URL generation failed: {e}")
```

### 1.8 저장소 설정

```python
# app/config.py

from enum import Enum

class StorageType(str, Enum):
    LOCAL = "local"
    S3 = "s3"

class Settings:
    # 저장소 설정
    STORAGE_TYPE = os.getenv("STORAGE_TYPE", StorageType.LOCAL)

    # 로컬 저장소
    LOCAL_STORAGE_PATH = os.getenv("LOCAL_STORAGE_PATH", "/data/videos")

    # S3 설정
    S3_BUCKET = os.getenv("S3_BUCKET", "veo-server")
    S3_REGION = os.getenv("S3_REGION", "ap-northeast-2")
    S3_ACCESS_KEY = os.getenv("AWS_ACCESS_KEY_ID")
    S3_SECRET_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")

    # 파일 만료 정책
    VIDEO_RETENTION_DAYS = 30  # 파일 보관 기간
    VIDEO_EXPIRY_NOTIFY_DAYS = 7  # 만료 전 알림

    @property
    def storage_provider(self) -> StorageProvider:
        """저장소 제공자 팩토리"""
        if self.STORAGE_TYPE == StorageType.S3:
            return S3StorageProvider(self.S3_BUCKET, self.S3_REGION)
        else:
            return LocalStorageProvider(self.LOCAL_STORAGE_PATH)
```

---

## 2. 외부 API 타임아웃 대응 설계

### 2.1 문제 분석

#### 현재 상황

- 아키텍처: "외부 API 호출 최대 60초 타임아웃" (명시)
- 폴링 방식: "비동기 큐 미사용, 폴링 방식" (명시)
- **누락**: 60초 초과 시 대응, 폴링 간격, 재시도 전략

#### API 응답 시간 예상

| API | 일반적 시간 | 최악 시간 | 특성 |
|-----|-----------|---------|------|
| Google Veo | 30-60초 | 120초 | 상대적 빠름 |
| OpenAI Sora | 60-120초 | 300초 | 상대적 느림 |

#### 문제점

```
시나리오 1: 동기 호출 + 타임아웃 없음
  1. POST /videos/generate (동기 호출)
  2. 클라이언트 대기... (무한 대기)
  3. 30분 후 네트워크 타임아웃
  4. 사용자 경험 최악

시나리오 2: 60초 타임아웃만 있음
  1. POST /videos/generate
  2. 59초 동안 처리
  3. 60초 초과 → 타임아웃
  4. 크레딧 차감됨 (이미)
  5. 비디오는 생성 중
  6. 사용자 크레딧 손실 (중대 문제)

시나리오 3: 비동기 처리 없음
  1. 타임아웃 시 사용자는 "실패"로 인식
  2. 사용자가 재요청 시 중복 생성
  3. 크레딧 중복 차감
```

### 2.2 해결 전략: 비동기 폴링

#### 핵심 개념

```
사용자 요청 (POST /videos/generate)
  │
  ├─ 1단계: 크레딧 예약 (reserved_balance 차감)
  ├─ 2단계: 외부 API 비동기 요청 (job_id 얻음)
  ├─ 3단계: DB 작업 생성 (status='processing')
  ├─ 4단계: 백그라운드 폴링 시작
  └─ 5단계: 즉시 반환 (job_id, status='processing')

클라이언트 (GET /videos/{job_id})
  │
  ├─ 백그라운드 폴링 진행 중...
  └─ 상태 반환 (status, progress, estimated_time)

백그라운드 폴링 (async task)
  │
  ├─ 5초마다 외부 API 상태 확인
  ├─ 성공 → 크레딧 확정, 파일 저장
  ├─ 실패 → 크레딧 복원, 에러 기록
  └─ 타임아웃 → 크레딧 복원, 상태='failed'
```

### 2.3 구현 아키텍처

#### 컴포넌트 다이어그램

```
┌─────────────────────────────────────────────────────────────┐
│ FastAPI Application                                         │
├──────────────┬──────────────┬──────────────┬────────────────┤
│ API Layer    │ Service      │ Background   │ Storage        │
│              │ Layer        │ Tasks        │ Layer          │
├──────────────┼──────────────┼──────────────┼────────────────┤
│ POST         │ VideoService │ Celery Task  │ VideoJobs      │
│ /videos/gen. │ - validate   │ - poll_status│ Credits        │
│              │ - reserve    │ - retry      │ Transactions   │
│              │              │              │                │
│ GET          │ VideoService │              │                │
│ /videos/{id} │ - get_status │              │                │
│              │ - get_result │              │                │
└──────────────┴──────────────┴──────────────┴────────────────┘
```

### 2.4 크레딧 차감 메커니즘

#### 문제: 크레딧 손실 방지

현재 플로우의 문제점:
```
1. 크레딧 즉시 차감 (이미 available_balance에서 제거)
2. 외부 API 호출 실패
3. 크레딧 복원 코드에 버그 → 영구 손실
```

#### 해결책: 예약-확정 메커니즘 (Two-Phase Commit)

```
Credits 테이블 필드 (기존):
  - total_balance: 총 크레딧
  - available_balance: 사용 가능한 크레딧
  - reserved_balance: 예약된 크레딧

플로우:
  Step 1: 크레딧 예약 (예약 상태)
    SELECT ... FOR UPDATE (Lock)
    available_balance -= cost
    reserved_balance += cost
    COMMIT

  Step 2: 외부 API 호출 (성공/실패 불확정)

  Step 3a: 성공 시
    reserved_balance -= cost  (예약 → 확정)
    COMMIT

  Step 3b: 실패 시
    reserved_balance -= cost  (예약 취소)
    available_balance += cost (원상복구)
    COMMIT
```

#### SQL 스키마

```sql
-- Credits 테이블 (기존 필드 유지)
ALTER TABLE credits ADD COLUMN reserved_balance BIGINT DEFAULT 0;
ALTER TABLE credits ADD CONSTRAINT check_balance_sum
  CHECK (available_balance + reserved_balance <= total_balance);

-- 크레딧 예약 레코드
CREATE TABLE credit_reservations (
    id UUID PRIMARY KEY,
    user_id UUID FOREIGN KEY,
    video_job_id UUID FOREIGN KEY,
    amount BIGINT,
    status ENUM('reserved', 'confirmed', 'released'),
    created_at TIMESTAMP,
    confirmed_at TIMESTAMP,
    released_at TIMESTAMP
);

-- 트랜잭션 로그 (기존, 확장)
ALTER TABLE transactions ADD COLUMN video_job_id UUID FOREIGN KEY;
ALTER TABLE transactions ADD COLUMN reservation_id UUID FOREIGN KEY;
```

### 2.5 폴링 상태 머신

```
상태 다이어그램:

┌──────────┐
│ PENDING  │ (요청 수신, 크레딧 예약)
└────┬─────┘
     │ (외부 API 호출)
     ▼
┌──────────────┐
│ PROCESSING   │ (생성 중, 폴링 진행)
└────┬─────────┘
     │
     ├─ (완료) ──► ┌──────────────┐ ──► (확정) ──► ┌─────────┐
     │             │ COMPLETED    │                │ SUCCESS │
     │             └──────────────┘                └─────────┘
     │
     ├─ (실패) ──► ┌─────────────┐ ──► (복원) ──► ┌────────┐
     │             │ FAILED      │                │ FAILED │
     │             └─────────────┘                └────────┘
     │
     └─ (타임아웃) ─► ┌──────────────┐ ──► (복원) ──► ┌────────────┐
                     │ TIMEOUT      │                │ FAILED(TO) │
                     └──────────────┘                └────────────┘

상태 설명:
  PENDING: 크레딧 예약됨, 외부 API 요청 전송 대기
  PROCESSING: 폴링 진행 중
  COMPLETED: 외부 API 성공 응답
  FAILED: 외부 API 실패 응답
  TIMEOUT: 폴링 타임아웃
  SUCCESS: 최종 성공 (크레딧 확정)
  FAILED: 최종 실패 (크레딧 복원)
```

### 2.6 폴링 로직 상세

#### 폴링 간격 정책

```
Phase 1: 빠른 응답 (첫 1분)
  간격: 1초
  목적: 빠른 응답 API를 위해
  횟수: 60회

Phase 2: 중간 속도 (1-5분)
  간격: 5초
  목적: 일반적 API (Google Veo)
  횟수: 48회 (5분)

Phase 3: 느린 응답 (5-10분)
  간격: 10초
  목적: 느린 API (OpenAI Sora)
  횟수: 30회 (5분)

Total: 최대 16분, 138회 시도

최대 타임아웃: 10분
이유:
  - 대부분 API가 5분 이내 응답
  - 10분 이후는 서비스 장애로 판단
  - 사용자에게 빠른 피드백 제공
```

#### 재시도 정책 (Exponential Backoff)

```
시나리오: 일시적 네트워크 오류

1차 시도: 즉시 (0초)
  → 실패

2차 시도: 2초 + 랜덤(0-1초) = 2-3초 대기
  → 실패

3차 시도: 4초 + 랜덤(0-2초) = 4-6초 대기
  → 성공

수식: delay = min(2^n + random(0, 2^n), max_delay)
  - n: 시도 횟수 (0부터 시작)
  - max_delay: 60초 (최대 대기)
  - random: 지터 추가 (여러 요청 동시 처리 방지)
```

### 2.7 상태 조회 API 명세

#### 엔드포인트

```
GET /v1/videos/{job_id}
Authorization: Bearer {access_token}

응답 200:
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "processing",
  "progress": 50,
  "estimated_time": 45,
  "video_url": null,
  "error_message": null,
  "created_at": "2025-12-07T10:00:00Z",
  "started_at": "2025-12-07T10:01:00Z",
  "completed_at": null
}

상태값:
  - pending: 요청 수신, 크레딧 예약 완료
  - processing: 비디오 생성 중
  - completed: 생성 완료, 파일 저장 중
  - success: 완전 성공 (video_url 사용 가능)
  - failed: 생성 실패 (error_message 참고)

progress 필드:
  - 범위: 0-100
  - 계산:
    - pending: 0
    - processing: (경과시간 / 예상시간) * 100
    - completed: 95 (파일 저장 중)
    - success/failed: 100

estimated_time 필드:
  - 단위: 초
  - pending: null
  - processing: (예상완료시간 - 현재시간)
  - success: 0
  - failed: null
```

### 2.8 에러 처리 및 상태 코드

#### HTTP 상태 코드

| 상황 | HTTP | 사용자 메시지 | 재시도 | 비고 |
|------|------|-----------|---------|------|
| 크레딧 부족 | 402 | "Insufficient credits" | 불가 | 결제 필요 |
| 생성 중 (처음) | 202 | Accepted | 불가 | GET으로 상태 확인 |
| 생성 중 (진행) | 200 | OK | 가능 | polling endpoint |
| 생성 성공 | 200 | OK | - | video_url 포함 |
| 생성 실패 | 200 | OK | 가능 | error_message 포함 |
| API 타임아웃 | 504 | "Generation timeout" | 가능 | 다시 시도 가능 |
| API 거부 (429) | 429 | "Rate limit exceeded" | 예정 | Retry-After 헤더 |
| 서버 오류 | 500 | "Internal error" | 가능 | 개발팀 확인 |

#### 에러 코드 정의

```python
# app/schemas/errors.py

class VideoErrorCode(str, Enum):
    """비디오 생성 에러 코드"""

    # 입력 오류
    INVALID_PROMPT = "INVALID_PROMPT"
    INVALID_MODEL = "INVALID_MODEL"

    # 크레딧 오류
    INSUFFICIENT_CREDITS = "INSUFFICIENT_CREDITS"
    CREDIT_RESERVATION_FAILED = "CREDIT_RESERVATION_FAILED"

    # API 오류
    EXTERNAL_API_ERROR = "EXTERNAL_API_ERROR"
    EXTERNAL_API_TIMEOUT = "EXTERNAL_API_TIMEOUT"
    EXTERNAL_API_RATE_LIMIT = "EXTERNAL_API_RATE_LIMIT"

    # 저장 오류
    FILE_SAVE_FAILED = "FILE_SAVE_FAILED"
    FILE_STORAGE_ERROR = "FILE_STORAGE_ERROR"

    # 기타
    UNKNOWN_ERROR = "UNKNOWN_ERROR"

# 에러 응답 예시
{
  "error": "External API timeout after 10 minutes",
  "error_code": "EXTERNAL_API_TIMEOUT",
  "details": {
    "job_id": "550e8400-e29b-41d4-a716-446655440000",
    "api": "google_veo",
    "attempts": 138,
    "timeout_seconds": 600
  },
  "retry_available": True,
  "estimated_retry_delay": 300
}
```

### 2.9 Celery 작업 구현

#### 1단계: 크레딧 예약

```python
# app/services/video.py

from sqlalchemy import and_, select
from sqlalchemy.orm import Session
from app.models import Credits, CreditReservation, VideoJob

async def reserve_credits(
    user_id: UUID,
    model: str,
    db: Session
) -> CreditReservation:
    """
    비디오 생성 크레딧 예약

    두 단계 커밋:
      1. 예약: available_balance 감소, reserved_balance 증가
      2. 확정: 생성 성공 시, reserved_balance 감소
      또는
      2. 복원: 생성 실패 시, reserved_balance 감소, available_balance 증가
    """
    # 1. 크레딧 금액 계산
    model_info = await db.execute(
        select(ApiModel).where(ApiModel.name == model)
    )
    cost = model_info.base_credits_per_minute

    # 2. 예약 (Lock 적용)
    credits = await db.execute(
        select(Credits)
        .where(Credits.user_id == user_id)
        .with_for_update()  # 동시성 제어
    )

    if credits.available_balance < cost:
        raise InsufficientCreditsError(f"Need {cost}, have {credits.available_balance}")

    # 3. 잔액 변경
    credits.available_balance -= cost
    credits.reserved_balance += cost
    db.add(credits)

    # 4. 예약 기록 생성
    reservation = CreditReservation(
        id=uuid4(),
        user_id=user_id,
        amount=cost,
        status='reserved',
        created_at=datetime.utcnow()
    )
    db.add(reservation)

    # 5. 트랜잭션 로그 기록
    transaction = Transaction(
        id=uuid4(),
        user_id=user_id,
        type='reserve',
        amount=cost,
        reservation_id=reservation.id,
        created_at=datetime.utcnow()
    )
    db.add(transaction)

    await db.commit()

    return reservation
```

#### 2단계: 비동기 외부 API 호출

```python
# app/services/video.py

from app.integrations import GoogleVeoProvider, OpenAISoraProvider

async def submit_video_generation(
    user_id: UUID,
    prompt: str,
    model: str,
    reservation_id: UUID,
    db: Session
) -> dict:
    """
    외부 API에 비디오 생성 요청 제출

    반환: {'job_id': str, 'external_id': str}
    """
    # 1. 적절한 Provider 선택
    if model == 'google_veo':
        provider = GoogleVeoProvider()
    elif model == 'openai_sora':
        provider = OpenAISoraProvider()
    else:
        raise InvalidModelError(f"Unknown model: {model}")

    # 2. 외부 API 호출 (비동기)
    try:
        response = await provider.submit(prompt=prompt)
        external_id = response['id']

    except asyncio.TimeoutError:
        # 초기 제출 자체 실패 (매우 드문 경우)
        await release_credits(reservation_id, db)
        raise ExternalAPIError("API submission timeout")

    # 3. DB에 작업 생성
    video_job = VideoJob(
        id=uuid4(),
        user_id=user_id,
        prompt=prompt,
        model=model,
        status='processing',
        external_id=external_id,
        reservation_id=reservation_id,
        created_at=datetime.utcnow(),
        started_at=datetime.utcnow()
    )
    db.add(video_job)

    # 4. 트랜잭션 로그
    transaction = Transaction(
        id=uuid4(),
        user_id=user_id,
        type='video_generation_start',
        video_job_id=video_job.id,
        created_at=datetime.utcnow()
    )
    db.add(transaction)

    await db.commit()

    return {
        'job_id': str(video_job.id),
        'external_id': external_id
    }
```

#### 3단계: 백그라운드 폴링

```python
# app/tasks/video_polling.py

from celery import shared_task, current_task
from app.integrations import GoogleVeoProvider, OpenAISoraProvider
from app.services import StorageService, CreditService
from tenacity import retry, stop_after_attempt, wait_exponential
import asyncio

@shared_task(
    name="poll_video_status",
    max_retries=3,
    autoretry_for=(Exception,),
    retry_kwargs={'max_retries': 3}
)
def poll_video_status(job_id: str, external_id: str, model: str):
    """
    백그라운드에서 비디오 생성 상태 폴링

    프로세스:
      1. 폴링 간격에 따라 외부 API 상태 확인
      2. 성공: 파일 다운로드, 저장, 크레딧 확정
      3. 실패: 크레딧 복원, 에러 기록
      4. 타임아웃: 크레딧 복원
    """
    job_id = UUID(job_id)

    # 폴링 파라미터
    poll_phases = [
        {'interval': 1, 'max_attempts': 60},      # 1분: 1초마다
        {'interval': 5, 'max_attempts': 48},      # 5분: 5초마다
        {'interval': 10, 'max_attempts': 30},     # 5분: 10초마다
    ]

    # 1. Provider 선택
    if model == 'google_veo':
        provider = GoogleVeoProvider()
    elif model == 'openai_sora':
        provider = OpenAISoraProvider()
    else:
        logger.error(f"Invalid model: {model}")
        return

    db = SessionLocal()
    storage_service = StorageService()
    credit_service = CreditService()

    total_attempts = 0

    try:
        # 2. 다단계 폴링 시작
        for phase in poll_phases:
            for attempt in range(phase['max_attempts']):
                total_attempts += 1

                # 상태 확인
                status_response = provider.get_status(external_id)

                if status_response['status'] == 'completed':
                    # 성공: 파일 다운로드
                    logger.info(f"Video {job_id} completed by API")

                    video_url = status_response['video_url']
                    file_content = await provider.download_file(video_url)

                    # 파일 저장
                    file_path = await save_video_file(
                        job_id=job_id,
                        content=file_content,
                        storage_service=storage_service
                    )

                    # DB 업데이트
                    video_job = db.query(VideoJob).get(job_id)
                    video_job.status = 'completed'
                    video_job.completed_at = datetime.utcnow()
                    video_job.video_url = file_path
                    video_job.file_size = len(file_content)
                    video_job.expires_at = datetime.utcnow() + timedelta(days=30)
                    video_job.retry_count = total_attempts
                    db.commit()

                    # 크레딧 확정
                    reservation = db.query(CreditReservation).get(
                        video_job.reservation_id
                    )
                    await credit_service.confirm_credit(reservation, db)

                    logger.info(f"Video {job_id} processing completed successfully")
                    return {"status": "success"}

                elif status_response['status'] == 'failed':
                    # 실패
                    logger.warning(f"Video {job_id} failed by API")

                    video_job = db.query(VideoJob).get(job_id)
                    video_job.status = 'failed'
                    video_job.error_message = status_response.get('error')
                    video_job.error_code = 'EXTERNAL_API_ERROR'
                    video_job.completed_at = datetime.utcnow()
                    video_job.retry_count = total_attempts
                    db.commit()

                    # 크레딧 복원
                    reservation = db.query(CreditReservation).get(
                        video_job.reservation_id
                    )
                    await credit_service.release_credit(reservation, db)

                    logger.info(f"Video {job_id} failed, credits released")
                    return {"status": "failed"}

                elif status_response['status'] == 'processing':
                    # 진행 중: 다음 폴링 대기
                    current_task.update_state(
                        state='PROGRESS',
                        meta={'current': attempt + 1, 'total': phase['max_attempts']}
                    )

                    # 진행률 계산 (DB 업데이트)
                    progress = (total_attempts / 138) * 100  # 138 = 총 시도 횟수
                    video_job = db.query(VideoJob).get(job_id)
                    video_job.metadata = {
                        'poll_attempt': total_attempts,
                        'phase': poll_phases.index(phase),
                        'progress': progress
                    }
                    db.commit()

                    # 대기
                    asyncio.sleep(phase['interval'])
                    continue

                else:
                    logger.error(f"Unknown status: {status_response['status']}")
                    continue

        # 3. 폴링 타임아웃 (모든 phase 완료)
        logger.warning(f"Video {job_id} polling timeout after {total_attempts} attempts")

        video_job = db.query(VideoJob).get(job_id)
        video_job.status = 'failed'
        video_job.error_message = f"External API timeout after {total_attempts * 10} seconds"
        video_job.error_code = 'EXTERNAL_API_TIMEOUT'
        video_job.completed_at = datetime.utcnow()
        video_job.retry_count = total_attempts
        db.commit()

        # 크레딧 복원
        reservation = db.query(CreditReservation).get(video_job.reservation_id)
        await credit_service.release_credit(reservation, db)

        return {"status": "timeout"}

    except Exception as e:
        logger.error(f"Polling error for job {job_id}: {e}")

        # DB에 에러 기록
        video_job = db.query(VideoJob).get(job_id)
        video_job.status = 'failed'
        video_job.error_message = str(e)
        video_job.error_code = 'UNKNOWN_ERROR'
        video_job.completed_at = datetime.utcnow()
        video_job.retry_count = total_attempts
        db.commit()

        # 크레딧 복원
        reservation = db.query(CreditReservation).get(video_job.reservation_id)
        await credit_service.release_credit(reservation, db)

        raise

    finally:
        db.close()
```

### 2.10 클라이언트 폴링 가이드

#### 클라이언트 구현 예시 (JavaScript)

```javascript
// client/services/videoService.js

class VideoService {
  async generateVideo(prompt, model) {
    // 1. 비디오 생성 요청 (비동기)
    const response = await fetch('/api/v1/videos/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ prompt, model })
    });

    if (response.status === 402) {
      throw new Error('Insufficient credits');
    }

    const data = await response.json();
    return data.job_id;
  }

  async pollVideoStatus(jobId, options = {}) {
    const {
      maxWaitTime = 600000,  // 10분
      onProgress = null,
      onComplete = null,
      onError = null
    } = options;

    const startTime = Date.now();

    while (Date.now() - startTime < maxWaitTime) {
      try {
        // 2. 상태 조회
        const response = await fetch(`/api/v1/videos/${jobId}`, {
          headers: { 'Authorization': `Bearer ${token}` }
        });

        const data = await response.json();

        // 3. 상태 확인
        if (data.status === 'processing') {
          // 진행 중
          if (onProgress) {
            onProgress({
              progress: data.progress,
              estimatedTime: data.estimated_time
            });
          }

          // 5초 대기 후 재시도
          await this.sleep(5000);
          continue;
        }

        if (data.status === 'success') {
          // 완료
          if (onComplete) {
            onComplete({
              videoUrl: data.video_url,
              duration: data.video_duration
            });
          }
          return data;
        }

        if (data.status === 'failed') {
          // 실패
          if (onError) {
            onError({
              message: data.error_message,
              code: data.error_code
            });
          }
          throw new Error(data.error_message);
        }

      } catch (error) {
        if (onError) {
          onError({ message: error.message });
        }
        throw error;
      }
    }

    // 타임아웃
    throw new Error('Video generation timeout');
  }

  sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
  }
}
```

#### 사용 예시

```javascript
// UI 컴포넌트

async function handleGenerateVideo(prompt, model) {
  try {
    // 1. 비디오 생성 요청
    console.log('Submitting video generation...');
    const jobId = await videoService.generateVideo(prompt, model);

    // 2. 상태 폴링 (UI 업데이트 포함)
    const result = await videoService.pollVideoStatus(jobId, {
      maxWaitTime: 600000,  // 10분

      onProgress: (data) => {
        updateProgressBar(data.progress);
        updateEstimatedTime(data.estimatedTime);
      },

      onComplete: (data) => {
        showSuccess('Video generated successfully!');
        displayVideoLink(data.videoUrl);
      },

      onError: (error) => {
        showError(`Failed: ${error.message}`);
      }
    });

  } catch (error) {
    console.error('Video generation failed:', error);
    showError(error.message);
  }
}
```

---

## 3. 구현 체크리스트

### 3.1 데이터베이스 변경

- [ ] VideoJobs 테이블 확장 (파일 관리 필드 추가)
- [ ] Credits 테이블 reserved_balance 추가
- [ ] CreditReservations 테이블 생성
- [ ] Transactions 테이블 video_job_id, reservation_id 추가
- [ ] 인덱스 추가 (expires_at, user_created 등)
- [ ] 제약 조건 추가 (balance 검증)

### 3.2 백엔드 구현

#### 비디오 파일 생명 주기
- [ ] StorageProvider 추상 클래스 정의
- [ ] LocalStorageProvider 구현
- [ ] S3StorageProvider 구현
- [ ] StorageService 래퍼 구현
- [ ] notify_expiring_videos 태스크 구현
- [ ] cleanup_expired_videos 태스크 구현
- [ ] cleanup_orphaned_files 태스크 구현 (선택)
- [ ] Celery Beat 스케줄 설정

#### 외부 API 타임아웃 대응
- [ ] reserve_credits 서비스 구현
- [ ] submit_video_generation 서비스 구현
- [ ] poll_video_status Celery 태스크 구현
- [ ] confirm_credit 서비스 구현
- [ ] release_credit 서비스 구현
- [ ] 에러 코드 정의 및 처리
- [ ] POST /videos/generate 엔드포인트 수정
- [ ] GET /videos/{job_id} 엔드포인트 수정

### 3.3 API 업데이트

- [ ] POST /videos/generate 스펙 수정 (202 Accepted)
- [ ] GET /videos/{job_id} 스펙 수정 (진행률, 예상 시간)
- [ ] GET /videos/{job_id}/result 엔드포인트 추가
- [ ] API 문서 업데이트 (클라이언트 폴링 가이드)

### 3.4 테스트

#### 단위 테스트
- [ ] reserve_credits 테스트
- [ ] release_credit 테스트
- [ ] StorageProvider 테스트
- [ ] poll_video_status 테스트 (Mock API)

#### 통합 테스트
- [ ] 전체 비디오 생성 플로우
- [ ] 크레딧 예약-확정 메커니즘
- [ ] 타임아웃 & 재시도 시나리오
- [ ] 파일 생명 주기

#### E2E 테스트
- [ ] 사용자 비디오 생성 (Google Veo)
- [ ] 사용자 비디오 생성 (OpenAI Sora)
- [ ] 실패 시 크레딧 복원
- [ ] 폴링 상태 조회

### 3.5 배포

- [ ] 환경 변수 설정 (STORAGE_TYPE, S3_BUCKET 등)
- [ ] 데이터베이스 마이그레이션 실행
- [ ] Celery 워커 시작
- [ ] Celery Beat 스케줄러 시작
- [ ] 모니터링 설정 (Sentry, CloudWatch 등)

---

## 4. 아키텍처 다이어그램

### 4.1 비디오 생성 전체 플로우

```
사용자 요청
    │
    ▼
┌─────────────────────────────────────────┐
│ POST /videos/generate                   │
│ - 크레딧 예약                            │
│ - 외부 API 호출 (비동기)                 │
│ - DB 작업 생성                          │
│ - 백그라운드 폴링 시작                   │
└─────────────────────────────────────────┘
    │
    └─ 즉시 반환: {job_id, status: 'processing'}

    ┌─────────────────────────────────────────┐
    │ 백그라운드 폴링 (Celery Task)            │
    │ - 5초마다 상태 확인                     │
    │ - 최대 10분                             │
    └─────────────────────────────────────────┘
    │
    ├─ 완료 → 파일 저장 → 크레딧 확정 → SUCCESS
    ├─ 실패 → 크레딧 복원 → FAILED
    └─ 타임아웃 → 크레딧 복원 → TIMEOUT

클라이언트 폴링
    │
    ▼
┌─────────────────────────────────────────┐
│ GET /videos/{job_id}                    │
│ - 상태 조회                              │
│ - 진행률 반환                            │
│ - 예상 시간 반환                        │
└─────────────────────────────────────────┘
    │
    ├─ processing → 5초 후 재시도
    ├─ success → video_url 반환
    └─ failed → error_message 반환
```

### 4.2 크레딧 관리 플로우

```
사용자 자산
    │
    ├─ total_balance (총 크레딧)
    │   └─ available_balance (사용 가능)
    │   └─ reserved_balance (예약됨)

비디오 생성 요청
    │
    ▼
Step 1: 크레딧 예약
    available_balance -= cost
    reserved_balance += cost

Step 2: 외부 API 호출
    (결과 불확정)

Step 3a: 생성 성공
    reserved_balance -= cost (예약 해제)
    ✓ 크레딧 확정, 파일 저장

Step 3b: 생성 실패/타임아웃
    reserved_balance -= cost (예약 해제)
    available_balance += cost (복원)
    ✓ 크레딧 복원
```

### 4.3 파일 생명 주기

```
파일 생성
    │
    ▼
저장 (로컬 또는 S3)
    │ (만료: 30일 후)
    │
Day 23: 사전 알림
    ├─ 이메일 발송
    ├─ 인앱 알림
    └─ DB 갱신
    │
Day 30: 만료
    ├─ Status: EXPIRED
    ├─ Cron Job 실행
    └─ 파일 삭제 예약
    │
Day 30 + 1h: 실제 삭제
    ├─ 파일 삭제 (S3/로컬)
    ├─ Status: DELETED
    ├─ deleted_at 기록
    └─ 감사 로깅
```

---

## 5. 위험 완화 전략

### 5.1 크레딧 손실 방지

| 시나리오 | 문제 | 해결책 | 검증 |
|---------|------|-------|------|
| API 호출 실패 | 크레딧 영구 손실 | 예약-확정 메커니즘 | release_credit 테스트 |
| 중복 요청 | 크레딧 중복 차감 | Idempotency Key | 같은 키로 중복 요청 테스트 |
| DB 트랜잭션 실패 | 크레딧 불일치 | BEGIN...COMMIT 원자성 | 트랜잭션 롤백 테스트 |

### 5.2 폴링 신뢰성

| 시나리오 | 문제 | 해결책 | 검증 |
|---------|------|-------|------|
| 폴링 태스크 크래시 | 상태 업데이트 중단 | Celery 재시도 + 모니터링 | 태스크 재시작 테스트 |
| API 일시 장애 | 폴링 실패 | Exponential Backoff | 재시도 로직 테스트 |
| 타임아웃 판정 오류 | 실제로 진행 중이던 작업 | 충분한 타임아웃 (10분) | API 응답 시간 테스트 |

### 5.3 파일 관리 안정성

| 시나리오 | 문제 | 해결책 | 검증 |
|---------|------|-------|------|
| 파일 다운로드 실패 | 저장되지 않은 파일 | 재다운로드 로직 + 재시도 | 다운로드 실패 테스트 |
| 저장소 용량 부족 | 신규 파일 저장 불가 | 용량 모니터링 + 알림 | 용량 부족 시뮬레이션 |
| 고아 파일 누적 | 스토리지 낭비 | cleanup_orphaned_files 태스크 | 정기 정리 검증 |

---

## 6. 성능 고려사항

### 6.1 데이터베이스 성능

```sql
-- 주요 쿼리별 인덱스 전략

-- 1. 만료 파일 조회 (매일 자정)
CREATE INDEX idx_video_jobs_expires_cleanup
  ON video_jobs(expires_at)
  WHERE deleted_at IS NULL
  AND status IN ('completed', 'expired');

-- 2. 사용자별 비디오 조회 (클라이언트 폴링)
CREATE INDEX idx_video_jobs_user_created
  ON video_jobs(user_id, created_at DESC);

-- 3. 상태별 조회
CREATE INDEX idx_video_jobs_status
  ON video_jobs(status)
  WHERE deleted_at IS NULL;

-- 4. 크레딧 예약 조회
CREATE INDEX idx_credit_reservations_user_status
  ON credit_reservations(user_id, status, created_at DESC);
```

### 6.2 API 응답 시간 목표

| 엔드포인트 | 목표 | 측정 방법 |
|-----------|------|---------|
| POST /videos/generate | < 500ms | 크레딧 예약 + API 제출 시간 |
| GET /videos/{job_id} | < 100ms | DB 조회만 (폴링) |
| GET /videos/{job_id}/result | < 200ms | S3 Presigned URL 생성 |

### 6.3 Celery 워커 설정

```python
# celery_config.py

class CeleryConfig:
    # 폴링 작업 전용 큐
    CELERY_TASK_ROUTES = {
        'app.tasks.video_polling.poll_video_status': {'queue': 'video_polling'},
        'app.tasks.video_cleanup.*': {'queue': 'cleanup'},
    }

    # 동시 실행 제한
    CELERY_WORKER_PREFETCH_MULTIPLIER = 1  # 1개씩 처리

    # 타임아웃 설정
    CELERY_TASK_SOFT_TIME_LIMIT = 630  # 10분 30초 (폴링 최대 시간)
    CELERY_TASK_TIME_LIMIT = 660       # 11분 (강제 종료)
```

---

## 7. 모니터링 및 알림

### 7.1 주요 메트릭

```
1. 비디오 생성
   - 성공률: successful / total
   - 평균 생성 시간
   - 타임아웃 비율

2. 크레딧 관리
   - 예약 성공률
   - 복원 비율 (실패로 인한)
   - 크레딧 불일치 발생 건수

3. 파일 관리
   - 저장소 사용량
   - 만료 파일 정리 건수
   - 고아 파일 정리 건수
```

### 7.2 알림 규칙

```
1. Critical (즉시 응답)
   - 크레딧 불일치 감지
   - 저장소 용량 90% 이상
   - Celery 워커 다운

2. Warning (1시간 내 확인)
   - 비디오 생성 실패율 > 10%
   - API 타임아웃율 > 5%
   - 폴링 재시도율 > 20%

3. Info (일일 리뷰)
   - 정상 작동 여부
   - 성능 메트릭 트렌드
```

---

## 8. 마이그레이션 계획

### 8.1 로컬 → S3 전환

```
Phase 1: 준비 (1주)
  - S3 버킷 생성
  - IAM 정책 설정
  - StorageProvider 테스트

Phase 2: 이중 저장 (2주)
  - 신규 파일은 S3에 저장
  - 기존 파일은 로컬 유지
  - 둘 다 읽기 가능

Phase 3: 마이그레이션 (1주)
  - 기존 로컬 파일을 S3로 복사
  - 경로 업데이트
  - 검증 및 정리

Phase 4: 완전 전환 (지속)
  - 로컬 저장 비활성화
  - 정기 모니터링
```

---

## 9. 최종 권고사항

### 즉시 실행 (Phase 3 전)

1. **데이터베이스 마이그레이션** 실행
   - VideoJobs 테이블 확장
   - CreditReservations 테이블 생성
   - 인덱스 추가

2. **비디오 파일 저장 전략** 결정
   - 초기: 로컬 파일시스템
   - 저장 경로: `/data/videos/{user_id}/{job_id}.mp4`
   - 프로덕션: AWS S3로 전환

3. **크레딧 관리 메커니즘** 구현
   - 예약-확정 (Two-Phase) 메커니즘
   - 동시성 제어 (SELECT...FOR UPDATE)

### Phase 4 구현 중

1. **Celery 태스크 구현**
   - notify_expiring_videos
   - cleanup_expired_videos
   - poll_video_status

2. **API 업데이트**
   - POST /videos/generate (202 Accepted)
   - GET /videos/{job_id} (진행률, 예상 시간)

3. **클라이언트 폴링 가이드** 제공
   - 폴링 간격: 5초 권장
   - 최대 대기: 10분

### 운영 단계

1. **정기 모니터링**
   - 비디오 생성 성공률
   - 크레딧 불일치 감시
   - 저장소 사용량

2. **정기 정리**
   - 만료 파일 자동 삭제
   - 고아 파일 정리

3. **성능 최적화**
   - 폴링 간격 조정 (실제 API 응답 시간 기반)
   - DB 파티셔닝 (데이터 증가 시)

---

## 10. 참고 문서

- final_design_validation_report.md: 검증 결과 및 누락 항목
- module-intent-architect_module_spec.md: Video Module 명세
- api-contract-designer_api_spec.md: API 공식 계약
- database-architect_db_design.md: DB 스키마 설계
- contract_spec_author_implementation_guide.md: 구현 가이드

---

## Appendix: 용어 정의

| 용어 | 정의 |
|------|------|
| **Job ID** | 비디오 생성 작업의 고유 식별자 (UUID) |
| **External ID** | 외부 API가 반환한 작업 ID |
| **Polling** | 주기적으로 상태를 확인하는 메커니즘 |
| **Reservation** | 크레딧 예약 기록 (최종 확정 전) |
| **Presigned URL** | 시간 제한이 있는 일시적 다운로드 URL |
| **Two-Phase Commit** | 예약-확정 트랜잭션 메커니즘 |
| **Exponential Backoff** | 재시도 간격을 지수적으로 증가시키는 전략 |

---

**문서 작성 완료**
**상태**: 구현 준비 완료
**다음 단계**: Phase 4 비디오 모듈 구현
