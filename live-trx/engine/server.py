import asyncio, os, re
import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from faster_whisper import WhisperModel
from transformers import MarianMTModel, MarianTokenizer
from functools import lru_cache

app = FastAPI()
RATE = 16000
model = WhisperModel(os.getenv("WHISPER_MODEL", "small"), device="cpu", compute_type="int8")
lock = asyncio.Lock()
origins = set(os.getenv("TRX_ORIGINS", "https://hudaia.github.io,http://localhost:8000,http://localhost:8080").split(","))

@lru_cache(maxsize=2)
def translator(lang):
    name = "Helsinki-NLP/opus-mt-" + ("ar-en" if lang == "ar" else "en-ar")
    return MarianTokenizer.from_pretrained(name), MarianMTModel.from_pretrained(name).eval()

def translate(text, lang):
    import torch
    tok, net = translator(lang)
    with torch.inference_mode():
        output = net.generate(**tok(text, return_tensors="pt", truncation=True), max_new_tokens=128)
    return tok.decode(output[0], skip_special_tokens=True)

def groups(words):
    batch = []
    for word in words:
        batch.append(word)
        if len(batch) >= 7 or (len(batch) >= 3 and re.search(r"[.!?؟،;]$", word.word.strip())):
            yield batch
            batch = []
    if batch:
        yield batch

def decode(raw, offset):
    audio = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768
    if len(audio) < RATE // 4 or np.max(np.abs(audio)) < .003:
        return []
    segments, info = model.transcribe(audio, language=None, vad_filter=True, word_timestamps=True, condition_on_previous_text=False, beam_size=3)
    result = []
    for seg in segments:
        for batch in groups(seg.words or []):
            text = "".join(w.word for w in batch).strip()
            if not text:
                continue
            lang = "ar" if re.search(r"[\u0600-\u06ff]", text) else info.language
            item = {"type":"segment","start":offset+batch[0].start,"end":offset+batch[-1].end,"language":lang,"original":text,"ar":text if lang=="ar" else "", "en":text if lang=="en" else ""}
            if lang in ("ar","en"):
                try:
                    item["en" if lang=="ar" else "ar"] = translate(text, lang)
                except Exception:
                    item["translation_error"] = True
            result.append(item)
    return result

@app.get("/health")
def health():
    return {"status":"ok","engine":"faster-whisper"}

@app.websocket("/ws")
async def stream(ws: WebSocket):
    if ws.headers.get("origin") not in origins:
        await ws.close(code=1008)
        return
    await ws.accept()
    buf = bytearray()
    offset = 0.0
    async def flush():
        nonlocal offset
        raw = bytes(buf)
        buf.clear()
        async with lock:
            items = await asyncio.to_thread(decode, raw, offset)
        offset += len(raw)/2/RATE
        for item in items:
            await ws.send_json(item)
    try:
        await ws.send_json({"type":"ready"})
        while True:
            msg = await ws.receive()
            if msg["type"] == "websocket.disconnect":
                break
            if msg.get("text") == "stop":
                if buf:
                    await flush()
                await ws.send_json({"type":"done"})
                break
            data = msg.get("bytes")
            if data:
                if len(data)>RATE*2 or len(data)%2:
                    await ws.close(code=1009)
                    return
                buf.extend(data)
                if len(buf)>=RATE*2*4:
                    await flush()
    except WebSocketDisconnect:
        pass
    except Exception:
        await ws.send_json({"type":"error","message":"Speech processing failed"})
    finally:
        try:
            await ws.close()
        except RuntimeError:
            pass
