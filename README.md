# 알뜰배달단 2.0
Python 3.12 권장. Streamlit Community Cloud에서 app.py 배포.
로컬: pip install -r requirements.txt && streamlit run app.py
AI 기능: Streamlit Secrets에 GEMINI_API_KEY 및 필요 시 GEMINI_MODEL 설정. 기본 모델 gemini-2.5-flash는 계정에서 지원 여부 확인 필요. 공개 앱은 API 사용량 제한 및 접근 관리 필요. 이미지에서 개인정보 제거 후 사용. AI 추출값은 직접 확인. CSV 내보내기는 메뉴 파일만 생성하며 영구 저장이나 배민 연동은 하지 않음.
기존 CSV의 쿠폰 적용 방식 및 픽업 최소금액은 가정이 포함되어 실제 앱 확인 필요.
