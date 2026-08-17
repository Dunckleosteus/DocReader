# requires python 3.12 or later
FROM harbor.ifpen.fr/fast-it/python:3.14-slim

# Set proxy environment variables
ENV HTTPS_PROXY=http://156.118.208.10:8082
ENV HTTP_PROXY=http://156.118.208.10:8082

# Install curl, ca-certificates, and ffmpeg
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates ffmpeg

# Download the installer using curl with proxy
RUN curl -x http://156.118.208.10:8082 -k -L -o /uv-installer.sh https://astral.sh/uv/install.sh && \
    sh /uv-installer.sh && \
    rm /uv-installer.sh


# Add uv to PATH
ENV PATH="/root/.local/bin/:$PATH"

ENV UV_HTTP_PROXY=http://156.118.208.10:8082
ENV UV_HTTPS_PROXY=http://156.118.208.10:8082

# Install mistralai-workflows, mistralai-workflows-cli, mistralai, and httpx for OCR/TTS
RUN uv pip install --system mistralai-workflows mistralai-workflows-cli mistralai httpx

# Run setup with BuildKit secret
RUN --mount=type=secret,id=mistral_api_key,target=/tmp/api_key \
    sh -c 'printf "my-workflow\n$(cat /tmp/api_key)\n" | uvx mistralai-workflows-cli setup'

# Copy workflow script
COPY scripts/simple.py /scripts/simple.py

WORKDIR /data

EXPOSE 1235
