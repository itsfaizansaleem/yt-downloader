FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg curl \
 && rm -rf /var/lib/apt/lists/* \
 && pip install --no-cache-dir -U yt-dlp
WORKDIR /app
COPY server_cloud.py .
RUN mkdir -p downloads
# Render PORT deta hai, HF 7860 deta hai - server_cloud.py dono padhta hai
EXPOSE 7860
CMD ["python", "server_cloud.py"]
