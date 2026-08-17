DOCKER_BUILDKIT=1 docker build --secret id=mistral_api_key,src=./api_key.txt -t mistral-workflows .
