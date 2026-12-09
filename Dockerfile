FROM python:3.12-slim-bookworm AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MPLCONFIGDIR=/tmp/matplotlib HOME=/work
RUN pip install --no-cache-dir numpy==2.2.6 scipy==1.15.3 pandas==2.2.3 scikit-learn==1.6.1 matplotlib==3.10.3 && pip freeze > /opt/dependencies.txt
WORKDIR /work
USER 65532:65532

FROM base AS strategy
COPY delta/worker.py /opt/worker.py
ENTRYPOINT ["python", "-I", "/opt/worker.py"]

FROM base AS research
USER root
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
COPY delta/__init__.py delta/frontier.py delta/baselines.py delta/develop.py delta/tournament.py /opt/sdk/delta/
COPY docs/FRONTIER.md /opt/sdk/FRONTIER.md
ENV PYTHONPATH=/opt/sdk
USER 65532:65532
CMD ["sleep", "infinity"]
