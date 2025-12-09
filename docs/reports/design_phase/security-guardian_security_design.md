# Veo 서버 보안 설계 문서

**작성자**: Security Guardian  
**작성일**: 2025-11-26  
**프로젝트**: Google Veo, OpenAI Sora 등 비디오 생성 API 연동 RESTful API 서버

---

## 📋 Executive Summary

본 문서는 비디오 생성 API 연동 서버의 종합적인 보안 설계를 제시합니다. 단순하고 명확한 구조를 유지하면서도 보안과 성능을 모두 확보하는 것을 목표로 합니다.

**핵심 보안 원칙**:
- 최소 권한 원칙 (Principle of Least Privilege)
- 깊이 있는 방어 (Defense in Depth)
- 보안과 사용성의 균형
- 정기적인 보안 검토

---

## 1. 인증 & 인가 (Authentication & Authorization)

### 1.1 인증 메커니즘: JWT (JSON Web Token)

#### 선택 이유
- **Stateless**: 서버 세션 저장소 불필요 → 수평 확장 용이
- **간단한 구조**: 프로젝트의 "단순함" 철학과 일치
- **표준 기술**: OAuth 2.0 호환성
- **빠른 검증**: 토큰 암호화로 빠른 인증 처리

#### JWT 구조
```
Header: {
  "alg": "HS256",
  "typ": "JWT"
}

Payload: {
  "user_id": "uuid",
  "username": "user@example.com",
  "role": "user" | "admin",
  "iat": 1234567890,
  "exp": 1234571490,
  "iss": "veo-server"
}

Signature: HMACSHA256(base64(header) + "." + base64(payload), SECRET_KEY)
```

#### 토큰 정책
| 항목 | 값 | 이유 |
|------|-----|------|
| 액세스 토큰 (Access Token) | 15분 | 짧은 만료로 도용 시 피해 최소화 |
| 리프레시 토큰 (Refresh Token) | 7일 | 사용자 편의성과 보안의 균형 |
| 서명 알고리즘 | HS256 | 단순하고 빠름 |
| 토큰 저장소 | HttpOnly 쿠키 | XSS 공격 방어 |

### 1.2 역할 기반 접근 제어 (RBAC)

#### 역할 정의

```
┌─────────────────────────────────────────────────────────────┐
│                    RBAC 권한 구조                            │
├──────────────┬──────────────┬──────────────┬────────────────┤
│ 기능         │ 일반 사용자  │ 프리미엄     │ 관리자         │
├──────────────┼──────────────┼──────────────┼────────────────┤
│ 회원가입     │ ✓ (공개)     │ N/A          │ N/A            │
│ 로그인       │ ✓ (공개)     │ N/A          │ ✓ (공개)       │
│ 영상 생성    │ ✓ (크레딧)   │ ✓ (크레딧)   │ N/A            │
│ 크레딧 충전  │ ✓            │ ✓            │ N/A            │
│ 결제 정보    │ ✓ (개인)     │ ✓ (개인)     │ N/A            │
│ 사용 내역    │ ✓ (개인)     │ ✓ (개인)     │ N/A            │
│ 사용자 관리  │ ✗            │ ✗            │ ✓ (Admin)      │
│ 크레딧 관리  │ ✗            │ ✗            │ ✓ (Admin)      │
│ 감사 로그    │ ✗            │ ✗            │ ✓ (Admin)      │
│ 시스템 설정  │ ✗            │ ✗            │ ✓ (Admin)      │
└──────────────┴──────────────┴──────────────┴────────────────┘
```

#### 권한 검증 구현

```python
# FastAPI Dependency 활용
from fastapi import Depends, HTTPException, status
from jose import JWTError, jwt

async def get_current_user(token: str = Depends(oauth2_scheme)):
    """JWT 토큰에서 사용자 정보 추출"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("user_id")
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )
    return user_id

async def get_admin_user(user_id: str = Depends(get_current_user)):
    """Admin 권한 검증"""
    user = await db.get_user(user_id)
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return user

# 사용 예시
@app.get("/api/admin/users")
async def list_users(admin: User = Depends(get_admin_user)):
    return await db.get_all_users()
```

### 1.3 토큰 갱신 메커니즘

```python
@app.post("/api/auth/refresh")
async def refresh_token(refresh_token: str):
    """
    Refresh Token으로 새로운 Access Token 발급
    
    보안 조건:
    1. Refresh Token 만료 확인
    2. Refresh Token 블랙리스트 확인
    3. 사용자 상태 확인 (밴, 삭제 등)
    """
    try:
        payload = jwt.decode(refresh_token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("user_id")
        
        # 사용자 상태 확인
        user = await db.get_user(user_id)
        if not user or user.is_banned or user.is_deleted:
            raise HTTPException(status_code=401, detail="User not found")
        
        # 새 Access Token 발급
        new_access_token = create_access_token(user_id, user.role)
        return {"access_token": new_access_token, "token_type": "bearer"}
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
```

---

## 2. 데이터 보호 (Data Protection)

### 2.1 민감 데이터 분류

| 데이터 종류 | 분류 | 저장 방식 | 전송 방식 | 접근 제어 |
|------------|------|---------|---------|---------|
| 비밀번호 | PII | bcrypt + Salt | HTTPS only | 암호화 저장 |
| 이메일 | PII | plaintext | HTTPS only | 사용자만 접근 |
| 결제정보 | PCI-DSS | 토큰화 (외부) | HTTPS + TLS | 관리자 감시 |
| API 키 | Secret | 암호화 저장 | 환경변수 | 환경변수만 |
| 크레딧 잔액 | Public | plaintext | HTTPS | 사용자 소유 데이터 |
| 사용 내역 | Private | plaintext | HTTPS | 사용자만 접근 |

### 2.2 비밀번호 정책

```python
import bcrypt
import re

class PasswordPolicy:
    """비밀번호 정책 검증"""
    
    MIN_LENGTH = 12
    REQUIRE_UPPERCASE = True
    REQUIRE_LOWERCASE = True
    REQUIRE_DIGIT = True
    REQUIRE_SPECIAL = True
    
    @staticmethod
    def validate(password: str) -> tuple[bool, str]:
        """
        비밀번호 정책 검증
        
        규칙:
        - 최소 12자
        - 대문자, 소문자, 숫자, 특수문자 포함
        - 연속된 문자/숫자 금지
        - 흔한 비밀번호 금지 (추후 사전 구축)
        """
        if len(password) < PasswordPolicy.MIN_LENGTH:
            return False, "Password must be at least 12 characters"
        
        if PasswordPolicy.REQUIRE_UPPERCASE and not re.search(r'[A-Z]', password):
            return False, "Password must contain uppercase letter"
        
        if PasswordPolicy.REQUIRE_LOWERCASE and not re.search(r'[a-z]', password):
            return False, "Password must contain lowercase letter"
        
        if PasswordPolicy.REQUIRE_DIGIT and not re.search(r'\d', password):
            return False, "Password must contain digit"
        
        if PasswordPolicy.REQUIRE_SPECIAL and not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            return False, "Password must contain special character"
        
        # 연속된 문자/숫자 확인
        if re.search(r'(.)\1{2,}', password):
            return False, "Password cannot contain repeated characters"
        
        return True, "Valid"
    
    @staticmethod
    def hash_password(password: str) -> str:
        """비밀번호 해싱 (bcrypt, rounds=12)"""
        salt = bcrypt.gensalt(rounds=12)
        return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
    
    @staticmethod
    def verify_password(password: str, hashed: str) -> bool:
        """비밀번호 검증"""
        return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

# 회원가입 예시
@app.post("/api/auth/signup")
async def signup(email: str, password: str, username: str):
    # 비밀번호 정책 검증
    is_valid, message = PasswordPolicy.validate(password)
    if not is_valid:
        raise HTTPException(status_code=400, detail=message)
    
    # 중복 확인
    if await db.user_exists(email):
        raise HTTPException(status_code=409, detail="Email already exists")
    
    # 비밀번호 해싱
    hashed_password = PasswordPolicy.hash_password(password)
    
    # 사용자 생성
    user = await db.create_user(
        email=email,
        username=username,
        password=hashed_password,
        role="user"
    )
    
    return {"user_id": user.id, "email": user.email}
```

### 2.3 암호화 전략

#### 저장 시 암호화 (Encryption at Rest)
```python
from cryptography.fernet import Fernet

class EncryptionService:
    """민감 데이터 암호화"""
    
    def __init__(self, encryption_key: str):
        self.cipher = Fernet(encryption_key)
    
    def encrypt(self, plaintext: str) -> str:
        """평문 암호화"""
        return self.cipher.encrypt(plaintext.encode()).decode()
    
    def decrypt(self, ciphertext: str) -> str:
        """암호문 복호화"""
        return self.cipher.decrypt(ciphertext.encode()).decode()

# 사용 예시: API 키 저장
@app.post("/api/admin/api-keys")
async def create_api_key(description: str, admin: User = Depends(get_admin_user)):
    api_key = secrets.token_urlsafe(32)
    encrypted_key = encryption_service.encrypt(api_key)
    
    await db.create_api_key(
        description=description,
        encrypted_key=encrypted_key,
        created_by=admin.id
    )
    
    return {"api_key": api_key, "note": "Store this safely, it won't be shown again"}
```

#### 전송 시 암호화 (Encryption in Transit)
- **모든 API**: HTTPS/TLS 1.3 이상 필수
- **내부 통신**: mTLS (mutual TLS) 고려
- **결제 정보**: 외부 결제 서비스로 위임 (PCI DSS 준수 피함)

### 2.4 개인정보보호 (PII Handling)

```python
class PIIHandler:
    """개인정보 보호 및 마스킹"""
    
    @staticmethod
    def mask_email(email: str) -> str:
        """이메일 마스킹: user***@example.com"""
        local, domain = email.split('@')
        if len(local) > 3:
            masked = local[:2] + '*' * (len(local) - 3) + local[-1:]
        else:
            masked = '*' * len(local)
        return f"{masked}@{domain}"
    
    @staticmethod
    def mask_phone(phone: str) -> str:
        """전화번호 마스킹: ***-****-1234"""
        return f"***-****-{phone[-4:]}"
    
    @staticmethod
    def is_pii_data(key: str) -> bool:
        """PII 데이터 판별"""
        pii_fields = {'password', 'email', 'phone', 'ssn', 'credit_card', 'api_key'}
        return key.lower() in pii_fields

# 로깅 시 PII 마스킹
import logging

class PIIFilter(logging.Filter):
    """로그에서 PII 제거"""
    
    PII_PATTERNS = {
        'email': r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',
        'credit_card': r'\b(?:\d{4}[\s-]?){3}\d{4}\b',
        'phone': r'\b(?:\+?1[-.\s]?)?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}\b',
        'api_key': r'(?:api[_-]?key|key)[\'"\s:=]+([a-zA-Z0-9_\-]+)',
    }
    
    def filter(self, record: logging.LogRecord) -> bool:
        """로그 레코드에서 PII 마스킹"""
        record.msg = self._mask_pii(str(record.msg))
        return True
    
    def _mask_pii(self, message: str) -> str:
        """메시지에서 PII 패턴 찾아 마스킹"""
        import re
        for pii_type, pattern in self.PII_PATTERNS.items():
            message = re.sub(pattern, f'[REDACTED_{pii_type.upper()}]', message)
        return message

# 로거 설정
logging.basicConfig()
logger = logging.getLogger(__name__)
logger.addFilter(PIIFilter())
```

---

## 3. API 보안 (API Security)

### 3.1 HTTPS/TLS 적용

```python
# FastAPI with HTTPS
from fastapi import FastAPI
from fastapi.middleware.httpsredirect import HTTPSRedirectMiddleware

app = FastAPI()

# HTTP → HTTPS 자동 리다이렉트
app.add_middleware(HTTPSRedirectMiddleware)

# HTTPS 설정 (운영 환경)
# uvicorn main:app --ssl-keyfile=key.pem --ssl-certfile=cert.pem --host 0.0.0.0 --port 443
```

### 3.2 CORS (Cross-Origin Resource Sharing) 정책

```python
from fastapi.middleware.cors import CORSMiddleware

# CORS 설정
ALLOWED_ORIGINS = {
    "production": ["https://veo.example.com"],
    "staging": ["https://staging.veo.example.com", "http://localhost:3000"],
    "development": ["http://localhost:3000", "http://localhost:8000"],
}

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS[ENVIRONMENT],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
    max_age=3600,  # Preflight 캐시 1시간
)
```

### 3.3 CSRF (Cross-Site Request Forgery) 보호

```python
from fastapi.middleware.csrf import CSRFMiddleware

# CSRF 토큰 생성
@app.get("/api/csrf-token")
async def get_csrf_token():
    """CSRF 토큰 발급 (프론트엔드에서 요청)"""
    token = secrets.token_urlsafe(32)
    # Redis에 저장 (유효시간 1시간)
    await redis_client.set(f"csrf:{token}", "valid", ex=3600)
    return {"csrf_token": token}

# CSRF 미들웨어
class CSRFMiddleware:
    """CSRF 토큰 검증"""
    
    SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
    
    async def __call__(self, request: Request, call_next):
        if request.method not in self.SAFE_METHODS:
            csrf_token = request.headers.get("X-CSRF-Token")
            if not csrf_token:
                raise HTTPException(status_code=403, detail="CSRF token missing")
            
            # Redis에서 토큰 확인
            valid = await redis_client.get(f"csrf:{csrf_token}")
            if not valid:
                raise HTTPException(status_code=403, detail="Invalid CSRF token")
            
            # 토큰 소비 (1회용)
            await redis_client.delete(f"csrf:{csrf_token}")
        
        return await call_next(request)
```

### 3.4 입력 검증 (Input Validation)

```python
from pydantic import BaseModel, EmailStr, validator
import re

class SignupRequest(BaseModel):
    """회원가입 입력 검증"""
    
    email: EmailStr
    username: str
    password: str
    
    @validator('username')
    def validate_username(cls, v):
        """사용자명 검증: 3-32자, 알파벳/숫자/하이픈만"""
        if not (3 <= len(v) <= 32):
            raise ValueError('Username must be 3-32 characters')
        
        if not re.match(r'^[a-zA-Z0-9_-]+$', v):
            raise ValueError('Username can only contain letters, numbers, hyphens, underscores')
        
        return v
    
    @validator('password')
    def validate_password(cls, v):
        """비밀번호 검증 (PasswordPolicy 참조)"""
        is_valid, message = PasswordPolicy.validate(v)
        if not is_valid:
            raise ValueError(message)
        return v

class VideoGenerationRequest(BaseModel):
    """비디오 생성 요청 입력 검증"""
    
    prompt: str
    model: str  # "google-veo" | "openai-sora"
    duration: int  # 1-60 초
    
    @validator('prompt')
    def validate_prompt(cls, v):
        """프롬프트 검증"""
        if not (1 <= len(v) <= 2000):
            raise ValueError('Prompt must be 1-2000 characters')
        
        # XSS 방지: HTML 태그 제거
        if re.search(r'<[^>]*>', v):
            raise ValueError('HTML tags not allowed')
        
        return v
    
    @validator('model')
    def validate_model(cls, v):
        """모델 검증"""
        if v not in ['google-veo', 'openai-sora']:
            raise ValueError('Invalid model')
        return v
    
    @validator('duration')
    def validate_duration(cls, v):
        """길이 검증"""
        if not (1 <= v <= 60):
            raise ValueError('Duration must be 1-60 seconds')
        return v

# SQL Injection 방지: 모든 쿼리에 파라미터화 사용
async def get_user_by_email(email: str) -> User:
    """사용자 조회 (안전한 쿼리)"""
    # ❌ 위험: query = f"SELECT * FROM users WHERE email = '{email}'"
    # ✅ 안전: 파라미터화 쿼리 사용
    query = "SELECT * FROM users WHERE email = $1"
    result = await db.fetchrow(query, email)
    return User(**result) if result else None
```

### 3.5 API Rate Limiting

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter

# 엔드포인트별 레이트 리미팅
RATE_LIMITS = {
    "signup": "5/hour",          # 회원가입: 시간당 5회
    "login": "10/hour",          # 로그인: 시간당 10회
    "video_generation": "10/day", # 비디오 생성: 일일 10회
    "credit_purchase": "5/day",   # 충전: 일일 5회
}

@app.post("/api/auth/signup")
@limiter.limit(RATE_LIMITS["signup"])
async def signup(request: Request, form: SignupRequest):
    pass

@app.post("/api/auth/login")
@limiter.limit(RATE_LIMITS["login"])
async def login(request: Request, form: LoginRequest):
    pass

@app.post("/api/videos/generate")
@limiter.limit(RATE_LIMITS["video_generation"])
async def generate_video(request: Request, form: VideoGenerationRequest, user_id: str = Depends(get_current_user)):
    pass

# 브루트포스 공격 방어
class BruteForceProtection:
    """로그인 실패 횟수 추적"""
    
    MAX_ATTEMPTS = 5
    LOCKOUT_DURATION = 900  # 15분
    
    async def check_attempt(self, email: str) -> bool:
        """로그인 시도 가능 여부 확인"""
        attempts = await redis_client.get(f"login_attempts:{email}")
        if attempts and int(attempts) >= self.MAX_ATTEMPTS:
            raise HTTPException(
                status_code=429,
                detail="Too many login attempts. Please try again later."
            )
        return True
    
    async def record_failure(self, email: str):
        """실패 기록"""
        key = f"login_attempts:{email}"
        attempts = await redis_client.incr(key)
        if attempts == 1:
            await redis_client.expire(key, self.LOCKOUT_DURATION)
    
    async def record_success(self, email: str):
        """성공 기록"""
        await redis_client.delete(f"login_attempts:{email}")

brute_force_protection = BruteForceProtection()

@app.post("/api/auth/login")
async def login(form: LoginRequest):
    # 시도 가능 여부 확인
    await brute_force_protection.check_attempt(form.email)
    
    # 사용자 확인
    user = await db.get_user_by_email(form.email)
    if not user or not PasswordPolicy.verify_password(form.password, user.password):
        await brute_force_protection.record_failure(form.email)
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # 성공
    await brute_force_protection.record_success(form.email)
    
    access_token = create_access_token(user.id, user.role)
    refresh_token = create_refresh_token(user.id, user.role)
    
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }
```

### 3.6 DDoS 방어 전략

```python
# 1. 네트워크 레벨: Cloudflare, AWS Shield 등
# 2. 애플리케이션 레벨: Rate Limiting (위 참조)
# 3. 모니터링: 비정상 트래픽 감지

from fastapi import Header

class DDoSDetection:
    """비정상 트래픽 감지"""
    
    THRESHOLD_PER_IP = 1000  # 분당 IP당 요청 수
    
    async def check_traffic(self, client_ip: str) -> bool:
        """트래픽 패턴 확인"""
        key = f"traffic:{client_ip}"
        count = await redis_client.incr(key)
        
        if count == 1:
            await redis_client.expire(key, 60)
        
        if count > self.THRESHOLD_PER_IP:
            logger.warning(f"Potential DDoS from {client_ip}")
            raise HTTPException(status_code=429, detail="Too many requests")
        
        return True

ddos_detection = DDoSDetection()

@app.middleware("http")
async def ddos_middleware(request: Request, call_next):
    client_ip = request.client.host
    await ddos_detection.check_traffic(client_ip)
    return await call_next(request)
```

---

## 4. 외부 API 보안 (External API Security)

### 4.1 API 키 관리

```python
import os
from typing import Dict

class APIKeyManager:
    """외부 API 키 관리"""
    
    def __init__(self):
        # 환경변수에서 로드
        self.keys: Dict[str, str] = {
            "google_veo": os.getenv("GOOGLE_VEO_API_KEY"),
            "openai_sora": os.getenv("OPENAI_API_KEY"),
            "payment_provider": os.getenv("PAYMENT_API_KEY"),
        }
        
        # 검증
        for key, value in self.keys.items():
            if not value:
                raise ValueError(f"Missing API key: {key}")
    
    def get_key(self, service: str) -> str:
        """서비스별 API 키 조회"""
        if service not in self.keys:
            raise ValueError(f"Unknown service: {service}")
        return self.keys[service]

api_key_manager = APIKeyManager()

# 절대 금지
# ❌ api_key = "sk-1234567890abcdef"  # 하드코딩
# ❌ config = {"api_key": "sk-..."}   # 설정 파일에 저장

# ✅ 권장
# 1. 환경변수 사용
# 2. .env 파일 (깃 무시)
# 3. 비밀 관리 서비스 (AWS Secrets Manager, HashiCorp Vault)
```

#### .env 파일 보안
```bash
# .env (절대 깃에 커밋하지 않기)
GOOGLE_VEO_API_KEY=sk-1234567890abcdef
OPENAI_API_KEY=sk-9876543210fedcba
PAYMENT_API_KEY=pk_live_1234567890abcdef
DATABASE_URL=postgresql://user:password@localhost/veo
JWT_SECRET_KEY=super_secret_key_change_in_production

# .gitignore에 추가
*.env
.env.local
.env.*.local
```

### 4.2 외부 API 호출 보안

```python
import aiohttp
import asyncio
from typing import Any, Dict

class ExternalAPIClient:
    """외부 API 호출 안전한 래퍼"""
    
    def __init__(self, timeout: int = 30, retries: int = 3):
        self.timeout = timeout
        self.retries = retries
        self.session: aiohttp.ClientSession = None
    
    async def init(self):
        """세션 초기화"""
        self.session = aiohttp.ClientSession()
    
    async def close(self):
        """세션 종료"""
        if self.session:
            await self.session.close()
    
    async def call_google_veo(self, prompt: str, duration: int) -> Dict[str, Any]:
        """Google Veo API 호출"""
        api_key = api_key_manager.get_key("google_veo")
        
        url = "https://api.google.com/veo/v1/generate"
        headers = {"Authorization": f"Bearer {api_key}"}
        payload = {"prompt": prompt, "duration": duration}
        
        return await self._retry_request("POST", url, headers, payload)
    
    async def call_openai_sora(self, prompt: str, duration: int) -> Dict[str, Any]:
        """OpenAI Sora API 호출"""
        api_key = api_key_manager.get_key("openai_sora")
        
        url = "https://api.openai.com/v1/videos/generate"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        payload = {"prompt": prompt, "duration": duration}
        
        return await self._retry_request("POST", url, headers, payload)
    
    async def _retry_request(self, method: str, url: str, headers: Dict, payload: Dict) -> Dict[str, Any]:
        """재시도 로직이 있는 API 호출"""
        for attempt in range(self.retries):
            try:
                async with self.session.request(
                    method,
                    url,
                    json=payload,
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=self.timeout)
                ) as response:
                    if response.status == 200:
                        return await response.json()
                    elif response.status in [429, 503]:
                        # Rate limiting 또는 서버 오류 시 재시도
                        wait_time = (2 ** attempt)  # 지수 백오프
                        await asyncio.sleep(wait_time)
                        continue
                    else:
                        error_data = await response.json()
                        logger.error(f"API error: {response.status} - {error_data}")
                        raise HTTPException(
                            status_code=500,
                            detail="External API error"
                        )
            except asyncio.TimeoutError:
                if attempt < self.retries - 1:
                    await asyncio.sleep(2 ** attempt)
                    continue
                raise HTTPException(status_code=504, detail="API timeout")
        
        raise HTTPException(status_code=503, detail="API unavailable")

api_client = ExternalAPIClient()

@app.on_event("startup")
async def startup():
    await api_client.init()

@app.on_event("shutdown")
async def shutdown():
    await api_client.close()
```

### 4.3 결제 정보 보안 (PCI DSS)

```python
class PaymentService:
    """
    결제 정보 보안 처리
    
    원칙:
    1. 직접 처리 금지: 신용카드 정보를 서버에 저장하지 않음
    2. 토큰화: 결제 서비스에서 받은 토큰만 저장
    3. 암호화: 토큰도 암호화하여 저장
    4. 감시: 결제 관련 모든 활동 로깅
    """
    
    def __init__(self, payment_provider: str = "stripe"):
        """결제 서비스 초기화 (Stripe, PayPal 등)"""
        self.provider = payment_provider
        self.api_key = api_key_manager.get_key("payment_provider")
    
    async def create_payment_intent(self, user_id: str, amount: float) -> str:
        """결제 의도 생성"""
        # Stripe 또는 PayPal API 호출
        # 직접 신용카드 정보를 받지 않음
        # 클라이언트가 결제 서비스로 직접 결제 정보 전송
        
        payment_intent = await self._call_payment_api(
            endpoint="/payment_intents",
            method="POST",
            data={"amount": amount, "currency": "usd"}
        )
        
        # 의도 ID만 저장
        await db.create_payment_record(
            user_id=user_id,
            amount=amount,
            payment_intent_id=payment_intent["id"],
            status="pending"
        )
        
        return payment_intent["client_secret"]
    
    async def confirm_payment(self, payment_intent_id: str, token: str) -> bool:
        """결제 확인"""
        # 토큰 검증
        result = await self._call_payment_api(
            endpoint=f"/payment_intents/{payment_intent_id}/confirm",
            method="POST",
            data={"payment_method_token": token}
        )
        
        if result["status"] == "succeeded":
            # 결제 기록 업데이트
            await db.update_payment_record(
                payment_intent_id=payment_intent_id,
                status="completed",
                completed_at=datetime.now()
            )
            
            # 크레딧 충전
            payment_record = await db.get_payment_record(payment_intent_id)
            await db.add_credit(
                user_id=payment_record.user_id,
                amount=payment_record.amount * 100  # $1 = 100 credits
            )
            
            # 감사 로그
            await log_audit(
                user_id=payment_record.user_id,
                action="credit_purchase",
                amount=payment_record.amount,
                status="success"
            )
            
            return True
        
        await log_audit(
            user_id=payment_record.user_id,
            action="credit_purchase",
            amount=payment_record.amount,
            status="failed",
            reason=result.get("error")
        )
        
        return False
    
    async def _call_payment_api(self, endpoint: str, method: str, data: Dict) -> Dict:
        """결제 API 호출 (재시도 로직)"""
        # ExternalAPIClient 참조
        pass

payment_service = PaymentService()

# 프론트엔드에서 결제 플로우
# 1. 서버에서 create_payment_intent 호출 → client_secret 받음
# 2. 클라이언트가 결제 서비스(Stripe.js)로 직접 결제 정보 전송
# 3. 결제 서비스에서 토큰 받음
# 4. 클라이언트가 토큰을 서버에 전송
# 5. 서버가 confirm_payment 호출

# 서버는 신용카드 정보를 직접 처리하지 않음!
```

---

## 5. Admin 사이트 보안 (Admin Security)

### 5.1 관리자 인증 강화

```python
from datetime import datetime, timedelta
import secrets

class AdminAuthentication:
    """관리자 인증 강화"""
    
    # 일반 사용자와는 다른 정책
    ADMIN_LOGIN_TIMEOUT = 300  # 5분 (일반: 15분)
    ADMIN_SESSION_TIMEOUT = 1800  # 30분 (일반: 8시간)
    REQUIRE_2FA = True
    MAX_DEVICES = 3
    
    async def admin_login(self, email: str, password: str) -> Dict[str, str]:
        """관리자 로그인"""
        # 1. 일반 로그인 (비밀번호 검증)
        user = await db.get_user_by_email(email)
        if not user or user.role != "admin":
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        if not PasswordPolicy.verify_password(password, user.password):
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        # 2. 2FA 활성화 확인
        if self.REQUIRE_2FA and not user.two_factor_enabled:
            raise HTTPException(status_code=403, detail="2FA required for admin")
        
        # 3. 2FA 코드 전송
        otp_code = secrets.randbelow(1000000)  # 6자리
        await db.save_otp(user.id, otp_code, expiry=300)
        
        # 이메일 또는 SMS로 OTP 전송
        await send_otp(user.email, otp_code)
        
        return {
            "status": "otp_required",
            "message": "OTP code sent to registered email"
        }
    
    async def verify_admin_otp(self, email: str, otp_code: str) -> Dict[str, str]:
        """2FA OTP 검증"""
        user = await db.get_user_by_email(email)
        
        # OTP 검증
        stored_otp = await db.get_otp(user.id)
        if not stored_otp or stored_otp.code != otp_code:
            raise HTTPException(status_code=401, detail="Invalid OTP")
        
        if stored_otp.expired:
            raise HTTPException(status_code=401, detail="OTP expired")
        
        # 토큰 발급
        access_token = create_access_token(
            user_id=user.id,
            role="admin",
            expires_in=self.ADMIN_LOGIN_TIMEOUT
        )
        
        refresh_token = create_refresh_token(
            user_id=user.id,
            role="admin",
            expires_in=self.ADMIN_SESSION_TIMEOUT
        )
        
        # OTP 소비
        await db.delete_otp(user.id)
        
        # 로그인 기록
        await log_audit(
            user_id=user.id,
            action="admin_login",
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status="success"
        )
        
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer"
        }

@app.post("/api/admin/login")
async def admin_login(form: LoginRequest):
    return await AdminAuthentication().admin_login(form.email, form.password)

@app.post("/api/admin/login/verify-otp")
async def verify_otp(email: str, otp_code: str):
    return await AdminAuthentication().verify_admin_otp(email, otp_code)
```

### 5.2 Admin 전용 엔드포인트 보호

```python
from functools import wraps

def admin_only(func):
    """관리자 전용 데코레이터"""
    @wraps(func)
    async def wrapper(*args, user: User = Depends(get_current_user), **kwargs):
        if user.role != "admin":
            raise HTTPException(status_code=403, detail="Admin access required")
        return await func(*args, user=user, **kwargs)
    return wrapper

# 사용 예시
@app.get("/api/admin/users")
@admin_only
async def list_users(user: User = Depends(get_current_user)):
    """모든 사용자 조회 (관리자만)"""
    return await db.get_all_users()

@app.post("/api/admin/users/{user_id}/ban")
@admin_only
async def ban_user(user_id: str, reason: str, admin: User = Depends(get_current_user)):
    """사용자 밴 (관리자만)"""
    await db.update_user(user_id, is_banned=True, ban_reason=reason)
    
    await log_audit(
        user_id=admin.id,
        action="user_ban",
        target_user_id=user_id,
        reason=reason,
        status="success"
    )
    
    return {"status": "ok", "message": f"User {user_id} banned"}

@app.post("/api/admin/credits/adjust")
@admin_only
async def adjust_credits(user_id: str, amount: float, reason: str, admin: User = Depends(get_current_user)):
    """크레딧 조정 (관리자만)"""
    # 크레딧 조정
    await db.adjust_credit(user_id, amount)
    
    # 감사 로그
    await log_audit(
        user_id=admin.id,
        action="credit_adjustment",
        target_user_id=user_id,
        amount=amount,
        reason=reason
    )
    
    return {"status": "ok"}

@app.get("/api/admin/audit-logs")
@admin_only
async def get_audit_logs(
    admin: User = Depends(get_current_user),
    limit: int = 100,
    offset: int = 0,
    action_filter: str = None
):
    """감사 로그 조회 (관리자만)"""
    logs = await db.get_audit_logs(
        limit=limit,
        offset=offset,
        action=action_filter
    )
    return logs
```

### 5.3 감사 로깅 (Audit Logging)

```python
from enum import Enum
from datetime import datetime

class AuditAction(str, Enum):
    """감사 로그 액션"""
    # 인증
    USER_SIGNUP = "user_signup"
    USER_LOGIN = "user_login"
    ADMIN_LOGIN = "admin_login"
    PASSWORD_CHANGE = "password_change"
    
    # 크레딧
    CREDIT_PURCHASE = "credit_purchase"
    CREDIT_ADJUSTMENT = "credit_adjustment"
    CREDIT_REFUND = "credit_refund"
    
    # 비디오 생성
    VIDEO_GENERATE = "video_generate"
    VIDEO_DELETE = "video_delete"
    
    # 사용자 관리
    USER_BAN = "user_ban"
    USER_UNBAN = "user_unban"
    USER_DELETE = "user_delete"
    
    # 관리자 작업
    ADMIN_CONFIG_CHANGE = "admin_config_change"
    ADMIN_API_KEY_ROTATION = "admin_api_key_rotation"

class AuditLog(BaseModel):
    """감사 로그 모델"""
    id: str
    timestamp: datetime
    action: AuditAction
    user_id: str
    target_user_id: str = None
    resource_type: str = None
    resource_id: str = None
    details: Dict[str, Any] = None
    ip_address: str
    user_agent: str
    status: str  # "success" | "failure"
    error_message: str = None

async def log_audit(
    action: AuditAction,
    user_id: str,
    ip_address: str = None,
    user_agent: str = None,
    target_user_id: str = None,
    resource_type: str = None,
    resource_id: str = None,
    details: Dict = None,
    status: str = "success",
    error_message: str = None,
    request: Request = None
):
    """감사 로그 기록"""
    if not ip_address and request:
        ip_address = request.client.host
    
    if not user_agent and request:
        user_agent = request.headers.get("user-agent")
    
    audit_log = AuditLog(
        id=str(uuid.uuid4()),
        timestamp=datetime.utcnow(),
        action=action,
        user_id=user_id,
        target_user_id=target_user_id,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details,
        ip_address=ip_address,
        user_agent=user_agent,
        status=status,
        error_message=error_message
    )
    
    # 데이터베이스에 저장
    await db.create_audit_log(audit_log)
    
    # 중요한 작업은 즉시 알림
    if action in [AuditAction.ADMIN_LOGIN, AuditAction.USER_BAN, AuditAction.ADMIN_CONFIG_CHANGE]:
        await send_admin_alert(audit_log)
    
    logger.info(
        f"Audit: {action} by {user_id} - Status: {status}",
        extra={
            "action": action,
            "user_id": user_id,
            "status": status
        }
    )
```

### 5.4 Admin 세션 모니터링

```python
class AdminSessionMonitor:
    """관리자 세션 모니터링"""
    
    async def track_admin_session(self, user_id: str, ip_address: str, user_agent: str):
        """관리자 세션 추적"""
        session_id = str(uuid.uuid4())
        
        # 세션 정보 저장
        await db.create_admin_session(
            session_id=session_id,
            user_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            started_at=datetime.utcnow()
        )
        
        return session_id
    
    async def check_suspicious_activity(self, user_id: str, action: AuditAction):
        """의심 활동 감지"""
        # 1. 동일 IP에서 동시 로그인 확인
        sessions = await db.get_admin_sessions(user_id)
        if len(sessions) > 3:
            logger.warning(f"Multiple sessions for admin {user_id}")
        
        # 2. 비정상적 시간대 접근
        current_hour = datetime.utcnow().hour
        if current_hour < 6 or current_hour > 22:  # 새벽 6시-밤 10시 외
            logger.warning(f"Off-hours access by admin {user_id} at {current_hour}:00")
        
        # 3. 의심 액션 (대량 사용자 삭제 등)
        if action == AuditAction.USER_DELETE:
            delete_count = await db.count_recent_deletes(user_id, hours=1)
            if delete_count > 10:
                await db.alert_admin_suspicious_activity(user_id, f"Multiple user deletions: {delete_count}")
```

---

## 6. 로깅 & 모니터링 (Logging & Monitoring)

### 6.1 보안 이벤트 로깅

```python
import logging
import json
from pythonjsonlogger import jsonlogger

# JSON 형식 로깅 (elk 스택과 호환)
logger = logging.getLogger(__name__)
handler = logging.StreamHandler()
formatter = jsonlogger.JsonFormatter()
handler.setFormatter(formatter)
logger.addHandler(handler)
logger.setLevel(logging.INFO)

class SecurityLogger:
    """보안 이벤트 로깅"""
    
    @staticmethod
    def log_authentication(user_id: str, success: bool, reason: str = None):
        """인증 이벤트"""
        logger.info(json.dumps({
            "event_type": "authentication",
            "user_id": user_id,
            "success": success,
            "reason": reason,
            "timestamp": datetime.utcnow().isoformat()
        }))
    
    @staticmethod
    def log_authorization_failure(user_id: str, resource: str, required_role: str):
        """권한 거부 이벤트"""
        logger.warning(json.dumps({
            "event_type": "authorization_failure",
            "user_id": user_id,
            "resource": resource,
            "required_role": required_role,
            "timestamp": datetime.utcnow().isoformat()
        }))
    
    @staticmethod
    def log_sensitive_data_access(user_id: str, data_type: str, resource_id: str):
        """민감 데이터 접근"""
        logger.info(json.dumps({
            "event_type": "sensitive_data_access",
            "user_id": user_id,
            "data_type": data_type,
            "resource_id": resource_id,
            "timestamp": datetime.utcnow().isoformat()
        }))
    
    @staticmethod
    def log_api_key_rotation(admin_id: str, service: str):
        """API 키 교체"""
        logger.info(json.dumps({
            "event_type": "api_key_rotation",
            "admin_id": admin_id,
            "service": service,
            "timestamp": datetime.utcnow().isoformat()
        }))
    
    @staticmethod
    def log_config_change(admin_id: str, config_key: str, old_value: str, new_value: str):
        """설정 변경"""
        logger.info(json.dumps({
            "event_type": "config_change",
            "admin_id": admin_id,
            "config_key": config_key,
            "old_value": old_value,
            "new_value": new_value,
            "timestamp": datetime.utcnow().isoformat()
        }))

security_logger = SecurityLogger()
```

### 6.2 의심 활동 탐지

```python
class ThreatDetection:
    """의심 활동 탐지"""
    
    # 탐지 규칙
    RULES = {
        "multiple_failed_logins": {
            "threshold": 5,
            "window": 3600,  # 1시간
            "action": "alert"
        },
        "rapid_api_calls": {
            "threshold": 100,
            "window": 60,  # 1분
            "action": "rate_limit"
        },
        "bulk_credit_adjustment": {
            "threshold": 10000,
            "window": 3600,
            "action": "alert"
        },
        "off_hours_admin_access": {
            "hours": [22, 23, 0, 1, 2, 3, 4, 5],  # 밤 10시-아침 6시
            "action": "alert"
        }
    }
    
    async def detect_threats(self, event_type: str, user_id: str, details: Dict):
        """위협 탐지"""
        if event_type == "failed_login":
            await self._check_multiple_failed_logins(user_id)
        
        elif event_type == "api_call":
            await self._check_rapid_api_calls(user_id)
        
        elif event_type == "credit_adjustment":
            await self._check_bulk_adjustment(details.get("amount"))
        
        elif event_type == "admin_action":
            await self._check_off_hours_access()
    
    async def _check_multiple_failed_logins(self, user_id: str):
        """반복 로그인 실패 감지"""
        rule = self.RULES["multiple_failed_logins"]
        count = await db.count_failed_logins(user_id, window=rule["window"])
        
        if count >= rule["threshold"]:
            logger.warning(f"Multiple failed logins for {user_id}")
            # 계정 잠금 또는 알림
    
    async def _check_rapid_api_calls(self, user_id: str):
        """빠른 API 호출 감지"""
        rule = self.RULES["rapid_api_calls"]
        count = await db.count_api_calls(user_id, window=rule["window"])
        
        if count > rule["threshold"]:
            logger.warning(f"Rapid API calls from {user_id}")
            # Rate limit 적용
    
    async def _check_bulk_adjustment(self, amount: float):
        """대량 크레딧 조정 감지"""
        rule = self.RULES["bulk_credit_adjustment"]
        if amount > rule["threshold"]:
            logger.warning(f"Bulk credit adjustment: ${amount}")
            # 관리자에게 알림

threat_detection = ThreatDetection()
```

### 6.3 에러 로깅 (PII 제외)

```python
from fastapi.exception_handlers import http_exception_handler

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """일반 예외 처리"""
    error_id = str(uuid.uuid4())
    
    # 상세 로그 (서버 내부만, PII 제외)
    logger.error(json.dumps({
        "error_id": error_id,
        "error_type": type(exc).__name__,
        "error_message": str(exc),
        "path": request.url.path,
        "method": request.method,
        "timestamp": datetime.utcnow().isoformat()
    }))
    
    # 사용자에게는 최소 정보만 반환 (스택 트레이스 숨김)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "error_id": error_id,
            "message": "Please contact support with this error ID"
        }
    )

@app.exception_handler(HTTPException)
async def http_exception_handler_override(request: Request, exc: HTTPException):
    """HTTP 예외 처리"""
    # 400-499: 클라이언트 오류
    # 500-599: 서버 오류
    
    logger.warning(json.dumps({
        "error_type": "http_exception",
        "status_code": exc.status_code,
        "detail": exc.detail,
        "path": request.url.path,
        "timestamp": datetime.utcnow().isoformat()
    }))
    
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.detail}
    )
```

---

## 7. OWASP Top 10 대응 방안

### 7.1 A01: Injection 공격 방지

| 공격 유형 | 방지 방법 | 구현 예시 |
|-----------|---------|---------|
| SQL Injection | 파라미터화 쿼리 | `SELECT * FROM users WHERE id = $1` |
| Command Injection | 인자 리스트 사용 | `subprocess.run(['ls', '-l', '/tmp'])` |
| Code Injection | eval 금지 | 사용자 입력으로 코드 실행 X |

```python
# ❌ SQL Injection 위험
query = f"SELECT * FROM users WHERE email = '{email}'"

# ✅ 안전한 파라미터화
query = "SELECT * FROM users WHERE email = $1"
result = await db.fetchrow(query, email)

# Command Injection 방지
import subprocess
# ❌ 위험
os.system(f"rm {filename}")
# ✅ 안전
subprocess.run(['rm', filename])
```

### 7.2 A02: Broken Authentication 방지

| 항목 | 구현 방안 |
|------|---------|
| 약한 비밀번호 | 정책 검증 (12자, 대소문자, 숫자, 특수문자) |
| 세션 관리 | JWT, 짧은 만료 시간, HttpOnly 쿠키 |
| 비밀번호 저장 | bcrypt (rounds=12) 해싱 |
| 비밀번호 복구 | 일회성 토큰, 시간 제한 |
| 2FA | Admin 필수, 일반 사용자 선택 |

### 7.3 A03: Sensitive Data Exposure 방지

```python
# 1. 저장 시 암호화
encrypted_api_key = encryption_service.encrypt(api_key)

# 2. 전송 시 HTTPS/TLS
app.add_middleware(HTTPSRedirectMiddleware)

# 3. 민감 데이터 로그 제외
logger.addFilter(PIIFilter())

# 4. 화면에 표시 제한
@app.get("/api/me")
async def get_current_user_profile(user_id: str = Depends(get_current_user)):
    user = await db.get_user(user_id)
    return {
        "id": user.id,
        "email": user.email,
        "username": user.username,
        # "password": user.password  # 절대 금지
        # "api_key": user.api_key    # 절대 금지
    }
```

### 7.4 A04: XML External Entities (XXE) 방지

```python
# XML 파싱 시 외부 엔티티 비활성화
import xml.etree.ElementTree as ET

# ❌ XXE 취약점
root = ET.fromstring(xml_string)

# ✅ 안전한 파싱
parser = ET.XMLParser(resolve_entities=False)
root = ET.fromstring(xml_string, parser=parser)

# 또는 defusedxml 라이브러리 사용
from defusedxml import ElementTree as defused_ET
root = defused_ET.fromstring(xml_string)
```

### 7.5 A05: Broken Access Control 방지

```python
# 1. 권한 검증 (모든 Admin 엔드포인트)
@app.get("/api/admin/users")
async def list_users(admin: User = Depends(get_admin_user)):
    return await db.get_all_users()

# 2. 리소스 소유권 검증
@app.delete("/api/videos/{video_id}")
async def delete_video(video_id: str, user_id: str = Depends(get_current_user)):
    video = await db.get_video(video_id)
    
    # 소유권 확인
    if video.user_id != user_id:
        raise HTTPException(status_code=403, detail="Forbidden")
    
    await db.delete_video(video_id)

# 3. 최소 권한 원칙
# Admin만 필요한 정보에 대해서는 일반 사용자 접근 금지
```

### 7.6 A06: Security Misconfiguration 방지

```python
# 1. 디버그 모드 비활성화 (프로덕션)
from fastapi import FastAPI

app = FastAPI(
    title="Veo API",
    version="1.0.0",
    docs_url=None if ENV == "production" else "/docs",
    redoc_url=None if ENV == "production" else "/redoc",
    openapi_url=None if ENV == "production" else "/openapi.json"
)

# 2. 불필요한 HTTP 메서드 비활성화
# CORS, 헤더 등 명시적 설정

# 3. 기본 자격증명 제거
# 기본 username/password 사용 금지

# 4. 보안 헤더 설정
from fastapi.middleware import Middleware
from fastapi.middleware.base import BaseHTTPMiddleware

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Content-Security-Policy"] = "default-src 'self'"
        return response

app.add_middleware(SecurityHeadersMiddleware)
```

### 7.7 A07: XSS (Cross-Site Scripting) 방지

```python
# 1. 입력 검증 (HTML 태그 제거)
@validator('prompt')
def validate_prompt(cls, v):
    if re.search(r'<[^>]*>', v):
        raise ValueError('HTML tags not allowed')
    return v

# 2. 출력 인코딩
from html import escape

@app.get("/api/videos/{video_id}")
async def get_video(video_id: str):
    video = await db.get_video(video_id)
    # 제목에 HTML 엔티티 인코딩
    return {
        "id": video.id,
        "title": escape(video.title),
        "prompt": escape(video.prompt)
    }

# 3. CSP (Content Security Policy) 헤더
response.headers["Content-Security-Policy"] = (
    "default-src 'self'; "
    "script-src 'self' 'unsafe-inline'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: https:; "
    "font-src 'self'; "
    "connect-src 'self' https://api.example.com"
)

# 4. HttpOnly 쿠키
response.set_cookie(
    "access_token",
    access_token,
    httponly=True,
    secure=True,
    samesite="Strict"
)
```

### 7.8 A08: Insecure Deserialization 방지

```python
# 1. pickle 사용 금지 (보안 위험)
# ❌ 위험
data = pickle.loads(user_input)

# ✅ 안전
data = json.loads(user_input)  # 구조 검증

# 2. Pydantic으로 구조 검증
from pydantic import BaseModel

class VideoRequest(BaseModel):
    prompt: str
    duration: int
    model: str

# 3. JSON 스키마 검증
@app.post("/api/videos/generate")
async def generate_video(request: VideoRequest):
    # Pydantic이 자동으로 검증
    return await process_video(request)
```

### 7.9 A09: Using Components with Known Vulnerabilities 방지

```bash
# 1. 의존성 정기적 검사
pip install pip-audit
pip-audit

# 2. 보안 업데이트 확인
pip list --outdated

# 3. 의존성 고정
# requirements.txt에 버전 명시
cryptography==42.0.0
fastapi==0.104.0
pydantic==2.5.0
sqlalchemy==2.0.0

# 4. CI/CD에서 자동 검사
# GitHub Actions, GitLab CI 등
```

### 7.10 A10: Insufficient Logging & Monitoring 방지

```python
# 1. 모든 보안 이벤트 로깅
security_logger.log_authentication(user_id, success)
security_logger.log_authorization_failure(user_id, resource, role)
security_logger.log_api_key_rotation(admin_id, service)

# 2. 알림 설정
async def send_admin_alert(event: AuditLog):
    """중요 보안 이벤트 알림"""
    if event.action in [
        AuditAction.ADMIN_LOGIN,
        AuditAction.USER_BAN,
        AuditAction.ADMIN_CONFIG_CHANGE
    ]:
        await send_email_alert(f"Security Event: {event.action}")

# 3. 모니터링 대시보드
# Prometheus, Grafana 등으로 실시간 모니터링
```

---

## 8. 보안 체크리스트

### 8.1 개발 단계

- [ ] JWT 토큰 정책 구현 (15분 만료, RefreshToken 7일)
- [ ] bcrypt로 비밀번호 해싱 (rounds=12)
- [ ] 비밀번호 정책 검증 (12자, 대소문자, 숫자, 특수문자)
- [ ] RBAC 권한 검증 (Admin vs User)
- [ ] 모든 DB 쿼리 파라미터화
- [ ] 입력 검증 (Pydantic 모델)
- [ ] 출력 인코딩 (escape)
- [ ] HTTPS/TLS 1.3 설정
- [ ] CORS 정책 명시
- [ ] CSRF 토큰 구현
- [ ] Rate Limiting 적용
- [ ] API 키 환경변수 관리
- [ ] 결제 정보 외부 서비스 위임
- [ ] PII 로깅 필터
- [ ] 보안 헤더 설정 (CSP, HSTS, X-Frame-Options)

### 8.2 배포 단계

- [ ] 환경 변수 설정 (.env 파일)
- [ ] 데이터베이스 백업 설정
- [ ] 모니터링 및 알림 설정
- [ ] 로그 수집 (ELK 스택 또는 CloudWatch)
- [ ] WAF (Web Application Firewall) 설정
- [ ] SSL/TLS 인증서 설치
- [ ] 방화벽 규칙 설정
- [ ] VPC 격리 (프라이빗 서브넷)
- [ ] 감시 카메라 설정 (감사 로그)

### 8.3 운영 단계

- [ ] 주간 보안 이벤트 검토
- [ ] 월간 의존성 업데이트 확인
- [ ] 분기별 침투 테스트
- [ ] 반기별 보안 감사
- [ ] 연간 OWASP Top 10 재검토
- [ ] API 키 정기 교체 (90일)
- [ ] 비밀번호 정책 업데이트
- [ ] 2FA 정책 강화

---

## 9. 향후 보안 감시 계획

### 9.1 자동화된 보안 검사

```bash
# CI/CD 파이프라인 (GitHub Actions)
name: Security Checks

on: [push, pull_request]

jobs:
  security:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      
      # 1. 의존성 검사
      - name: Run pip audit
        run: pip install pip-audit && pip-audit
      
      # 2. 정적 분석
      - name: Run bandit
        run: pip install bandit && bandit -r . -f json -o bandit-report.json || true
      
      # 3. 시크릿 스캔
      - name: Run gitleaks
        run: |
          wget https://github.com/gitleaks/gitleaks/releases/download/v8.18.0/gitleaks-linux-x64
          chmod +x gitleaks-linux-x64
          ./gitleaks-linux-x64 detect --source . --verbose
      
      # 4. SAST
      - name: Run semgrep
        run: |
          pip install semgrep
          semgrep --config p/security-audit --json
      
      # 5. 결과 업로드
      - name: Upload security reports
        uses: actions/upload-artifact@v2
        with:
          name: security-reports
          path: |
            bandit-report.json
            semgrep-report.json
```

### 9.2 정기 보안 감사 일정

| 주기 | 항목 | 책임자 |
|------|------|--------|
| 주간 | 보안 이벤트 로그 검토 | 관리자 |
| 월간 | 의존성 업데이트 확인 | DevOps |
| 분기별 | 침투 테스트 (Penetration Testing) | 보안 팀 |
| 반기별 | 보안 감사 (Security Audit) | 외부 전문가 |
| 연간 | 아키텍처 보안 검토 | 보안 아키텍트 |

### 9.3 보안 인시던트 대응 절차

```python
class IncidentResponse:
    """보안 인시던트 대응"""
    
    SEVERITY_LEVELS = {
        "critical": "즉시 대응 (1시간)",
        "high": "긴급 대응 (4시간)",
        "medium": "일일 대응 (24시간)",
        "low": "정기 대응 (7일)"
    }
    
    async def handle_incident(self, incident_type: str, severity: str, details: Dict):
        """
        인시던트 대응 프로세스
        
        1. 탐지 (Detection)
        2. 분석 (Analysis)
        3. 대응 (Response)
        4. 복구 (Recovery)
        5. 사후분석 (Post-mortem)
        """
        
        # 1. 즉시 로깅
        incident_id = await db.create_incident(
            incident_type=incident_type,
            severity=severity,
            details=details,
            status="open"
        )
        
        # 2. 관련자에게 알림
        await notify_incident(incident_id, severity)
        
        # 3. 보안 팀 활성화
        if severity in ["critical", "high"]:
            await activate_incident_response_team(incident_id)
        
        # 4. 대응 절차 시작
        response_procedures = {
            "sql_injection_attempt": self.handle_sql_injection,
            "brute_force_attack": self.handle_brute_force,
            "data_breach": self.handle_data_breach,
            "account_compromise": self.handle_account_compromise,
        }
        
        handler = response_procedures.get(incident_type)
        if handler:
            await handler(incident_id, details)
    
    async def handle_sql_injection(self, incident_id: str, details: Dict):
        """SQL Injection 공격 대응"""
        # 1. 영향받은 쿼리 식별
        # 2. 악성 데이터 정리
        # 3. 데이터베이스 감사
        # 4. 패치 적용
        pass
    
    async def handle_brute_force(self, incident_id: str, details: Dict):
        """Brute Force 공격 대응"""
        # 1. 공격 IP 차단
        # 2. 영향받은 계정 감지
        # 3. 패스워드 리셋 요청
        # 4. WAF 규칙 업데이트
        pass
    
    async def handle_data_breach(self, incident_id: str, details: Dict):
        """데이터 유출 대응"""
        # 1. 즉시 접근 차단
        # 2. 영향받은 데이터 범위 파악
        # 3. 영향받은 사용자 확인
        # 4. 사용자 통지
        # 5. 규제 기관에 보고 (GDPR, CCPA)
        pass
```

---

## 10. 보안 교육 및 정책

### 10.1 개발자 보안 교육

```markdown
## 필수 학습 주제

1. **OWASP Top 10 이해**
   - 각 취약점의 원인과 영향
   - 실제 사례 학습
   - 방지 코드 패턴

2. **Secure Coding Practices**
   - 입력 검증 및 출력 인코딩
   - 권한 검증
   - 암호화 기초
   - 에러 처리

3. **데이터 보호**
   - PII 식별 및 보호
   - 암호화 적용
   - 접근 제어

4. **보안 배포**
   - 환경 설정
   - 보안 헤더
   - TLS/SSL 설정

5. **인시던트 대응**
   - 보안 이벤트 인식
   - 보고 절차
   - 대응 프로세스
```

### 10.2 보안 정책

```markdown
## 암호 정책 (Password Policy)

- 최소 12자
- 대문자, 소문자, 숫자, 특수문자 포함
- 분기별 변경 권장
- 이전 5개 비밀번호와 다름

## API 키 정책 (API Key Policy)

- 환경변수에만 저장
- 90일마다 교체
- 권한별 제한된 키 사용
- 키 삭제 시 감사 로깅

## 접근 제어 정책 (Access Control Policy)

- 최소 권한 원칙
- 역할별 명확한 권한 정의
- 주기적 권한 검토 (분기별)
- Admin 작업 감사 로깅

## 데이터 보존 정책 (Data Retention Policy)

- 로그: 90일
- 감사 로그: 1년
- 사용자 데이터: 계정 삭제 후 30일
- 결제 기록: 법적 요구사항 (7년)
```

---

## 11. 참고 자료 및 도구

### 11.1 보안 라이브러리

```python
# requirements.txt
bcrypt==4.1.0           # 비밀번호 해싱
cryptography==42.0.0    # 암호화
python-jose==3.3.0      # JWT
sqlalchemy==2.0.0       # ORM (SQL Injection 방지)
pydantic==2.5.0         # 입력 검증
fastapi==0.104.0        # 프레임워크
slowapi==0.1.9          # Rate Limiting
python-dotenv==1.0.0    # 환경변수 관리
defusedxml==0.0.1       # XXE 방지
requests==2.31.0        # HTTP 클라이언트
```

### 11.2 보안 도구

| 도구 | 용도 | 설치 |
|------|------|------|
| bandit | Python 정적 분석 | `pip install bandit` |
| gitleaks | 시크릿 스캔 | GitHub Actions |
| pip-audit | 의존성 취약점 | `pip install pip-audit` |
| semgrep | SAST | GitHub Actions |
| OWASP ZAP | 웹 애플리케이션 스캔 | Docker |

### 11.3 참고 문서

- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [OWASP Secure Coding Practices](https://cheatsheetseries.owasp.org/)
- [PCI DSS](https://www.pcisecuritystandards.org/)
- [GDPR](https://gdpr-info.eu/)
- [FastAPI Security](https://fastapi.tiangolo.com/tutorial/security/)

---

## 12. 결론

본 보안 설계는 다음을 목표로 합니다:

1. **단순함**: 복잡한 보안 아키텍처보다는 명확하고 유지보수 가능한 구조
2. **실용성**: 실제 위협에 대한 방어 중심
3. **확장성**: 서비스 성장에 따른 보안 강화 가능
4. **모니터링**: 지속적인 감시와 개선

이 설계를 기반으로 개발을 진행하며, 정기적인 보안 검토를 통해 지속적으로 개선해야 합니다.

---

**버전**: 1.0  
**최종 검토**: 2025-11-26  
**다음 검토 예정**: 2025-12-26
