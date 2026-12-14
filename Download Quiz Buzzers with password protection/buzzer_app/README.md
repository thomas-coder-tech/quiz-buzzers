# Quiz Buzzers

## Run locally

```sh
pip install -r requirements.txt
python server.py
```

Open http://localhost:5000 in your browser.

## Deploy to Render

1. Create a NEW GitHub repository and upload `server.py`, `requirements.txt`, and `Procfile` (at the repository root).
2. In Render select **New > Web Service**, connect that repository.
3. Set **Language** to Python, **Build Command** to `pip install -r requirements.txt`, **Start Command** to `gunicorn --workers 1 --threads 8 --bind 0.0.0.0:$PORT server:app`, and choose **Free**.
4. Under **Environment**, add environment variable `HOST_PASSWORD` with your chosen secret password (do not add it to GitHub). Deploy. Open the Render URL and click **Create room (host)**.
5. Share the join link with players. They enter their name and click **Join room**.

## Important limitations

This is a small, casual quiz app. Room state is kept in memory, not a database. Rooms disappear when Render restarts or sleeps. Keep one Gunicorn worker (the provided command does this). The host must keep their room code and browser tab open. Players must join again after a server restart. The first request *received by the server* wins; network latency can affect close calls. No accounts or passwords are included. Do not use this for high-stakes competitions.

## Host password

The host password is checked by the Python server, not merely by the browser. On Render, open your web service > Environment > Add Environment Variable, set key `HOST_PASSWORD` and value to your chosen password, then save and redeploy. Players only need the room code and their name.
