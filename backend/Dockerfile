FROM python:3.11-slim
WORKDIR /app
COPY backend/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
COPY backend /app/backend
COPY contracts /app/contracts
COPY ml/inference /app/ml/inference
COPY scripts/check_gold.py /app/scripts/check_gold.py
# 3.3 chat-to-spec reads the company catalog at runtime
COPY data/demo_company /app/data/demo_company
COPY mudrik_data/models/ui_detector /app/mudrik_data/models/ui_detector
COPY models/ui_detector/manifest.json /app/models/ui_detector/manifest.json
EXPOSE 8000
CMD ["python","-m","uvicorn","backend.main:app","--host","0.0.0.0","--port","8000"]
