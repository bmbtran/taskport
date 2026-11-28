FROM mcr.microsoft.com/playwright/python:v1.62.0-noble
RUN python -m pip install --no-cache-dir playwright==1.62.0 requests==2.32.5
COPY google-chrome /usr/local/bin/google-chrome
RUN chmod +x /usr/local/bin/google-chrome
