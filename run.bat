@echo off
echo Building Docker image...
docker-compose build

echo Starting services...
docker-compose up -d

echo Services started!
echo API Documentation: http://localhost:8888/docs
echo Ollama API: http://localhost:11434

pause