from uuid import uuid4


def create_booking(db, property_id, renter_id, start_date, end_date, notes):
    with db.cursor() as cur:
        cur.execute(
            """INSERT INTO BOOKING
               (property_id, renter_id, start_date, end_date, notes, status)
               VALUES (%s, %s, %s, %s, %s, 'pending')""",
            (property_id, renter_id, start_date, end_date, notes),
        )
        booking_id = cur.lastrowid
    db.commit()
    return booking_id


def renter_bookings(db, renter_id):
    with db.cursor() as cur:
        cur.execute(
            """SELECT b.*, p.title, p.city, p.price, l.lease_id,
                      pay.status AS payment_status,
                      pay.amount AS payment_amount,
                      pay.transaction_id,
                      pay.paid_at
               FROM BOOKING b
               JOIN PROPERTY p ON p.property_id=b.property_id
               LEFT JOIN LEASE_AGREEMENT l ON l.booking_id=b.booking_id
               LEFT JOIN PAYMENT pay ON pay.lease_id=l.lease_id
               WHERE b.renter_id=%s
               ORDER BY b.created_at DESC""",
            (renter_id,),
        )
        return cur.fetchall()


def landlord_bookings(db, landlord_id):
    with db.cursor() as cur:
        cur.execute(
            """SELECT b.*, p.title, p.price, u.name AS renter_name,
                      u.phone AS renter_phone, l.lease_id,
                      pay.status AS payment_status,
                      pay.amount AS payment_amount,
                      pay.transaction_id,
                      pay.paid_at
               FROM BOOKING b
               JOIN PROPERTY p ON p.property_id=b.property_id
               JOIN USER u ON u.user_id=b.renter_id
               LEFT JOIN LEASE_AGREEMENT l ON l.booking_id=b.booking_id
               LEFT JOIN PAYMENT pay ON pay.lease_id=l.lease_id
               WHERE p.landlord_id=%s
               ORDER BY b.created_at DESC""",
            (landlord_id,),
        )
        return cur.fetchall()


def decide_booking(db, booking_id, landlord_id, approved):
    with db.cursor() as cur:
        cur.execute(
            """SELECT b.*, p.landlord_id, p.price
               FROM BOOKING b
               JOIN PROPERTY p ON p.property_id=b.property_id
               WHERE b.booking_id=%s FOR UPDATE""",
            (booking_id,),
        )
        booking = cur.fetchone()

        if not booking or booking["landlord_id"] != landlord_id:
            return None

        status = "approved" if approved else "rejected"
        cur.execute(
            "UPDATE BOOKING SET status=%s WHERE booking_id=%s",
            (status, booking_id),
        )

        if approved:
            cur.execute(
                """INSERT INTO LEASE_AGREEMENT
                   (booking_id, start_date, end_date, notice_period, conditions)
                   VALUES (%s, %s, %s, %s, %s)""",
                (
                    booking_id,
                    booking["start_date"],
                    booking["end_date"],
                    "30 days",
                    "Standard UrbanNest rental terms",
                ),
            )
            lease_id = cur.lastrowid

            cur.execute(
                """INSERT INTO PAYMENT (lease_id, amount, status)
                   VALUES (%s, %s, 'pending')""",
                (lease_id, booking["price"]),
            )

            cur.execute(
                "UPDATE PROPERTY SET status='rented' WHERE property_id=%s",
                (booking["property_id"],),
            )

        cur.execute(
            "INSERT INTO NOTIFICATION (user_id, message) VALUES (%s, %s)",
            (
                booking["renter_id"],
                f"Your rental request has been {status}.",
            ),
        )
    db.commit()
    return booking


def process_tenant_payment(db, lease_id, renter_id, outcome):
    with db.cursor() as cur:
        cur.execute(
            """SELECT pay.payment_id, pay.amount, pay.status,
                      b.booking_id, b.renter_id, p.landlord_id, p.title
               FROM PAYMENT pay
               JOIN LEASE_AGREEMENT l ON l.lease_id=pay.lease_id
               JOIN BOOKING b ON b.booking_id=l.booking_id
               JOIN PROPERTY p ON p.property_id=b.property_id
               WHERE pay.lease_id=%s AND b.renter_id=%s
               FOR UPDATE""",
            (lease_id, renter_id),
        )
        payment = cur.fetchone()

        if not payment or payment["status"] == "completed":
            return None

        transaction_id = f"TXN-{uuid4().hex.upper()}"
        cur.execute(
            """UPDATE PAYMENT
               SET status=%s, transaction_id=%s,
                   paid_at=CASE WHEN %s='completed' THEN NOW() ELSE NULL END
               WHERE payment_id=%s""",
            (outcome, transaction_id, outcome, payment["payment_id"]),
        )

        if outcome == "completed":
            cur.execute(
                "UPDATE BOOKING SET status='confirmed' WHERE booking_id=%s",
                (payment["booking_id"],),
            )
            renter_message = (
                f"Payment completed for {payment['title']}. "
                f"Transaction ID: {transaction_id}."
            )
            landlord_message = (
                f"Payment received for {payment['title']}. "
                f"Transaction ID: {transaction_id}."
            )
        else:
            renter_message = (
                f"Payment failed for {payment['title']}. "
                "Please try the simulated payment again."
            )
            landlord_message = f"Payment failed for {payment['title']}."

        cur.execute(
            "INSERT INTO NOTIFICATION (user_id, message) VALUES (%s, %s)",
            (renter_id, renter_message),
        )
        cur.execute(
            "INSERT INTO NOTIFICATION (user_id, message) VALUES (%s, %s)",
            (payment["landlord_id"], landlord_message),
        )

    db.commit()
    payment["status"] = outcome
    payment["transaction_id"] = transaction_id
    return payment


def invoice_for_renter(db, lease_id, renter_id):
    with db.cursor() as cur:
        cur.execute(
            """SELECT pay.amount, pay.transaction_id, pay.paid_at,
                      p.title, p.address, p.city,
                      renter.name AS renter_name,
                      landlord.name AS landlord_name
               FROM PAYMENT pay
               JOIN LEASE_AGREEMENT l ON l.lease_id=pay.lease_id
               JOIN BOOKING b ON b.booking_id=l.booking_id
               JOIN PROPERTY p ON p.property_id=b.property_id
               JOIN USER renter ON renter.user_id=b.renter_id
               JOIN USER landlord ON landlord.user_id=p.landlord_id
               WHERE pay.lease_id=%s
                 AND b.renter_id=%s
                 AND pay.status='completed'""",
            (lease_id, renter_id),
        )
        return cur.fetchone()


# ─── Lease Agreement ─────────────────────────────────────────────────────────

def _lease_base_sql():
    return """
        SELECT l.lease_id, l.booking_id, l.start_date, l.end_date,
               l.notice_period, l.conditions,
               b.status AS booking_status, b.notes,
               p.property_id, p.title, p.address, p.city, p.price,
               renter.user_id  AS renter_id,
               renter.name     AS renter_name,
               renter.phone    AS renter_phone,
               renter.email    AS renter_email,
               landlord.user_id AS landlord_id,
               landlord.name    AS landlord_name,
               landlord.phone   AS landlord_phone,
               pay.payment_id, pay.amount AS payment_amount,
               pay.status       AS payment_status,
               pay.transaction_id,
               pay.paid_at
        FROM LEASE_AGREEMENT l
        JOIN BOOKING   b        ON b.booking_id   = l.booking_id
        JOIN PROPERTY  p        ON p.property_id  = b.property_id
        JOIN USER      renter   ON renter.user_id  = b.renter_id
        JOIN USER      landlord ON landlord.user_id = p.landlord_id
        LEFT JOIN PAYMENT pay   ON pay.lease_id   = l.lease_id
    """


def get_lease_for_renter(db, lease_id, renter_id):
    """Return lease data visible to the renter who holds it."""
    sql = _lease_base_sql() + " WHERE l.lease_id=%s AND b.renter_id=%s"
    with db.cursor() as cur:
        cur.execute(sql, (lease_id, renter_id))
        return cur.fetchone()


def get_lease_for_landlord(db, lease_id, landlord_id):
    """Return lease data visible to the landlord who owns the property."""
    sql = _lease_base_sql() + " WHERE l.lease_id=%s AND p.landlord_id=%s"
    with db.cursor() as cur:
        cur.execute(sql, (lease_id, landlord_id))
        return cur.fetchone()


def update_lease_terms(db, lease_id, landlord_id, notice_period, conditions):
    """Landlord updates notice_period and conditions. Returns rowcount."""
    with db.cursor() as cur:
        cur.execute(
            """UPDATE LEASE_AGREEMENT l
               JOIN BOOKING b   ON b.booking_id  = l.booking_id
               JOIN PROPERTY p  ON p.property_id = b.property_id
               SET l.notice_period=%s, l.conditions=%s
               WHERE l.lease_id=%s AND p.landlord_id=%s""",
            (notice_period or None, conditions or None, lease_id, landlord_id),
        )
        updated = cur.rowcount
    db.commit()
    return updated