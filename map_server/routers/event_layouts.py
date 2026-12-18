# -*- coding: utf-8 -*-
from fastapi import APIRouter, HTTPException
from database.db_manager import db

router = APIRouter()

@router.get("/{event_id}")
def get_event_layout(event_id: int):
    try:
        row = db.fetch_one(
            "SELECT geojson_content FROM event_geo_layouts WHERE event_id=?",
            (event_id,)
        )
        return {"geojson": (row or {}).get("geojson_content") or ""}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{event_id}")
def save_event_layout(event_id: int, body: dict):
    geojson = body.get("geojson", "")
    try:
        from datetime import datetime
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        existing = db.fetch_one("SELECT id FROM event_geo_layouts WHERE event_id=?", (event_id,))
        if existing:
            db.execute("UPDATE event_geo_layouts SET geojson_content=?, updated_at=? WHERE event_id=?", (geojson, now, event_id))
        else:
            db.execute("INSERT INTO event_geo_layouts (event_id, geojson_content, updated_at) VALUES (?, ?, ?)", (event_id, geojson, now))
        return {"ok": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))