FROM python:3.11-slim

ARG GAME_MAX_MB=20
ARG GAME_BATCHES=7

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    WEB_REPO=https://codeload.github.com/rwv/chinese-dos-games-web/tar.gz/refs/heads/master

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 前端源码：Flask 站点 + emularity/dosbox 模拟器
RUN curl -fsSL "$WEB_REPO" -o /tmp/web.tgz \
    && tar -xzf /tmp/web.tgz -C /app --strip-components=1 \
    && rm -f /tmp/web.tgz

RUN pip install "flask>=3,<4" gunicorn

# 游戏清单与封面
COPY games.json /app/static/games/games.json
COPY img/ /app/static/games/img/
COPY fetch_games.py /app/fetch_games.py

RUN mkdir -p /app/static/games/bin

# 分批下载游戏本体，每批单独一层，避免单个超大 layer
RUN python /app/fetch_games.py --games /app/static/games/games.json --max-mb ${GAME_MAX_MB} --batch 0 --batches ${GAME_BATCHES} --out /app/static/games/bin
RUN python /app/fetch_games.py --games /app/static/games/games.json --max-mb ${GAME_MAX_MB} --batch 1 --batches ${GAME_BATCHES} --out /app/static/games/bin
RUN python /app/fetch_games.py --games /app/static/games/games.json --max-mb ${GAME_MAX_MB} --batch 2 --batches ${GAME_BATCHES} --out /app/static/games/bin
RUN python /app/fetch_games.py --games /app/static/games/games.json --max-mb ${GAME_MAX_MB} --batch 3 --batches ${GAME_BATCHES} --out /app/static/games/bin
RUN python /app/fetch_games.py --games /app/static/games/games.json --max-mb ${GAME_MAX_MB} --batch 4 --batches ${GAME_BATCHES} --out /app/static/games/bin
RUN python /app/fetch_games.py --games /app/static/games/games.json --max-mb ${GAME_MAX_MB} --batch 5 --batches ${GAME_BATCHES} --out /app/static/games/bin
RUN python /app/fetch_games.py --games /app/static/games/games.json --max-mb ${GAME_MAX_MB} --batch 6 --batches ${GAME_BATCHES} --out /app/static/games/bin

EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:5000/').read()" || exit 1

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--threads", "4", "--timeout", "120", "app:app"]
