import os
from contextlib import contextmanager
from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from fastapi.templating import Jinja2Templates
from app.database import DatabaseUnavailableError, get_db
from app.auth import current_user, hash_password, set_session, verify_password
from app.dependencies import require_roles
from app.queries import user_queries, property_queries, booking_queries, community_queries

app = FastAPI(title="UrbanNest")
app.add_middleware(SessionMiddleware, secret_key=os.getenv("SESSION_SECRET", "development-only-secret"))
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")

@contextmanager
def db_connection():
    db = get_db()
    try: yield db
    finally: db.close()

def page(request, name, **context):
    return templates.TemplateResponse(request, name, {"user": current_user(request), **context})

def go(path): return RedirectResponse(path, status_code=303)

@app.exception_handler(DatabaseUnavailableError)
def database_unavailable(request: Request, exc: DatabaseUnavailableError):
    return templates.TemplateResponse(request, "database_error.html", {"user": current_user(request)}, status_code=503)

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    with db_connection() as db: properties=property_queries.search_properties(db)
    return page(request,"home.html",properties=properties[:6])

@app.get("/register")
def register_page(request: Request): return page(request,"auth.html",mode="register")

@app.post("/register")
def register(request: Request, name: str=Form(...), email: str=Form(...), password: str=Form(...), phone: str=Form(""), nid_no: str=Form(""), role: str=Form("renter")):
    if role not in {"renter","landlord"}: return go("/register?error=Invalid+role")
    with db_connection() as db:
        if user_queries.get_user_by_email(db,email): return go("/register?error=Email+already+exists")
        user_id=user_queries.create_user(db,name,email,hash_password(password),phone,nid_no,role)
        set_session(request,{"user_id":user_id,"name":name,"role":role})
    return go("/dashboard")

@app.get("/login")
def login_page(request: Request): return page(request,"auth.html",mode="login")

@app.post("/login")
def login(request: Request, email: str=Form(...), password: str=Form(...)):
    with db_connection() as db: user=user_queries.get_user_by_email(db,email)
    if not user or not verify_password(password,user["password_hash"]): return go("/login?error=Invalid+email+or+password")
    set_session(request,user); return go("/dashboard")

@app.post("/logout")
def logout(request: Request): request.session.clear(); return go("/")

@app.get("/dashboard")
def dashboard(request: Request):
    user=require_roles(request)
    with db_connection() as db:
        if user["role"]=="landlord": return page(request,"dashboard.html",kind="Landlord",properties=property_queries.search_properties(db,landlord_id=user["id"]),bookings=booking_queries.landlord_bookings(db,user["id"]))
        if user["role"]=="admin": return page(request,"admin.html",users=user_queries.all_users(db),properties=property_queries.search_properties(db))
        return page(request,"dashboard.html",kind="Renter",properties=[],bookings=booking_queries.renter_bookings(db,user["id"]))

@app.get("/properties")
def properties(request: Request, city: str|None=None, min_price: int|None=None, max_price: int|None=None, bedrooms: int|None=None, amenity: str|None=None):
    with db_connection() as db: rows=property_queries.search_properties(db,city,min_price,max_price,bedrooms,amenity)
    return page(request,"properties.html",properties=rows)

@app.get("/properties/new")
def property_form(request: Request): require_roles(request,"landlord"); return page(request,"property_form.html")

@app.post("/properties")
def create_property(request: Request, title: str=Form(...), description: str=Form(""), address: str=Form(...), city: str=Form(...), price: int=Form(...), bedrooms: int=Form(...), washrooms: int=Form(1), balconies: int=Form(0), size_sqft: int=Form(0), floor_no: int=Form(0), amenities: str=Form("")):
    user=require_roles(request,"landlord")
    data=locals(); data["amenities"]=[a.strip() for a in amenities.split(",")]
    with db_connection() as db: prop_id=property_queries.create_property(db,user["id"],data)
    return go(f"/properties/{prop_id}")

@app.get("/properties/{property_id}/edit")
def edit_property_page(request: Request, property_id: int):
    user=require_roles(request,"landlord")
    with db_connection() as db: prop=property_queries.get_property(db,property_id)
    if not prop or prop["landlord_id"] != user["id"]: return go("/dashboard")
    return page(request,"property_form.html",property=prop)

@app.post("/properties/{property_id}/edit")
def edit_property(request: Request, property_id: int, title: str=Form(...), description: str=Form(""), address: str=Form(...), city: str=Form(...), price: int=Form(...), bedrooms: int=Form(...), washrooms: int=Form(1), balconies: int=Form(0), size_sqft: int=Form(0), floor_no: int=Form(0), amenities: str=Form("")):
    user=require_roles(request,"landlord")
    data=locals(); data["amenities"]=[a.strip() for a in amenities.split(",")]
    with db_connection() as db: property_queries.update_property(db,property_id,user["id"],data)
    return go(f"/properties/{property_id}")

@app.get("/properties/{property_id}")
def property_detail(request: Request, property_id: int, review_error: str|None=None):
    user = current_user(request)
    with db_connection() as db:
        prop = property_queries.get_property(db, property_id)
        reviews = community_queries.reviews_for_property(db, property_id)
        my_review = (
            community_queries.get_review_by_renter(db, property_id, user["id"])
            if user and user["role"] == "renter" else None
        )
    if not prop: return go("/properties")
    return page(request, "property_detail.html", property=prop, reviews=reviews,
                my_review=my_review, review_error=review_error)

@app.post("/properties/{property_id}/delete")
def delete_property(request: Request, property_id: int):
    user=require_roles(request,"landlord")
    with db_connection() as db: property_queries.delete_property(db,property_id,user["id"])
    return go("/dashboard")

@app.post("/properties/{property_id}/reviews")
def review(request: Request, property_id: int, rating: int=Form(...), comment: str=Form(...)):
    user = require_roles(request, "renter")
    with db_connection() as db:
        if community_queries.get_review_by_renter(db, property_id, user["id"]):
            return go(f"/properties/{property_id}?review_error=You+have+already+reviewed+this+property.+Edit+your+existing+review+below.")
        community_queries.add_review(db, property_id, user["id"], rating, comment)
    return go(f"/properties/{property_id}")


@app.post("/properties/{property_id}/reviews/{review_id}/edit")
def edit_review(request: Request, property_id: int, review_id: int, rating: int=Form(...), comment: str=Form(...)):
    user = require_roles(request, "renter")
    with db_connection() as db:
        community_queries.update_review(db, review_id, user["id"], rating, comment)
    return go(f"/properties/{property_id}")


@app.post("/properties/{property_id}/reviews/{review_id}/delete")
def delete_review_route(request: Request, property_id: int, review_id: int):
    user = require_roles(request, "renter")
    with db_connection() as db:
        community_queries.delete_review(db, review_id, user["id"])
    return go(f"/properties/{property_id}")

@app.post("/bookings")
def book(request: Request, property_id: int=Form(...), start_date: str=Form(...), end_date: str=Form(...), notes: str=Form("")):
    user=require_roles(request,"renter")
    with db_connection() as db: booking_queries.create_booking(db,property_id,user["id"],start_date,end_date,notes)
    return go("/dashboard")

@app.post("/bookings/{booking_id}/{decision}")
def booking_decision(request: Request, booking_id: int, decision: str):
    user=require_roles(request,"landlord")
    with db_connection() as db: booking_queries.decide_booking(db,booking_id,user["id"],decision=="approve")
    return go("/dashboard")

@app.post("/payments/{lease_id}/process")
def process_payment(
    request: Request,
    lease_id: int,
    outcome: str = Form(...),
):
    user = require_roles(request, "renter")

    if outcome not in {"completed", "failed"}:
        return go("/dashboard")

    with db_connection() as db:
        booking_queries.process_tenant_payment(
            db, lease_id, user["id"], outcome
        )

    return go("/dashboard")


@app.get("/payments/{lease_id}/invoice")
def download_invoice(request: Request, lease_id: int):
    user = require_roles(request, "renter")

    with db_connection() as db:
        invoice = booking_queries.invoice_for_renter(
            db, lease_id, user["id"]
        )

    if not invoice:
        return go("/dashboard")

    return templates.TemplateResponse(
        request,
        "invoice.html",
        {"user": current_user(request), "invoice": invoice},
        headers={
            "Content-Disposition":
                f'attachment; filename="UrbanNest-invoice-{lease_id}.html"'
        },
    )

@app.get("/roommates")
def roommates(request: Request, city: str|None=None, max_rent: int|None=None, gender: str|None=None):
    user = current_user(request)
    with db_connection() as db:
        listings = community_queries.roommate_listings(db, city, max_rent, gender)
        my_listings = []
        available_properties = []
        if user and user["role"] == "renter":
            my_listings = community_queries.my_roommate_listings(db, user["id"])
            available_properties = community_queries.available_properties_for_dropdown(db)
    return page(request, "roommates.html", listings=listings, my_listings=my_listings,
                available_properties=available_properties, city=city, max_rent=max_rent, gender=gender)


@app.post("/roommates")
def post_roommate(request: Request, property_id: int=Form(...), rent_per_seat: int=Form(...), gender_preference: str=Form(...), description: str=Form("")):
    user = require_roles(request, "renter")
    with db_connection() as db:
        community_queries.create_roommate(db, property_id, user["id"], rent_per_seat, gender_preference, description)
    return go("/roommates")


@app.get("/roommates/{listing_id}")
def roommate_detail(request: Request, listing_id: int):
    with db_connection() as db:
        listing = community_queries.get_roommate_listing(db, listing_id)
    if not listing:
        return go("/roommates")
    return page(request, "roommate_detail.html", listing=listing)


@app.post("/roommates/{listing_id}/status")
def roommate_status(request: Request, listing_id: int, status: str=Form(...)):
    user = require_roles(request, "renter")
    if status not in {"open", "closed"}:
        return go("/roommates")
    with db_connection() as db:
        community_queries.update_roommate_status(db, listing_id, user["id"], status)
    return go("/roommates")


@app.post("/roommates/{listing_id}/delete")
def delete_roommate(request: Request, listing_id: int):
    user = require_roles(request, "renter")
    with db_connection() as db:
        community_queries.delete_roommate_listing(db, listing_id, user["id"])
    return go("/roommates")

@app.get("/notifications")
def notifications(request: Request):
    user=require_roles(request)
    with db_connection() as db: rows=community_queries.notifications(db,user["id"])
    return page(request,"notifications.html",notifications=rows)
@app.get("/api/notifications/unread")
def unread_notification_api(request: Request):
    user = require_roles(request)
    with db_connection() as db:
        rows = community_queries.unread_notifications(db, user["id"])
    return {"count": len(rows), "notifications": rows}


@app.post("/api/notifications/{notification_id}/read")
def read_notification(request: Request, notification_id: int):
    user = require_roles(request)
    with db_connection() as db:
        updated = community_queries.mark_notification_read(
            db, notification_id, user["id"]
        )
    return {"updated": bool(updated)}
@app.get("/maintenance")
def maintenance_page(request: Request):
    user = require_roles(request)
    properties = []

    with db_connection() as db:
        if user["role"] == "renter":
            properties = community_queries.maintenance_properties_for_renter(
                db, user["id"]
            )
            requests = community_queries.renter_maintenance_requests(
                db, user["id"]
            )
        elif user["role"] == "landlord":
            requests = community_queries.landlord_maintenance_requests(
                db, user["id"]
            )
        else:
            requests = community_queries.all_maintenance_requests(db)

    return page(
        request,
        "maintenance.html",
        kind=user["role"],
        properties=properties,
        requests=requests,
    )


@app.post("/maintenance")
def submit_maintenance_request(
    request: Request,
    property_id: int = Form(...),
    issue: str = Form(...),
    category: str = Form(...),
    priority: str = Form(...),
    description: str = Form(""),
):
    user = require_roles(request, "renter")

    if priority not in {"low", "medium", "high", "urgent"}:
        return go("/maintenance")

    with db_connection() as db:
        result = community_queries.create_maintenance_request(
            db,
            user["id"],
            property_id,
            issue,
            category,
            priority,
            description,
        )
        if result:
            community_queries.create_notification(
                db,
                result["landlord_id"],
                f"New {priority} maintenance request: {issue}.",
            )

    return go("/maintenance")


@app.post("/maintenance/{request_id}/status")
def update_maintenance_status(
    request: Request,
    request_id: int,
    status: str = Form(...),
    technician_name: str = Form(""),
    repair_cost: str = Form(""),
):
    user = require_roles(request, "landlord", "admin")

    if status not in {"pending", "in_progress", "resolved"}:
        return go("/maintenance")

    try:
        cost = float(repair_cost) if repair_cost.strip() else None
    except ValueError:
        return go("/maintenance")

    with db_connection() as db:
        if user["role"] == "admin":
            request_row = community_queries.update_maintenance_request_as_admin(
                db, request_id, status, technician_name, cost
            )
        else:
            request_row = community_queries.update_maintenance_request(
                db, request_id, user["id"], status, technician_name, cost
            )

        if request_row:
            community_queries.create_notification(
                db,
                request_row["renter_id"],
                f"Maintenance request for {request_row['title']} is now "
                f"{status.replace('_', ' ')}.",
            )

    return go("/maintenance")

@app.get("/emergency")
def emergency(request: Request, city: str|None=None):
    with db_connection() as db: contacts=community_queries.emergency_contacts(db,city)
    return page(request,"emergency.html",contacts=contacts)

# ─── Lease Agreement ──────────────────────────────────────────────────────────

@app.get("/leases/{lease_id}")
def view_lease(request: Request, lease_id: int, edit: str | None = None):
    user = require_roles(request)
    with db_connection() as db:
        if user["role"] == "renter":
            lease = booking_queries.get_lease_for_renter(db, lease_id, user["id"])
        elif user["role"] == "landlord":
            lease = booking_queries.get_lease_for_landlord(db, lease_id, user["id"])
        else:
            # admin can see any lease via landlord path without ownership check
            lease = booking_queries.get_lease_for_landlord(db, lease_id, user["id"])
            if not lease:
                # fallback: try without ownership filter for admin
                from app.queries.booking_queries import _lease_base_sql
                with db.cursor() as cur:
                    cur.execute(_lease_base_sql() + " WHERE l.lease_id=%s", (lease_id,))
                    lease = cur.fetchone()
    if not lease:
        return go("/dashboard")
    landlord_edit = (user["role"] in {"landlord", "admin"} and edit == "1"
                     and (lease.get("payment_status") != "completed"))
    return page(request, "lease.html", lease=lease, landlord_edit=landlord_edit)


@app.post("/leases/{lease_id}/edit")
def edit_lease_terms(
    request: Request,
    lease_id: int,
    notice_period: str = Form(""),
    conditions: str = Form(""),
):
    user = require_roles(request, "landlord", "admin")
    with db_connection() as db:
        booking_queries.update_lease_terms(
            db, lease_id, user["id"], notice_period.strip(), conditions.strip()
        )
    return go(f"/leases/{lease_id}")

# ─── Admin ────────────────────────────────────────────────────────────────────

@app.post("/admin/properties/{property_id}/status")
def moderate_property(request: Request, property_id:int, status:str=Form(...)):
    require_roles(request,"admin")
    with db_connection() as db: property_queries.set_property_status(db,property_id,status)
    return go("/dashboard")
