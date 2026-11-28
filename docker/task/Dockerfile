FROM mcr.microsoft.com/playwright/python:v1.62.0-noble@sha256:aa81288e738725378becba5b3e06cb0f3a7f012a610e87e8d767a090ea3f740d
RUN python -m pip install --no-cache-dir playwright==1.62.0 requests==2.32.5
COPY google-chrome /usr/local/bin/google-chrome
RUN chmod +x /usr/local/bin/google-chrome
