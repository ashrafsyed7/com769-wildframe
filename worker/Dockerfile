FROM python:3.14-slim-trixie
WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
# ffmpeg from debian, no recommends keeps the image smaller
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY wf_worker ./wf_worker
RUN useradd --create-home wild
USER wild
CMD ["python", "-m", "wf_worker.main"]
