FROM python:3.12-slim
WORKDIR /lab
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m lab && chown lab /lab
COPY app app
COPY configs configs
COPY data data
COPY evaluation evaluation
USER lab
RUN mkdir models && python -m evaluation.train_router
CMD ["python","-m","uvicorn","app.main:app","--host","0.0.0.0","--port","8000"]
