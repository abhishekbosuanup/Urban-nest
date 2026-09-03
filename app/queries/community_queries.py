def reviews_for_property(db, property_id):
    with db.cursor() as cur:
        cur.execute("""SELECT r.*, u.name FROM REVIEW r JOIN USER u ON u.user_id=r.renter_id
                       WHERE r.property_id=%s ORDER BY r.created_at DESC""", (property_id,)); return cur.fetchall()


def add_review(db, property_id, renter_id, rating, comment):
    with db.cursor() as cur:
        cur.execute("INSERT INTO REVIEW (property_id,renter_id,rating,comment) VALUES (%s,%s,%s,%s)", (property_id,renter_id,rating,comment)); db.commit()


def roommate_listings(db, city=None, max_rent=None, gender=None):
    sql="""SELECT r.*, p.title,p.city,p.address,u.name AS poster_name FROM ROOMMATE r JOIN PROPERTY p ON p.property_id=r.property_id
           JOIN USER u ON u.user_id=r.renter_id WHERE r.status='open'"""; args=[]
    if city: sql += " AND p.city=%s"; args.append(city)
    if max_rent: sql += " AND r.rent_per_seat<=%s"; args.append(max_rent)
    if gender: sql += " AND r.gender_preference=%s"; args.append(gender)
    sql += " ORDER BY r.created_at DESC"
    with db.cursor() as cur: cur.execute(sql,tuple(args)); return cur.fetchall()


def create_roommate(db, property_id, renter_id, rent, gender, description):
    with db.cursor() as cur:
        cur.execute("INSERT INTO ROOMMATE (property_id,renter_id,rent_per_seat,gender_preference,description,status) VALUES (%s,%s,%s,%s,%s,'open')",(property_id,renter_id,rent,gender,description)); db.commit()


def notifications(db, user_id):
    with db.cursor() as cur: cur.execute("SELECT * FROM NOTIFICATION WHERE user_id=%s ORDER BY created_at DESC",(user_id,)); return cur.fetchall()


def emergency_contacts(db, city=None):
    with db.cursor() as cur:
        if city: cur.execute("SELECT * FROM EMERGENCY_CONTACT WHERE city=%s OR city='All cities' ORDER BY type,name",(city,))
        else: cur.execute("SELECT * FROM EMERGENCY_CONTACT ORDER BY city,type,name")
        return cur.fetchall()

def create_notification(db, user_id, message):
    with db.cursor() as cur:
        cur.execute(
            "INSERT INTO NOTIFICATION (user_id, message) VALUES (%s, %s)",
            (user_id, message),
        )
    db.commit()


def unread_notifications(db, user_id):
    with db.cursor() as cur:
        cur.execute(
            """SELECT notification_id, message, created_at
               FROM NOTIFICATION
               WHERE user_id=%s AND is_read=FALSE
               ORDER BY created_at DESC""",
            (user_id,),
        )
        return cur.fetchall()


def mark_notification_read(db, notification_id, user_id):
    with db.cursor() as cur:
        cur.execute(
            """UPDATE NOTIFICATION
               SET is_read=TRUE
               WHERE notification_id=%s AND user_id=%s""",
            (notification_id, user_id),
        )
        updated = cur.rowcount
    db.commit()
    return updated
def maintenance_properties_for_renter(db, renter_id):
    with db.cursor() as cur:
        cur.execute(
            """SELECT DISTINCT p.property_id, p.title, p.city
               FROM PROPERTY p
               JOIN BOOKING b ON b.property_id=p.property_id
               WHERE b.renter_id=%s
                 AND b.status IN ('approved', 'confirmed')
               ORDER BY p.title""",
            (renter_id,),
        )
        return cur.fetchall()


def create_maintenance_request(
    db, renter_id, property_id, issue, category, priority, description
):
    with db.cursor() as cur:
        cur.execute(
            """SELECT p.landlord_id
               FROM PROPERTY p
               JOIN BOOKING b ON b.property_id=p.property_id
               WHERE p.property_id=%s
                 AND b.renter_id=%s
                 AND b.status IN ('approved', 'confirmed')
               LIMIT 1""",
            (property_id, renter_id),
        )
        property_row = cur.fetchone()
        if not property_row:
            return None

        cur.execute(
            """INSERT INTO MAINTENANCE_REQ
               (renter_id, property_id, issue, category, priority, description)
               VALUES (%s, %s, %s, %s, %s, %s)""",
            (renter_id, property_id, issue, category, priority, description),
        )
        request_id = cur.lastrowid
    db.commit()

    return {
        "request_id": request_id,
        "landlord_id": property_row["landlord_id"],
    }


def renter_maintenance_requests(db, renter_id):
    with db.cursor() as cur:
        cur.execute(
            """SELECT m.*, p.title, p.city
               FROM MAINTENANCE_REQ m
               JOIN PROPERTY p ON p.property_id=m.property_id
               WHERE m.renter_id=%s
               ORDER BY m.created_at DESC""",
            (renter_id,),
        )
        return cur.fetchall()


def landlord_maintenance_requests(db, landlord_id):
    with db.cursor() as cur:
        cur.execute(
            """SELECT m.*, p.title, p.city, u.name AS renter_name, u.phone AS renter_phone
               FROM MAINTENANCE_REQ m
               JOIN PROPERTY p ON p.property_id=m.property_id
               JOIN USER u ON u.user_id=m.renter_id
               WHERE p.landlord_id=%s
               ORDER BY m.created_at DESC""",
            (landlord_id,),
        )
        return cur.fetchall()


def update_maintenance_request(
    db, request_id, landlord_id, status, technician_name, repair_cost
):
    with db.cursor() as cur:
        cur.execute(
            """SELECT m.renter_id, m.issue, p.title
               FROM MAINTENANCE_REQ m
               JOIN PROPERTY p ON p.property_id=m.property_id
               WHERE m.request_id=%s AND p.landlord_id=%s""",
            (request_id, landlord_id),
        )
        request_row = cur.fetchone()
        if not request_row:
            return None

        cur.execute(
            """UPDATE MAINTENANCE_REQ
               SET status=%s, technician_name=%s, repair_cost=%s
               WHERE request_id=%s""",
            (status, technician_name or None, repair_cost, request_id),
        )
    db.commit()
    return request_row
def all_maintenance_requests(db):
    with db.cursor() as cur:
        cur.execute(
            """SELECT m.*, p.title, p.city, u.name AS renter_name, u.phone AS renter_phone
               FROM MAINTENANCE_REQ m
               JOIN PROPERTY p ON p.property_id=m.property_id
               JOIN USER u ON u.user_id=m.renter_id
               ORDER BY m.created_at DESC"""
        )
        return cur.fetchall()


def update_maintenance_request_as_admin(
    db, request_id, status, technician_name, repair_cost
):
    with db.cursor() as cur:
        cur.execute(
            """SELECT m.renter_id, m.issue, p.title
               FROM MAINTENANCE_REQ m
               JOIN PROPERTY p ON p.property_id=m.property_id
               WHERE m.request_id=%s""",
            (request_id,),
        )
        request_row = cur.fetchone()
        if not request_row:
            return None

        cur.execute(
            """UPDATE MAINTENANCE_REQ
               SET status=%s, technician_name=%s, repair_cost=%s
               WHERE request_id=%s""",
            (status, technician_name or None, repair_cost, request_id),
        )
    db.commit()
    return request_row


# ─── Reviews ──────────────────────────────────────────────────────────────────

def get_review_by_renter(db, property_id, renter_id):
    """Return the renter's existing review for a property, or None."""
    with db.cursor() as cur:
        cur.execute(
            "SELECT * FROM REVIEW WHERE property_id=%s AND renter_id=%s",
            (property_id, renter_id),
        )
        return cur.fetchone()


def update_review(db, review_id, renter_id, rating, comment):
    """Update the renter's own review. Returns rowcount (0 if not owner)."""
    with db.cursor() as cur:
        cur.execute(
            "UPDATE REVIEW SET rating=%s, comment=%s WHERE review_id=%s AND renter_id=%s",
            (rating, comment, review_id, renter_id),
        )
        updated = cur.rowcount
    db.commit()
    return updated


def delete_review(db, review_id, renter_id):
    """Delete the renter's own review. Returns rowcount (0 if not owner)."""
    with db.cursor() as cur:
        cur.execute(
            "DELETE FROM REVIEW WHERE review_id=%s AND renter_id=%s",
            (review_id, renter_id),
        )
        deleted = cur.rowcount
    db.commit()
    return deleted


# ─── Roommate Matching ────────────────────────────────────────────────────────

def get_roommate_listing(db, listing_id):
    """Return a single roommate listing with property and poster details."""
    with db.cursor() as cur:
        cur.execute(
            """SELECT r.*, p.title, p.city, p.address, p.bedrooms, p.washrooms, p.price,
                      u.name AS poster_name, u.phone AS poster_phone, u.email AS poster_email
               FROM ROOMMATE r
               JOIN PROPERTY p ON p.property_id = r.property_id
               JOIN USER u ON u.user_id = r.renter_id
               WHERE r.listing_id = %s""",
            (listing_id,),
        )
        return cur.fetchone()


def available_properties_for_dropdown(db):
    """Return all available properties for the roommate post-form dropdown."""
    with db.cursor() as cur:
        cur.execute(
            "SELECT property_id, title, city FROM PROPERTY WHERE status='available' ORDER BY title"
        )
        return cur.fetchall()


def update_roommate_status(db, listing_id, renter_id, status):
    """Open or close a roommate listing. Returns rowcount (0 if not owner)."""
    with db.cursor() as cur:
        cur.execute(
            "UPDATE ROOMMATE SET status=%s WHERE listing_id=%s AND renter_id=%s",
            (status, listing_id, renter_id),
        )
        updated = cur.rowcount
    db.commit()
    return updated


def delete_roommate_listing(db, listing_id, renter_id):
    """Delete a roommate listing owned by this renter."""
    with db.cursor() as cur:
        cur.execute(
            "DELETE FROM ROOMMATE WHERE listing_id=%s AND renter_id=%s",
            (listing_id, renter_id),
        )
        deleted = cur.rowcount
    db.commit()
    return deleted


def my_roommate_listings(db, renter_id):
    """Return all roommate listings (open and closed) posted by this renter."""
    with db.cursor() as cur:
        cur.execute(
            """SELECT r.*, p.title, p.city
               FROM ROOMMATE r
               JOIN PROPERTY p ON p.property_id = r.property_id
               WHERE r.renter_id = %s
               ORDER BY r.created_at DESC""",
            (renter_id,),
        )
        return cur.fetchall()