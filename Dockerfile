FROM python:3.13-slim-bookworm

ENV FDB_HOME=/data
WORKDIR /app

RUN useradd --uid 10001 --user-group --no-create-home --home-dir "$FDB_HOME" fdb \
    && install -d -m 0700 -o fdb -g fdb "$FDB_HOME"

COPY --chmod=0644 fuck_data_brokers.py brokers.json more_brokers.json platforms.json learned.json ./

USER fdb
EXPOSE 8765
STOPSIGNAL SIGINT
ENTRYPOINT ["python", "/app/fuck_data_brokers.py"]
CMD ["mcp-http", "--host", "0.0.0.0", "--port", "8765"]
