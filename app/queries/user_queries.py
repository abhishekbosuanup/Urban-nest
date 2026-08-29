def get_user_by_email(db, email):
    with db.cursor() as cur:
        cur.execute(
            "SELECT user_id,name,email,password_hash,phone,role FROM USER WHERE email=%s", (email,))
        return cur.fetchone()


def create_user(db, name, email, password_hash, phone, nid_no, role):
    with db.cursor() as cur:
        cur.execute("INSERT INTO USER (name,email,password_hash,phone,nid_no,role) VALUES (%s,%s,%s,%s,%s,%s)",
                    (name, email, password_hash, phone, nid_no, role))
        db.commit()
        return cur.lastrowid


def all_users(db):
    with db.cursor() as cur:
        cur.execute(
            "SELECT user_id,name,email,phone,role FROM USER ORDER BY user_id DESC")
        return cur.fetchall()
