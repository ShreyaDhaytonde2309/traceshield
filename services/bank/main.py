from fastapi import FastAPI

app = FastAPI(title="bank")


@app.get("/health")
def health():
    return {"service": "bank", "status": "ok"}
