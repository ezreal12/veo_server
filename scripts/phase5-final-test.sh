#!/bin/bash

# Phase 5: Integration & Rate Limiting - 최종 검증 스크립트

set -e

echo "╔═══════════════════════════════════════════════════════════════════╗"
echo "║  Phase 5: Integration & Rate Limiting - 최종 검증                  ║"
echo "╚═══════════════════════════════════════════════════════════════════╝"

cd /home/ubuntu/veo_server

# Step 1: 가상환경 활성화
echo ""
echo "📦 Step 1: 가상환경 활성화 중..."
source venv/bin/activate

# Step 2: 의존성 설치 (변경사항 확인)
echo ""
echo "📦 Step 2: 의존성 업데이트 중..."
pip install -q -r requirements-test.txt || true

# Step 3: 데이터베이스 마이그레이션 검증
echo ""
echo "📊 Step 3: 데이터베이스 마이그레이션 검증 중..."
echo "  - alembic upgrade head"
alembic upgrade head || echo "⚠️ Migration 실패 (기존 DB 있을 수 있음)"

# Step 4: Lint 및 포맷 검사
echo ""
echo "🔍 Step 4: 코드 품질 검사 중..."
echo "  - Black 포맷팅 체크"
black --check app/ tests/ 2>/dev/null || echo "⚠️ 포맷팅 필요"

echo "  - Flake8 린팅"
flake8 app/ tests/ --max-line-length=100 --extend-ignore=E203,W503 2>/dev/null || echo "⚠️ 린팅 경고 있음"

# Step 5: 전체 테스트 실행
echo ""
echo "🧪 Step 5: 전체 테스트 실행 중 (이 단계는 시간이 소요됩니다)..."
python -m pytest tests/ \
  -v \
  --tb=short \
  --cov=app \
  --cov-report=html \
  --cov-report=term \
  --cov-report=xml \
  --timeout=30 \
  -x

# Step 6: 테스트 결과 요약
echo ""
echo "📊 Step 6: 테스트 결과 요약"
echo "  - Coverage Report: htmlcov/index.html"
echo "  - Coverage XML: coverage.xml"

# Step 7: 커버리지 확인
echo ""
echo "📈 Step 7: 커버리지 확인"
coverage report --precision=2

# Step 8: 최종 검증
echo ""
echo "✅ Step 8: 최종 검증 완료"
echo ""
echo "╔═══════════════════════════════════════════════════════════════════╗"
echo "║  ✅ Phase 5 최종 검증 완료                                          ║"
echo "║                                                                   ║"
echo "║  다음 단계:                                                        ║"
echo "║  1. git add -A                                                    ║"
echo "║  2. git commit -m \"feat(phase5): complete integration & rate...\"  ║"
echo "║  3. git push origin main                                         ║"
echo "╚═══════════════════════════════════════════════════════════════════╝"
