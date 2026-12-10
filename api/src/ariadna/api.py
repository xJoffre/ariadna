from fastapi import FastAPI

app = FastAPI(title="Ariadna")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
