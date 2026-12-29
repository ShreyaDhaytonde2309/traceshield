from fastapi import FastAPI

app = FastAPI(title="guard")


@app.get("/health")
def health():
    return {"service": "guard", "status": "ok"}
