# The lab switches: Week 9's switch, with counters, two accounts and a fault port.
FROM python:3.12.16
RUN pip install --no-cache-dir ncclient==0.7.2 pygnmi==0.8.15 requests==2.34.2
WORKDIR /lab
COPY labdevice.py labctl.py ./
