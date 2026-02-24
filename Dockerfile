ARG BASE_IMAGE=python:3.9-slim
FROM ${BASE_IMAGE}

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONHASHSEED=0 
ENV FLAG=flag{test}

COPY requirements.txt .
RUN pip install fastapi uvicorn jinja2 itsdangerous requests

COPY ./app /app

COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

RUN useradd -m ctfuser && \
    touch /flag.txt && \
    chown -R ctfuser:ctfuser /app /entrypoint.sh /flag.txt
USER ctfuser

ENTRYPOINT ["/entrypoint.sh"]
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
