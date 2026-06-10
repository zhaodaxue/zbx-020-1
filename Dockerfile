FROM python:3.11-slim

LABEL maintainer="tcm-pharmacy"
LABEL description="中药饮片配伍禁忌扫描工具"

ENV LANG=C.UTF-8
ENV LANGUAGE=C.UTF-8
ENV LC_ALL=C.UTF-8

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY scan.py scan_core.py .

RUN mkdir -p /data /output

VOLUME ["/data", "/output"]

ENTRYPOINT ["python", "/app/scan.py"]

CMD ["--help"]
