from typing import Optional
from pydantic import BaseModel
from datetime import datetime, date


# ── Patron ────────────────────────────────────────────────────────────────────

class Patron(BaseModel):
    patron_id: int
    cardnumber: Optional[str]
    surname: Optional[str]
    firstname: Optional[str]
    email: Optional[str]
    phone: Optional[str]
    address: Optional[str]
    city: Optional[str]
    category_id: Optional[str]
    library_id: Optional[str]
    expiry_date: Optional[date]
    date_enrolled: Optional[date]
    login_attempts: Optional[int]

    class Config:
        from_attributes = True


# ── Checkout (current issue) ───────────────────────────────────────────────────

class Checkout(BaseModel):
    issue_id: int
    patron_id: int
    item_id: int
    biblio_id: Optional[int]
    title: Optional[str]
    author: Optional[str]
    isbn: Optional[str]
    barcode: Optional[str]
    date_due: Optional[datetime]
    issue_date: Optional[datetime]
    renewals_count: Optional[int]
    auto_renew: Optional[bool]
    overdue: Optional[bool]

    class Config:
        from_attributes = True


# ── Checkout History ───────────────────────────────────────────────────────────

class CheckoutHistory(BaseModel):
    issue_id: int
    patron_id: int
    item_id: int
    title: Optional[str]
    author: Optional[str]
    isbn: Optional[str]
    issue_date: Optional[datetime]
    return_date: Optional[datetime]

    class Config:
        from_attributes = True


# ── Hold / Reservation ─────────────────────────────────────────────────────────

class Hold(BaseModel):
    reserve_id: int
    patron_id: int
    biblio_id: Optional[int]
    title: Optional[str]
    author: Optional[str]
    isbn: Optional[str]
    reserve_date: Optional[datetime]
    expiration_date: Optional[date]
    priority: Optional[int]
    status: Optional[str]
    pickup_library_id: Optional[str]

    class Config:
        from_attributes = True


# ── Fine / Account Line ────────────────────────────────────────────────────────

class Fine(BaseModel):
    accountlines_id: int
    patron_id: int
    amount: Optional[float]
    amountoutstanding: Optional[float]
    debit_type_code: Optional[str]
    description: Optional[str]
    date: Optional[datetime]
    issue_id: Optional[int]

    class Config:
        from_attributes = True


# ── Booking ────────────────────────────────────────────────────────────────────

class Booking(BaseModel):
    booking_id: int
    patron_id: int
    biblio_id: Optional[int]
    item_id: Optional[int]
    title: Optional[str]
    start_date: Optional[datetime]
    end_date: Optional[datetime]
    pickup_library_id: Optional[str]
    status: Optional[str]
    creation_date: Optional[datetime]

    class Config:
        from_attributes = True


# ── Catalog / Biblio ───────────────────────────────────────────────────────────

class BiblioBrief(BaseModel):
    biblio_id: int
    title: Optional[str]
    author: Optional[str]
    isbn: Optional[str]
    publisher: Optional[str]
    year: Optional[str]
    itemtype: Optional[str]
    total_items: Optional[int]
    available_items: Optional[int]

    class Config:
        from_attributes = True


class BiblioDetail(BiblioBrief):
    edition: Optional[str]
    language: Optional[str]
    notes: Optional[str]
    items: Optional[list] = []

    class Config:
        from_attributes = True


class ItemAvailability(BaseModel):
    item_id: int
    barcode: Optional[str]
    library_id: Optional[str]
    location: Optional[str]
    callnumber: Optional[str]
    itemtype: Optional[str]
    status: str          # "available" | "checked_out" | "on_hold" | "lost" | "withdrawn"
    due_date: Optional[datetime]

    class Config:
        from_attributes = True


# ── Library ────────────────────────────────────────────────────────────────────

class LibraryInfo(BaseModel):
    library_id: str
    name: Optional[str]
    address1: Optional[str]
    address2: Optional[str]
    city: Optional[str]
    phone: Optional[str]
    email: Optional[str]
    url: Optional[str]

    class Config:
        from_attributes = True


class LibraryStats(BaseModel):
    total_patrons: int
    total_biblios: int
    total_items: int
    items_checked_out: int
    active_holds: int
    active_bookings: int
    total_fines_outstanding: float

    class Config:
        from_attributes = True


# ── Generic ────────────────────────────────────────────────────────────────────

class PaginatedResponse(BaseModel):
    total: int
    page: int
    per_page: int
    data: list
