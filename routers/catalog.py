from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from typing import Optional
from database import db_conn
from auth import require_api_key
from models.schemas import BiblioBrief, BiblioDetail, ItemAvailability

router = APIRouter(prefix="/catalog", tags=["Catalog"], dependencies=[Depends(require_api_key)])


def _fetch_items(biblio_id: int, conn) -> list[dict]:
    rows = conn.execute(text("""
        SELECT it.itemnumber, it.barcode, it.homebranch, it.location,
               it.itemcallnumber, it.itype,
               it.itemlost, it.withdrawn, it.damaged, it.notforloan,
               iss.date_due,
               (SELECT COUNT(*) FROM reserves r WHERE r.biblionumber = it.biblionumber AND r.itemnumber = it.itemnumber) AS holds
        FROM items it
        LEFT JOIN issues iss ON iss.itemnumber = it.itemnumber
        WHERE it.biblionumber = :bid
    """), {"bid": biblio_id}).fetchall()

    result = []
    for r in rows:
        if r.itemlost:
            status = "lost"
        elif r.withdrawn:
            status = "withdrawn"
        elif r.notforloan:
            status = "not_for_loan"
        elif r.date_due:
            status = "checked_out"
        elif r.holds > 0:
            status = "on_hold"
        else:
            status = "available"

        result.append({
            "item_id":    r.itemnumber,
            "barcode":    r.barcode,
            "library_id": r.homebranch,
            "location":   r.location,
            "callnumber": r.itemcallnumber,
            "itemtype":   r.itype,
            "status":     status,
            "due_date":   r.date_due,
        })
    return result


def _counts(biblio_id: int, conn) -> tuple[int, int]:
    row = conn.execute(text("""
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN it.itemlost = 0 AND it.withdrawn = 0 AND it.notforloan = 0
                          AND iss.itemnumber IS NULL THEN 1 ELSE 0 END) AS avail
        FROM items it
        LEFT JOIN issues iss ON iss.itemnumber = it.itemnumber
        WHERE it.biblionumber = :bid
    """), {"bid": biblio_id}).fetchone()
    return (row.total or 0, int(row.avail or 0))


@router.get("/search", response_model=list[BiblioBrief], summary="Search the catalog")
def search_catalog(
    q:       Optional[str] = Query(None, description="Keyword search in title or notes"),
    title:   Optional[str] = Query(None),
    author:  Optional[str] = Query(None),
    isbn:    Optional[str] = Query(None),
    subject: Optional[str] = Query(None),
    page:    int           = Query(1, ge=1),
    per_page: int          = Query(20, le=100),
    conn=Depends(db_conn),
):
    if not any([q, title, author, isbn, subject]):
        raise HTTPException(status_code=400, detail="Provide at least one search parameter")

    where, params = [], {}
    if q:
        where.append("(b.title LIKE :q OR b.notes LIKE :q)")
        params["q"] = f"%{q}%"
    if title:
        where.append("b.title LIKE :title")
        params["title"] = f"%{title}%"
    if author:
        where.append("b.author LIKE :author")
        params["author"] = f"%{author}%"
    if isbn:
        where.append("bi.isbn LIKE :isbn")
        params["isbn"] = f"%{isbn}%"
    if subject:
        where.append("b.notes LIKE :subject")
        params["subject"] = f"%{subject}%"

    params["offset"] = (page - 1) * per_page
    params["per_page"] = per_page

    sql = f"""
        SELECT DISTINCT b.biblionumber, b.title, b.author,
               GROUP_CONCAT(DISTINCT bi.isbn ORDER BY bi.isbn SEPARATOR ', ') AS isbn,
               MAX(bi.publishercode) AS publishercode, 
               MAX(bi.publicationyear) AS publicationyear, 
               MAX(bi.itemtype) AS itemtype
        FROM biblio b
        LEFT JOIN biblioitems bi ON bi.biblionumber = b.biblionumber
        WHERE {' AND '.join(where)}
        GROUP BY b.biblionumber
        ORDER BY b.title
        LIMIT :per_page OFFSET :offset
    """
    rows = conn.execute(text(sql), params).fetchall()

    result = []
    for r in rows:
        total, avail = _counts(r.biblionumber, conn)
        result.append({
            "biblio_id":       r.biblionumber,
            "title":           r.title,
            "author":          r.author,
            "isbn":            r.isbn,
            "publisher":       r.publishercode,
            "year":            str(r.publicationyear) if r.publicationyear else None,
            "itemtype":        r.itemtype,
            "total_items":     total,
            "available_items": avail,
        })
    return result


@router.get("/{biblio_id}", response_model=BiblioDetail, summary="Get full biblio record with items")
def get_biblio(biblio_id: int, conn=Depends(db_conn)):
    row = conn.execute(text("""
        SELECT b.biblionumber, b.title, b.author, b.notes,
               bi.isbn, bi.publishercode, bi.publicationyear,
               bi.itemtype, bi.editionstatement, NULL AS language
        FROM biblio b
        LEFT JOIN biblioitems bi ON bi.biblionumber = b.biblionumber
        WHERE b.biblionumber = :bid
        LIMIT 1
    """), {"bid": biblio_id}).fetchone()

    if not row:
        raise HTTPException(status_code=404, detail=f"Biblio {biblio_id} not found")

    total, avail = _counts(biblio_id, conn)
    items = _fetch_items(biblio_id, conn)

    return {
        "biblio_id":       row.biblionumber,
        "title":           row.title,
        "author":          row.author,
        "isbn":            row.isbn,
        "publisher":       row.publishercode,
        "year":            str(row.publicationyear) if row.publicationyear else None,
        "itemtype":        row.itemtype,
        "edition":         row.editionstatement,
        "language":        row.language,
        "notes":           row.notes,
        "total_items":     total,
        "available_items": avail,
        "items":           items,
    }


@router.get("/{biblio_id}/availability", response_model=list[ItemAvailability], summary="Item-level availability")
def get_availability(biblio_id: int, conn=Depends(db_conn)):
    # Verify biblio exists
    exists = conn.execute(text("SELECT 1 FROM biblio WHERE biblionumber = :bid"), {"bid": biblio_id}).fetchone()
    if not exists:
        raise HTTPException(status_code=404, detail=f"Biblio {biblio_id} not found")
    return _fetch_items(biblio_id, conn)
