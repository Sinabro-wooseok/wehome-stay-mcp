FROM python:3.13-slim
WORKDIR /app
COPY server.py wehome.py tools.py ./
RUN useradd --uid 10001 --no-create-home app
USER 10001
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
EXPOSE 8000
CMD ["python", "server.py"]
