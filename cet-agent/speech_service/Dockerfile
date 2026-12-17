FROM python:3.11-slim
WORKDIR /app
COPY speech_service/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY speech_service/ /app/speech_service/
COPY backend/__init__.py backend/word_pronunciation_harness.py /app/backend/
COPY skill/english-pronunciation-resynthesis/ /app/skill/english-pronunciation-resynthesis/
COPY skill/english-word-assessment/ /app/skill/english-word-assessment/
COPY skill/english-word-coach/ /app/skill/english-word-coach/
COPY skill/english-word-memory/ /app/skill/english-word-memory/
EXPOSE 8001
CMD ["python", "-m", "uvicorn", "speech_service.app:app", "--host", "0.0.0.0", "--port", "8001", "--workers", "1"]
