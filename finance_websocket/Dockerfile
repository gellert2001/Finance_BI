# image: python:3.11-slim
FROM python:3.11-slim

# workdir
WORKDIR /finance_websocket

#
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

#
COPY . .

# puffering kikapcsolása
ENV PYTHONUNBUFFERED=1

# 
CMD ["python", "finance_websocket.py"]