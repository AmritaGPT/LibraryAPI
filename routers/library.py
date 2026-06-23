from fastapi import APIRouter, Depends
from sqlalchemy import text
from database import db_conn
from auth import require_api_key
from models.schemas import LibraryInfo, LibraryStats

router = APIRouter(prefix="/library", tags=["Library"], dependencies=[Depends(require_api_key)])


@router.get("/info", response_model=list[LibraryInfo], summary="Library branch details")
def get_library_info(conn=Depends(db_conn)):
    rows = conn.execute(text("""
        SELECT branchcode, branchname, branchaddress1, branchaddress2,
               branchcity, branchphone, branchemail, branchurl
        FROM branches
        ORDER BY branchname
    """)).fetchall()

    return [{
        "library_id": r.branchcode,
        "name":       r.branchname,
        "address1":   r.branchaddress1,
        "address2":   r.branchaddress2,
        "city":       r.branchcity,
        "phone":      r.branchphone,
        "email":      r.branchemail,
        "url":        r.branchurl,
    } for r in rows]


@router.get("/stats", response_model=LibraryStats, summary="Overall library statistics")
def get_library_stats(conn=Depends(db_conn)):
    stats = {}

    stats["total_patrons"] = conn.execute(
        text("SELECT COUNT(*) FROM borrowers")
    ).scalar()

    stats["total_biblios"] = conn.execute(
        text("SELECT COUNT(*) FROM biblio")
    ).scalar()

    stats["total_items"] = conn.execute(
        text("SELECT COUNT(*) FROM items")
    ).scalar()

    stats["items_checked_out"] = conn.execute(
        text("SELECT COUNT(*) FROM issues")
    ).scalar()

    stats["active_holds"] = conn.execute(
        text("SELECT COUNT(*) FROM reserves")
    ).scalar()

    stats["active_bookings"] = conn.execute(
        text("SELECT COUNT(*) FROM bookings WHERE end_date >= NOW()")
    ).scalar()

    row = conn.execute(
        text("SELECT COALESCE(SUM(amountoutstanding), 0) FROM accountlines WHERE amountoutstanding > 0")
    ).scalar()
    stats["total_fines_outstanding"] = float(row or 0)

    return stats


@router.get("/overdue", summary="All currently overdue items")
def get_overdue(conn=Depends(db_conn)):
    rows = conn.execute(text("""
        SELECT i.issue_id, i.borrowernumber,
               b_patron.surname, b_patron.firstname, b_patron.cardnumber, b_patron.email,
               it.itemnumber, it.barcode, b.title, b.author,
               i.date_due, i.issuedate, DATEDIFF(NOW(), i.date_due) AS days_overdue
        FROM issues i
        JOIN borrowers b_patron ON b_patron.borrowernumber = i.borrowernumber
        JOIN items it ON it.itemnumber = i.itemnumber
        JOIN biblio b ON b.biblionumber = it.biblionumber
        WHERE i.date_due < NOW()
        ORDER BY days_overdue DESC
    """)).fetchall()

    return [{
        "issue_id":     r.issue_id,
        "patron_id":    r.borrowernumber,
        "patron_name":  f"{r.firstname} {r.surname}".strip(),
        "cardnumber":   r.cardnumber,
        "email":        r.email,
        "item_id":      r.itemnumber,
        "barcode":      r.barcode,
        "title":        r.title,
        "author":       r.author,
        "date_due":     r.date_due,
        "issue_date":   r.issuedate,
        "days_overdue": r.days_overdue,
    } for r in rows]
