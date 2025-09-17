#!/bin/bash

# DeepenClient 전체 시스템 시작 스크립트
# Web frontend (React) + API Server (Python) 동시 실행

# 색상 정의
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}🚀 DeepenClient 시스템 시작 중...${NC}"

# 환경변수 확인
if [ ! -f .env ]; then
    echo -e "${RED}❌ .env 파일이 없습니다. OpenAI API 키를 설정해주세요.${NC}"
    exit 1
fi

# Python 가상환경 활성화 (venv가 있는 경우)
if [ -d "venv" ]; then
    echo -e "${YELLOW}📦 Python 가상환경 활성화 중...${NC}"
    source venv/bin/activate
fi

# 백그라운드에서 API 서버 시작
echo -e "${GREEN}🔧 API 서버 시작 중 (포트 8000)...${NC}"
python3 api_server.py &
API_PID=$!

# API 서버 시작 대기
sleep 3

# Web 디렉토리로 이동하여 프론트엔드 시작
echo -e "${GREEN}🌐 Web 프론트엔드 시작 중 (포트 5173)...${NC}"
cd web
npm run dev &
WEB_PID=$!

# 시작 완료 메시지
echo -e "${BLUE}✅ DeepenClient 시스템이 시작되었습니다!${NC}"
echo -e "${GREEN}📱 Web Frontend: http://localhost:5173${NC}"
echo -e "${GREEN}🔌 API Server: http://localhost:8000${NC}"
echo -e "${YELLOW}⚠️  종료하려면 Ctrl+C를 누르세요${NC}"

# 신호 처리 함수
cleanup() {
    echo -e "\n${YELLOW}🛑 시스템 종료 중...${NC}"
    kill $API_PID 2>/dev/null
    kill $WEB_PID 2>/dev/null
    echo -e "${GREEN}✅ 모든 서비스가 종료되었습니다.${NC}"
    exit 0
}

# Ctrl+C 신호 처리
trap cleanup SIGINT

# 무한 대기 (프로세스들이 종료될 때까지)
wait