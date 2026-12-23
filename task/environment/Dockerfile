FROM python:3.13-slim

WORKDIR /workspace
COPY workspace /workspace

# Sanity check: the initial public test suite must pass at build time.
RUN python -m unittest discover -s tests
