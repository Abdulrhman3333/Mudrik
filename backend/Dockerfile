FROM python:3.11-slim
WORKDIR /app
COPY backend/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu \
    torch==2.15.0+cpu torchvision==0.29.2+cpu
RUN pip install --no-cache-dir ultralytics==8.4.227
COPY backend /app/backend
COPY contracts /app/contracts
COPY ml/inference /app/ml/inference
COPY scripts/check_gold.py /app/scripts/check_gold.py
# 3.3 chat-to-spec reads the company catalog at runtime
COPY data/demo_company /app/data/demo_company
COPY mudrik_data/models/ui_detector /app/mudrik_data/models/ui_detector
COPY models/ui_detector/manifest.json /app/models/ui_detector/manifest.json
EXPOSE 8000
# 6.3: hosts set PORT (Render, Railway; Hugging Face Spaces uses 7860). Local default 8000.
CMD ["sh","-c","python -m uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers"]
