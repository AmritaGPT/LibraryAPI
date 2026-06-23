from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from typing import Optional
from database import db_conn
from auth import require_api_key
from models.schemas import Patron, Checkout, CheckoutHistory, Hold, Fine, Booking
from datetime import datetime

router = APIRouter(prefix="/patrons", tags=["Patrons"], dependencies=[Depends(require_api_key)])


def _row_to_patron(row) -> dict:
    return {
        "patron_id":     row.borrowernumber,
        "cardnumber":    row.cardnumber,
        "surname":       row.surname,
        "firstname":     row.firstname,
        "email":         row.email,
        "phone":         row.phone,
        "address":       row.address,
        "city":          row.city,
        "category_id":   row.categorycode,
        "library_id":    row.branchcode,
        "expiry_date":   row.dateexpiry,
        "date_enrolled": row.dateenrolled,
        "login_attempts": row.login_attempts,
    }


@router.get("/search", response_model=list[Patron], summary="Search patrons by name or card number")
def search_patrons(
    name:       Optional[str] = Query(None, description="First or last name (partial match)"),
    cardnumber: Optional[str] = Query(None, description="Exact card number"),
    email:      Optional[str] = Query(None, description="Partial email match"),
    limit:      int           = Query(20, le=100),
    conn=Depends(db_conn),
):
    if not any([name, cardnumber, email]):
        raise HTTPException(status_code=400, detail="Provide at least one search parameter: name, cardnumber, or email")

    where, params = [], {}
    if name:
        where.append("(b.surname LIKE :name OR b.firstname LIKE :name)")
        params["name"] = f"%{name}%"
    if cardnumber:
        where.append("b.cardnumber = :cardnumber")
        params["cardnumber"] = cardnumber
    if email:
        where.append("b.email LIKE :email")
        params["email"] = f"%{email}%"

    sql = f"""
        SELECT b.borrowernumber, b.cardnumber, b.surname, b.firstname, b.email,
               b.phone, b.address, b.city, b.categorycode, b.branchcode,
               b.dateexpiry, b.dateenrolled, b.login_attempts
        FROM borrowers b
        WHERE {' AND '.join(where)}
        LIMIT :limit
    """
    params["limit"] = limit
    rows = conn.execute(text(sql), params).fetchall()
    return [_row_to_patron(r) for r in rows]


@router.get("/{patron_id}", response_model=Patron, summary="Get patron by ID")
def get_patron(patron_id: int, conn=Depends(db_conn)):
    row = conn.execute(text("""
        SELECT borrowernumber, cardnumber, surname, firstname, email,
               phone, address, city, categorycode, branchcode,
               dateexpiry, dateenrolled, login_attempts
        FROM borrowers WHERE borrowernumber = :pid
    """), {"pid": patron_id}).fetchone()

    if not row:
        raise HTTPException(status_code=404, detail=f"Patron {patron_id} not found")
    return _row_to_patron(row)


@router.get("/{patron_id}/checkouts", response_model=list[Checkout], summary="Current checked-out items")
def get_checkouts(patron_id: int, conn=Depends(db_conn)):
    rows = conn.execute(text("""
        SELECT i.issue_id, i.borrowernumber, i.itemnumber, it.biblionumber,
               b.title, b.author,
               GROUP_CONCAT(DISTINCT bi.isbn ORDER BY bi.isbn SEPARATOR ', ') AS isbn,
               it.barcode, i.date_due, i.issuedate, i.renewals_count, i.auto_renew
        FROM issues i
        JOIN items it ON it.itemnumber = i.itemnumber
        JOIN biblio b ON b.biblionumber = it.biblionumber
        LEFT JOIN biblioitems bi ON bi.biblionumber = b.biblionumber
        WHERE i.borrowernumber = :pid
        GROUP BY i.issue_id
        ORDER BY i.date_due ASC
    """), {"pid": patron_id}).fetchall()

    now = datetime.utcnow()
    result = []
    for r in rows:
        result.append({
            "issue_id":       r.issue_id,
            "patron_id":      r.borrowernumber,
            "item_id":        r.itemnumber,
            "biblio_id":      r.biblionumber,
            "title":          r.title,
            "author":         r.author,
            "isbn":           r.isbn,
            "barcode":        r.barcode,
            "date_due":       r.date_due,
            "issue_date":     r.issuedate,
            "renewals_count": r.renewals_count,
            "auto_renew":     bool(r.auto_renew),
            "overdue":        r.date_due is not None and r.date_due < now,
        })
    return result


@router.get("/{patron_id}/history", response_model=list[CheckoutHistory], summary="Borrowing history (returned items)")
def get_history(
    patron_id: int,
    limit: int = Query(50, le=200),
    conn=Depends(db_conn),
):
    rows = conn.execute(text("""
        SELECT oi.issue_id, oi.borrowernumber, oi.itemnumber,
               b.title, b.author,
               GROUP_CONCAT(DISTINCT bi.isbn SEPARATOR ', ') AS isbn,
               oi.issuedate, oi.returndate
        FROM old_issues oi
        JOIN items it ON it.itemnumber = oi.itemnumber
        JOIN biblio b ON b.biblionumber = it.biblionumber
        LEFT JOIN biblioitems bi ON bi.biblionumber = b.biblionumber
        WHERE oi.borrowernumber = :pid
        GROUP BY oi.issue_id
        ORDER BY oi.returndate DESC
        LIMIT :limit
    """), {"pid": patron_id, "limit": limit}).fetchall()

    return [{
        "issue_id":    r.issue_id,
        "patron_id":   r.borrowernumber,
        "item_id":     r.itemnumber,
        "title":       r.title,
        "author":      r.author,
        "isbn":        r.isbn,
        "issue_date":  r.issuedate,
        "return_date": r.returndate,
    } for r in rows]


@router.get("/{patron_id}/holds", response_model=list[Hold], summary="Active holds / reservations")
def get_holds(patron_id: int, conn=Depends(db_conn)):
    rows = conn.execute(text("""
        SELECT r.reserve_id, r.borrowernumber, r.biblionumber,
               b.title, b.author,
               GROUP_CONCAT(DISTINCT bi.isbn SEPARATOR ', ') AS isbn,
               r.reservedate, r.expirationdate, r.priority, r.found,
               r.branchcode
        FROM reserves r
        JOIN biblio b ON b.biblionumber = r.biblionumber
        LEFT JOIN biblioitems bi ON bi.biblionumber = b.biblionumber
        WHERE r.borrowernumber = :pid
        GROUP BY r.reserve_id
        ORDER BY r.priority ASC
    """), {"pid": patron_id}).fetchall()

    status_map = {"W": "waiting", "T": "in_transit", "F": "fulfilled", None: "pending"}
    return [{
        "reserve_id":       r.reserve_id,
        "patron_id":        r.borrowernumber,
        "biblio_id":        r.biblionumber,
        "title":            r.title,
        "author":           r.author,
        "isbn":             r.isbn,
        "reserve_date":     r.reservedate,
        "expiration_date":  r.expirationdate,
        "priority":         r.priority,
        "status":           status_map.get(r.found, r.found),
        "pickup_library_id": r.branchcode,
    } for r in rows]


@router.get("/{patron_id}/fines", response_model=list[Fine], summary="Outstanding fines and fees")
def get_fines(
    patron_id:    int,
    outstanding_only: bool = Query(True, description="Only show unpaid fines"),
    conn=Depends(db_conn),
):
    where = "WHERE al.borrowernumber = :pid"
    if outstanding_only:
        where += " AND al.amountoutstanding > 0"

    rows = conn.execute(text(f"""
        SELECT al.accountlines_id, al.borrowernumber, al.amount,
               al.amountoutstanding, al.debit_type_code,
               al.description, al.date, al.issue_id
        FROM accountlines al
        {where}
        ORDER BY al.date DESC
    """), {"pid": patron_id}).fetchall()

    return [{
        "accountlines_id":  r.accountlines_id,
        "patron_id":        r.borrowernumber,
        "amount":           float(r.amount) if r.amount else 0.0,
        "amountoutstanding": float(r.amountoutstanding) if r.amountoutstanding else 0.0,
        "debit_type_code":  r.debit_type_code,
        "description":      r.description,
        "date":             r.date,
        "issue_id":         r.issue_id,
    } for r in rows]


@router.get("/{patron_id}/bookings", response_model=list[Booking], summary="Item / room bookings")
def get_bookings(patron_id: int, conn=Depends(db_conn)):
    rows = conn.execute(text("""
        SELECT bk.booking_id, bk.patron_id, bk.biblio_id, bk.item_id,
               b.title, bk.start_date, bk.end_date,
               NULL AS pickup_library_id, NULL AS status, NULL AS creation_date
        FROM bookings bk
        LEFT JOIN biblio b ON b.biblionumber = bk.biblio_id
        WHERE bk.patron_id = :pid
        ORDER BY bk.start_date DESC
    """), {"pid": patron_id}).fetchall()

    return [{
        "booking_id":        r.booking_id,
        "patron_id":         r.patron_id,
        "biblio_id":         r.biblio_id,
        "item_id":           r.item_id,
        "title":             r.title,
        "start_date":        r.start_date,
        "end_date":          r.end_date,
        "pickup_library_id": r.pickup_library_id,
        "status":            r.status,
        "creation_date":     r.creation_date,
    } for r in rows]
