from fastapi import FastAPI

from database.init_db import create_tables

app = FastAPI()


@app.on_event("start_db")
def start_db():
    create_tables()
