# AX 백오피스 이미지 — 로컬·CI·AWS ECS에서 같은 이미지를 쓴다.
# 멀티 스테이지: 빌드 도구는 첫 단계에만 두고, 최종 이미지는 실행에 필요한 것만.
FROM python:3.13-slim AS deps
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --prefix=/install -r requirements.txt

FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DJANGO_DEBUG=false
WORKDIR /app
COPY --from=deps /install /usr/local
COPY . .
# 정적 파일(css/js)을 한 폴더로 모은다. 빌드 시점에는 비밀값이 없으므로 임시 키 사용.
RUN DJANGO_SECRET_KEY=build-only python manage.py collectstatic --noinput \
 && useradd --create-home --uid 1000 app && chown -R app /app
USER app
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/')" || exit 1
# 시작할 때 DB 마이그레이션을 적용하고 gunicorn으로 서비스
CMD ["sh", "-c", "python manage.py migrate --noinput && gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3 --timeout 120 --access-logfile -"]
