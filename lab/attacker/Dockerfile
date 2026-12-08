FROM python:3.12-slim
RUN pip install --no-cache-dir paramiko==3.5.1
COPY simulate.py /simulate.py
ENTRYPOINT ["python", "/simulate.py"]
CMD ["--help"]
