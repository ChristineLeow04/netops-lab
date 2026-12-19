# The workstation: where you run the pipeline, the loop and the checks.
FROM python:3.12.16
RUN apt-get update && apt-get install -y --no-install-recommends libyang3-tools && rm -rf /var/lib/apt/lists/*
COPY requirements.txt requirements.yml /tmp/
RUN pip install --no-cache-dir -r /tmp/requirements.txt \
 && ansible-galaxy collection install -r /tmp/requirements.yml
ENV ANSIBLE_CONFIG=/repo/ansible.cfg PYTHONWARNINGS=ignore
WORKDIR /repo
RUN git config --system --add safe.directory /repo
