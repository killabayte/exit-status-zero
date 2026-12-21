# The base is pinned by digest: python:3.12-alpine as Docker Hub served it on 2026-12-21.
FROM python:3.12-alpine@sha256:3ed2b2d6f92e4b4fce1ae0ea0e6759f05799626387ec288962e947565ab7d3dc
WORKDIR /app
COPY app.py ./
USER 65532:65532
EXPOSE 8080
CMD ["python3", "-u", "app.py"]
