def create_booking(db, property_id, renter_id, start_date, end_date, notes):
    with db.cursor() as cur:
        cur.execute("""INSERT INTO BOOKING (property_id,renter_id,start_date,end_date,notes,status)
                       VALUES (%s,%s,%s,%s,%s,'pending')""", (property_id,renter_id,start_date,end_date,notes))
        db.commit(); return cur.lastrowid


def renter_bookings(db, renter_id):
    with db.cursor() as cur:
        cur.execute("""SELECT b.*, p.title, p.city, p.price, l.lease_id, pay.status AS payment_status
                       FROM BOOKING b JOIN PROPERTY p ON p.property_id=b.property_id
                       LEFT JOIN LEASE_AGREEMENT l ON l.booking_id=b.booking_id LEFT JOIN PAYMENT pay ON pay.lease_id=l.lease_id
                       WHERE b.renter_id=%s ORDER BY b.created_at DESC""", (renter_id,)); return cur.fetchall()


def landlord_bookings(db, landlord_id):
    with db.cursor() as cur:
        cur.execute("""SELECT b.*, p.title, p.price, u.name AS renter_name, u.phone AS renter_phone
                       FROM BOOKING b JOIN PROPERTY p ON p.property_id=b.property_id JOIN USER u ON u.user_id=b.renter_id
                       WHERE p.landlord_id=%s ORDER BY b.created_at DESC""", (landlord_id,)); return cur.fetchall()


def decide_booking(db, booking_id, landlord_id, approved):
    with db.cursor() as cur:
        cur.execute("""SELECT b.*, p.landlord_id, p.price FROM BOOKING b JOIN PROPERTY p ON p.property_id=b.property_id
                       WHERE b.booking_id=%s FOR UPDATE""", (booking_id,)); booking=cur.fetchone()
        if not booking or booking["landlord_id"] != landlord_id: return None
        status = 'approved' if approved else 'rejected'
        cur.execute("UPDATE BOOKING SET status=%s WHERE booking_id=%s", (status,booking_id))
        if approved:
            cur.execute("INSERT INTO LEASE_AGREEMENT (booking_id,start_date,end_date,notice_period,conditions) VALUES (%s,%s,%s,%s,%s)",
                        (booking_id,booking["start_date"],booking["end_date"],"30 days","Standard UrbanNest rental terms"))
            lease_id=cur.lastrowid
            cur.execute("INSERT INTO PAYMENT (lease_id,amount,status) VALUES (%s,%s,'unpaid')", (lease_id,booking["price"]))
            cur.execute("UPDATE PROPERTY SET status='rented' WHERE property_id=%s", (booking["property_id"],))
        cur.execute("INSERT INTO NOTIFICATION (user_id,message) VALUES (%s,%s)", (booking["renter_id"], f"Your rental request has been {status}."))
        db.commit(); return booking


def update_payment(db, lease_id, landlord_id, status):
    with db.cursor() as cur:
        cur.execute("""UPDATE PAYMENT pay JOIN LEASE_AGREEMENT l ON l.lease_id=pay.lease_id JOIN BOOKING b ON b.booking_id=l.booking_id
                       JOIN PROPERTY p ON p.property_id=b.property_id SET pay.status=%s WHERE pay.lease_id=%s AND p.landlord_id=%s""", (status,lease_id,landlord_id)); db.commit()
