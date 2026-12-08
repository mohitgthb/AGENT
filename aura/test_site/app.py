from fastapi import FastAPI
from fastapi.responses import FileResponse
from pathlib import Path

app = FastAPI(title='AURA Systhetic test website')

BASE_DIR = Path(__file__).resolve().parent

PRODUCTS = [
    {
        "id": 1,
        "name": "Laptop Alpha",
        "price": 50000,
        "available": True,
        "category": "Laptop"
    },
    {
        "id": 2,
        "name": "Laptop Beta",
        "price": 55000,
        "available": True,
        "category": "Laptop"
    },
    {
        "id": 3,
        "name": "Laptop Gamma",
        "price": 45000,
        "available": False,
        "category": "Laptop"
    }
]

@app.get("/")
async def home():
    return FileResponse(BASE_DIR / "templates" / "index.html")


@app.get("/api/products")
async def get_products():
    return {"products": PRODUCTS}