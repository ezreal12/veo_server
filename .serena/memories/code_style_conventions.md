# Code Style & Conventions

## Core Philosophy
**"단순하게 개발, 유지보수가 용이하도록 단순하고 명확하게 개발"**

## File Management
- 각 소스코드 파일은 최대 **600줄** 유지
- 파일이 길어지면 별도 파일로 분리
- 재사용 가능한 코드는 모듈화

## Code Standards
- Python: PEP 8 기준
- Type hints 사용 권장
- Docstrings 필수 (함수/클래스 설명)
- 명확한 변수/함수명 사용

## Error Handling
- 하드코딩된 예외 처리 금지
- 에러 메시지 정상 출력이 표준
- 상세한 로그 작성 (에러 발생 시 즉시 추적 가능)

## Data Integrity
- 실제 데이터만 사용 (Virtual, Mock, Fake 금지)
- 모든 결과 보고/에러 추적은 로그 기반
