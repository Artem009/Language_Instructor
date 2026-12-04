from fastapi import FastAPI
from fastapi.responses import PlainTextResponse

app = FastAPI(title="Language Instructor API")


@app.get("/health", response_class=PlainTextResponse)
def health() -> str:
    return "OK"
