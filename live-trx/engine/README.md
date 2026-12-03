# Live TRX multilingual engine

Python 3.11 or 3.12. Install in a virtual environment:
```sh
cd live-trx/engine
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
uvicorn server:app --host 127.0.0.1 --port 8765
```
Models download on first use. Set WHISPER_MODEL=base for lower CPU usage. Serve the repository root with python -m http.server 8080 and open http://localhost:8080/live-trx/. The local UI uses ws://localhost:8765/ws. Public HTTPS pages require a TLS reverse proxy at wss://trx.hudaia.com/ws (proposed hostname, not provisioned). Set TRX_ORIGINS to the exact allowed frontend origins. Before exposing publicly add authentication, rate limits, connection limits and monitoring; origin checks alone are not authentication. Audio is processed in memory. Four-second chunks are independently detected and decoded; switching languages within a chunk, word boundaries, translation quality and latency are not guaranteed. No interim hypotheses. CPU performance and model compatibility must be tested on target hardware.
