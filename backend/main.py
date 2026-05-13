import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import mqtt_client
from routers import current, history, stats, ws, ml


@asynccontextmanager
async def lifespan(app: FastAPI):
    loop = asyncio.get_running_loop()
    mqtt_client.start_mqtt(loop)
    yield


app = FastAPI(title="Weather Station API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(current.router)
app.include_router(history.router)
app.include_router(stats.router)
app.include_router(ws.router)
app.include_router(ml.router)


@app.get("/")
def root():
    return {"message": "Weather Station API is running"}
