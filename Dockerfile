FROM apache/airflow:2.10.5-python3.11

# Chromium and its driver for Selenium
USER root
RUN apt-get update \
    && apt-get install -y --no-install-recommends chromium chromium-driver \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*
USER airflow

# pandas is already in the Airflow image
RUN pip install --no-cache-dir "apache-airflow==2.10.5" selenium

ENV CHROME_BIN=/usr/bin/chromium
ENV CHROMEDRIVER_PATH=/usr/bin/chromedriver
