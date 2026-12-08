"""Chakula Express menu API (starter). Run: fastapi dev app.py"""
import json
from pathlib import Path

from fastapi import FastAPI, HTTPException

app = FastAPI(
    title="Chakula Express Menu API",
    description="Menu items and prices for the Chakula Express mobile app.",
    version="1.0.0",
)

# The menu is loaded into memory when the API starts.
MENU = {item["id"]: item for item in json.loads(Path(__file__).with_name("menu.json").read_text())}


@app.get("/items")
def list_items(category: str | None = None, available_only: bool = False):
    """All menu items, optionally filtered by category or availability."""
    items = list(MENU.values())
    if category:
        items = [i for i in items if i["category"] == category]
    if available_only:
        items = [i for i in items if i["available"]]
    return items


@app.get("/items/{item_id}")
def get_item(item_id: int):
    """One menu item by its id."""
    if item_id not in MENU:
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")
    return MENU[item_id]


@app.get("/items/search")
def search_items(q: str):
    """Items whose name contains the search text (not case-sensitive)."""
    return [i for i in MENU.values() if q.lower() in i["name"].lower()]
