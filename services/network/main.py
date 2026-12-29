from fastapi import FastAPI

app = FastAPI(title="network")


@app.get("/health")
def health():
    return {"service": "network", "status": "ok"}
