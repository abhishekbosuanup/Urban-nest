def search_properties(db, city=None, min_price=None, max_price=None, bedrooms=None, amenity=None, landlord_id=None):
    sql = """SELECT p.property_id,p.landlord_id,p.title,p.address,p.city,p.status,p.price,p.description,
    p.bedrooms,p.washrooms,p.balconies,p.size_sqft,p.floor_no,u.name AS landlord_name,
    GROUP_CONCAT(a.name ORDER BY a.name SEPARATOR ', ') AS amenities,
    ROUND((SELECT AVG(rating) FROM REVIEW rv WHERE rv.property_id=p.property_id),1) AS avg_rating,
    (SELECT COUNT(*) FROM REVIEW rv WHERE rv.property_id=p.property_id) AS review_count
    FROM PROPERTY p JOIN USER u ON u.user_id=p.landlord_id
    LEFT JOIN AMENITY a ON a.property_id=p.property_id WHERE p.status='available'"""
    args = []
    if city:
        sql += " AND p.city=%s"
        args.append(city)
    if min_price:
        sql += " AND p.price>=%s"
        args.append(min_price)
    if max_price:
        sql += " AND p.price<=%s"
        args.append(max_price)
    if bedrooms:
        sql += " AND p.bedrooms>=%s"
        args.append(bedrooms)
    if landlord_id:
        sql += " AND p.landlord_id=%s"
        args.append(landlord_id)
    if amenity:
        sql += " AND EXISTS (SELECT 1 FROM AMENITY ax WHERE ax.property_id=p.property_id AND ax.name=%s)"
        args.append(amenity)
    sql += " GROUP BY p.property_id ORDER BY p.property_id DESC"
    with db.cursor() as cur:
        cur.execute(sql, tuple(args))
        return cur.fetchall()


def get_property(db, property_id):
    with db.cursor() as cur:
        cur.execute("""SELECT p.property_id,p.landlord_id,p.title,p.address,p.city,p.status,p.price,p.description,
        p.bedrooms,p.washrooms,p.balconies,p.size_sqft,p.floor_no,u.name AS landlord_name,u.phone AS landlord_phone,
        ROUND((SELECT AVG(rating) FROM REVIEW rv WHERE rv.property_id=p.property_id),1) AS avg_rating,
        (SELECT COUNT(*) FROM REVIEW rv WHERE rv.property_id=p.property_id) AS review_count
        FROM PROPERTY p JOIN USER u ON u.user_id=p.landlord_id WHERE p.property_id=%s""", (property_id,))
        prop = cur.fetchone()
        if prop:
            cur.execute(
                "SELECT name FROM AMENITY WHERE property_id=%s ORDER BY name", (property_id,))
            prop['amenities'] = [r['name'] for r in cur.fetchall()]
        return prop


def create_property(db, landlord_id, data):
    with db.cursor() as cur:
        cur.execute("""INSERT INTO PROPERTY (landlord_id,title,description,address,city,price,bedrooms,washrooms,balconies,size_sqft,floor_no,status)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'available')""",
                    (landlord_id, data['title'], data['description'], data['address'], data['city'], data['price'],
                     data['bedrooms'], data['washrooms'], data['balconies'], data['size_sqft'], data['floor_no']))
        pid = cur.lastrowid
        for name in data.get('amenities', []):
            if name.strip():
                cur.execute(
                    "INSERT INTO AMENITY (property_id,name) VALUES (%s,%s)", (pid, name.strip()))
        db.commit()
        return pid


def update_property(db, property_id, landlord_id, data):
    with db.cursor() as cur:
        cur.execute("""UPDATE PROPERTY SET title=%s,description=%s,address=%s,city=%s,price=%s,
                       bedrooms=%s,washrooms=%s,balconies=%s,size_sqft=%s,floor_no=%s
                       WHERE property_id=%s AND landlord_id=%s""",
                    (data['title'], data['description'], data['address'], data['city'], data['price'],
                     data['bedrooms'], data['washrooms'], data['balconies'], data['size_sqft'], data['floor_no'],
                     property_id, landlord_id))
        updated = cur.rowcount > 0
        if updated:
            cur.execute("DELETE FROM AMENITY WHERE property_id=%s",
                        (property_id,))
            for name in data.get('amenities', []):
                if name.strip():
                    cur.execute(
                        "INSERT INTO AMENITY (property_id,name) VALUES (%s,%s)", (property_id, name.strip()))
        db.commit()
        return updated


def set_property_status(db, property_id, status):
    with db.cursor() as cur:
        cur.execute("UPDATE PROPERTY SET status=%s WHERE property_id=%s",
                    ('hidden' if status == 'hidden' else status, property_id))
        db.commit()


def delete_property(db, property_id, landlord_id):
    with db.cursor() as cur:
        cur.execute("DELETE FROM PROPERTY WHERE property_id=%s AND landlord_id=%s",
                    (property_id, landlord_id))
        db.commit()
