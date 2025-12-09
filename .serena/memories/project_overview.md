# Project Overview

## Project Name
veo_server - Video Generation API Server

## Purpose
RESTful API 서버로 Google Veo, OpenAI Sora 등 비디오 생성 API를 연동하여 사용자에게 비디오 생성 서비스 제공

## Key Features
- 회원가입/로그인 시스템
- 크레딧 기반 AI 서비스 이용
- 결제 서비스 연동으로 크레딧 충전
- 비디오 생성 API 연동 (Google Veo, OpenAI Sora)
- Admin 사이트를 통한 회원/결제/크레딧 관리

## Core Requirements
- 로그인 필수 (회원가입/로그인 제외한 모든 서비스)
- 보안과 성능 최우선
- 단순하고 명확한 구조 (유지보수 용이)
- 외부 API는 종류별로 1개씩 이용 (파라미터로 모델 결정)

## Development Stage
**Phase 5**: 설계 완료 및 보정 완료 ✅
**Phase 6**: 구현 진행 중 (6/77 파일 완료, 71개 파일 상세 가이드 작성됨)
- modular-builder: 기초 6개 파일 완료 (requirements, config, .env 등)
- test-coverage: 95+ 테스트 케이스 준비 완료
- security-guardian: OWASP 검증 준비 완료
