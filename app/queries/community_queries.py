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
