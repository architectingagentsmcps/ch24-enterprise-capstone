FROM python:3.12.12-slim
ARG CAPSTONE_BUILD_ID=learning
ARG CAPSTONE_RELEASE=1
ENV CAPSTONE_BUILD_ID=${CAPSTONE_BUILD_ID}
ENV CAPSTONE_RELEASE=${CAPSTONE_RELEASE}
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock \
    && useradd --create-home --uid 10001 learner
COPY pilot ./pilot
COPY production/release-${CAPSTONE_RELEASE}.py ./pilot/production_release.py
COPY data ./data
COPY chapter.json .
USER learner
CMD ["uvicorn", "pilot.api:app", "--host", "0.0.0.0", "--port", "8000"]
