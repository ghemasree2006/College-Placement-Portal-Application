from flask import Flask, render_template, request, redirect, session, flash
import sqlite3

app = Flask(__name__)
app.secret_key = "hello123"  # needed for session to work

# this function just opens the database
def opendb():
    con = sqlite3.connect("myportal.db")
    con.row_factory = sqlite3.Row
    return con

# creating all tables here
def make_tables():
    con = opendb()

    # admin table - only one admin, no registration for admin
    con.execute("""CREATE TABLE IF NOT EXISTS admin (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        password TEXT
    )""")

    # students who register on the site
    con.execute("""CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        username TEXT UNIQUE,
        password TEXT,
        email TEXT,
        phone TEXT,
        dept TEXT,
        cgpa TEXT,
        is_blocked INTEGER DEFAULT 0
    )""")

    # companies that come for placement
    con.execute("""CREATE TABLE IF NOT EXISTS companies (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        cname TEXT,
        username TEXT UNIQUE,
        password TEXT,
        hr TEXT,
        phone TEXT,
        email TEXT,
        website TEXT,
        about TEXT,
        status TEXT DEFAULT 'pending'
    )""")

    # placement drives posted by companies
    con.execute("""CREATE TABLE IF NOT EXISTS drives (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        cid INTEGER,
        dname TEXT,
        jobtitle TEXT,
        jdesc TEXT,
        eligibility TEXT,
        lastdate TEXT,
        salary TEXT,
        place TEXT,
        itype TEXT DEFAULT 'In-person',
        status TEXT DEFAULT 'pending'
    )""")

    # when student applies to a drive
    con.execute("""CREATE TABLE IF NOT EXISTS applied (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sid INTEGER,
        did INTEGER,
        applydate TEXT DEFAULT (DATE('now')),
        result TEXT DEFAULT 'applied',
        remarks TEXT DEFAULT 'None'
    )""")

    # check if admin already there, if not add default one
    x = con.execute("SELECT * FROM admin WHERE username='admin'").fetchone()
    if x == None:
        con.execute("INSERT INTO admin (username,password) VALUES ('admin','admin123')")

    con.commit()
    con.close()

make_tables()  # run when app starts


# just go to login page first
@app.route("/")
def index():
    return redirect("/login")


# LOGIN AND LOGOUT 

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":

        uname = request.form["username"]
        pwd = request.form["password"]
        role = request.form["role"]

        con = opendb()

        if role == "admin":
            res = con.execute("SELECT * FROM admin WHERE username=? AND password=?", (uname, pwd)).fetchone()
            if res:
                session["uid"] = res["id"]
                session["role"] = "admin"
                session["uname"] = res["username"]
                con.close()
                return redirect("/admin")
            else:
                flash("wrong password")
                con.close()
                return redirect("/login")

        if role == "student":
            res = con.execute("SELECT * FROM students WHERE username=? AND password=?", (uname, pwd)).fetchone()
            if res != None:
                # check if blocked
                if res["is_blocked"] == 1:
                    flash("your account is blocked by admin")
                    con.close()
                    return redirect("/login")
                session["uid"] = res["id"]
                session["role"] = "student"
                session["uname"] = res["name"]
                con.close()
                return redirect("/student")
            else:
                flash("username or password wrong")
                con.close()
                return redirect("/login")

        if role == "company":
            res = con.execute("SELECT * FROM companies WHERE username=? AND password=?", (uname, pwd)).fetchone()
            if res != None:
                if res["status"] == "pending":
                    flash("admin has not approved your account yet please wait")
                    con.close()
                    return redirect("/login")
                if res["status"] == "blacklisted":
                    flash("your company account has been blacklisted")
                    con.close()
                    return redirect("/login")
                session["uid"] = res["id"]
                session["role"] = "company"
                session["uname"] = res["cname"]
                con.close()
                return redirect("/company")
            else:
                flash("username or password wrong")
                con.close()
                return redirect("/login")

    # GET requests  to show the page
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


#STUDENT REGISTER

@app.route("/register/student", methods=["GET","POST"])
def reg_student():
    if request.method == "POST":
        con = opendb()

        # checks username already taken or not
        already = con.execute("SELECT * FROM students WHERE username=?", (request.form["username"],)).fetchone()
        if already:
            flash("that username is taken try another one")
            con.close()
            return redirect("/register/student")

        n = request.form["name"]
        u = request.form["username"]
        p = request.form["password"]
        e = request.form["email"]
        ph = request.form["phone"]
        d = request.form["dept"]
        c = request.form["cgpa"]

        con.execute("INSERT INTO students (name,username,password,email,phone,dept,cgpa) VALUES (?,?,?,?,?,?,?)",
                    (n, u, p, e, ph, d, c))
        con.commit()
        con.close()
        flash("registered successfully now login")
        return redirect("/login")

    return render_template("reg_student.html")


#COMPANY REGISTERATION

@app.route("/register/company", methods=["GET","POST"])
def reg_company():
    if request.method == "POST":
        con = opendb()
        already = con.execute("SELECT * FROM companies WHERE username=?", (request.form["username"],)).fetchone()
        if already != None:
            flash("username already taken")
            con.close()
            return redirect("/register/company")

        con.execute("INSERT INTO companies (cname,username,password,hr,email,website,about) VALUES (?,?,?,?,?,?,?)",
            (request.form["cname"], request.form["username"], request.form["password"],
             request.form["hr"], request.form["email"],
             request.form["website"], request.form["about"]))

        con.commit()
        con.close()
        flash("company registered! wait for admin to approve before logging in")
        return redirect("/login")

    return render_template("reg_company.html")


# ADMIN PAGES

@app.route("/admin")
def admin_home():
    if session.get("role") != "admin":
        flash("please login first")
        return redirect("/login")

    con = opendb()

    # search bar for student or company name
    q = request.args.get("q","")
    if q != "":
        students = con.execute("SELECT * FROM students WHERE name LIKE ? OR dept LIKE ?",
                               ("%" + q + "%", "%" + q + "%")).fetchall()
    else:
        students = con.execute("SELECT * FROM students").fetchall()

    companies = con.execute("SELECT * FROM companies").fetchall()

    # companies waiting for approval
    waiting = con.execute("SELECT * FROM companies WHERE status='pending'").fetchall()

    # drives waiting for admin approval
    pending_drives = con.execute("""SELECT drives.*, companies.cname
                                    FROM drives
                                    JOIN companies ON drives.cid = companies.id
                                    WHERE drives.status='pending' """).fetchall()

    # all approved drives right now
    active_drives = con.execute("""SELECT drives.*, companies.cname
                                   FROM drives
                                   JOIN companies ON drives.cid = companies.id
                                   WHERE drives.status='approved' """).fetchall()

    # all student applications
    all_apps = con.execute("""SELECT applied.*, students.name as sname,
                                      drives.dname, companies.cname
                               FROM applied
                               JOIN students ON applied.sid = students.id
                               JOIN drives ON applied.did = drives.id
                               JOIN companies ON drives.cid = companies.id
                               ORDER BY applied.applydate DESC""").fetchall()


    total_students = con.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    total_companies = con.execute("SELECT COUNT(*) FROM companies").fetchone()[0]
    total_drives = con.execute("SELECT COUNT(*) FROM drives").fetchone()[0]
    total_apps = con.execute("SELECT COUNT(*) FROM applied").fetchone()[0]

    con.close()
    return render_template("admin_home.html",
                           students=students, companies=companies,
                           waiting=waiting, pending_drives=pending_drives, active_drives=active_drives,
                           all_apps=all_apps, q=q,
                           total_students=total_students, total_companies=total_companies,
                           total_drives=total_drives, total_apps=total_apps)


# approve reject blacklist delete company
@app.route("/admin/company/<int:cid>/<action>")
def admin_company_action(cid, action):
    if session.get("role") != "admin":
        return redirect("/login")

    con = opendb()
    if action == "approve":
        con.execute("UPDATE companies SET status='approved' WHERE id=?", (cid,))
        flash("company approved")
    elif action == "reject":
        con.execute("UPDATE companies SET status='rejected' WHERE id=?", (cid,))
        flash("company rejected")
    elif action == "blacklist":
        con.execute("UPDATE companies SET status='blacklisted' WHERE id=?", (cid,))
        # cancel all drives if blacklisted
        con.execute("UPDATE drives SET status='cancelled' WHERE cid=?", (cid,))
        flash("company blacklisted, their drives are also cancelled")
    elif action == "delete":
        con.execute("DELETE FROM companies WHERE id=?", (cid,))
        flash("deleted")
    con.commit()
    con.close()
    return redirect("/admin")


# block unblock delete student
@app.route("/admin/student/<int:sid>/<action>")
def admin_student_action(sid, action):
    if session.get("role") != "admin":
        return redirect("/login")

    con = opendb()
    if action == "block":
        con.execute("UPDATE students SET is_blocked=1 WHERE id=?", (sid,))
        flash("student blocked")
    elif action == "unblock":
        con.execute("UPDATE students SET is_blocked=0 WHERE id=?", (sid,))
        flash("student unblocked")
    elif action == "delete":
        con.execute("DELETE FROM students WHERE id=?", (sid,))
        flash("student deleted")
    con.commit()
    con.close()
    return redirect("/admin")


@app.route("/admin/drive/<int:did>/view")
def admin_drive_view(did):
    if session.get("role") != "admin":
        return redirect("/login")
    con = opendb()
    drive = con.execute("""SELECT drives.*, companies.cname
                           FROM drives JOIN companies ON drives.cid=companies.id
                           WHERE drives.id=?""", (did,)).fetchone()
    con.close()
    return render_template("drive_detail.html", drive=drive, backlink="/admin")


@app.route("/admin/drive/<int:did>/done")
def admin_drive_done(did):
    if session.get("role") != "admin":
        return redirect("/login")
    con = opendb()
    con.execute("UPDATE drives SET status='closed' WHERE id=?", (did,))
    con.commit()
    con.close()
    flash("drive marked complete")
    return redirect("/admin")


@app.route("/admin/drive/<int:did>/<action>")
def admin_drive_action(did, action):
    if session.get("role") != "admin":
        return redirect("/login")
    con = opendb()
    if action == "approve":
        con.execute("UPDATE drives SET status='approved' WHERE id=?", (did,))
        flash("drive approved")
    elif action == "reject":
        con.execute("UPDATE drives SET status='rejected' WHERE id=?", (did,))
        flash("drive rejected")
    con.commit()
    con.close()
    return redirect("/admin")


@app.route("/admin/app/<int:aid>")
def admin_view_app(aid):
    if session.get("role") != "admin":
        return redirect("/login")
    con = opendb()
    appdata = con.execute("""SELECT applied.*, students.name as sname,
                                     students.dept, students.cgpa,
                                     drives.dname, drives.jobtitle,
                                     companies.cname
                              FROM applied
                              JOIN students ON applied.sid=students.id
                              JOIN drives ON applied.did=drives.id
                              JOIN companies ON drives.cid=companies.id
                              WHERE applied.id=?""", (aid,)).fetchone()
    con.close()
    return render_template("view_app.html", appdata=appdata)


#-------- COMPANY PAGES --------#

@app.route("/company")
def company_home():
    if session.get("role") != "company":
        return redirect("/login")

    con = opendb()
    cid = session["uid"]

    # upcoming = pending or approved drives
    upcoming = con.execute("SELECT * FROM drives WHERE cid=? AND status IN ('pending','approved')", (cid,)).fetchall()

    # closed drives
    closed = con.execute("SELECT * FROM drives WHERE cid=? AND status IN ('closed','cancelled','rejected')", (cid,)).fetchall()

    con.close()
    return render_template("company_home.html", upcoming=upcoming, closed=closed)


@app.route("/company/newdrive", methods=["GET","POST"])
def company_newdrive():
    if session.get("role") != "company":
        return redirect("/login")

    if request.method == "POST":
        con = opendb()
        cid = session["uid"]
        con.execute("""INSERT INTO drives (cid,dname,jobtitle,jdesc,eligibility,lastdate,salary,place,itype)
                       VALUES (?,?,?,?,?,?,?,?,?)""",
                    (cid, request.form["dname"], request.form["jobtitle"],
                     request.form["jdesc"], request.form["eligibility"],
                     request.form["lastdate"], request.form["salary"],
                     request.form["place"], request.form["itype"]))
        con.commit()
        con.close()
        flash("drive created, waiting for admin to approve it")
        return redirect("/company")

    return render_template("new_drive.html")


@app.route("/company/drive/<int:did>/applicants")
def company_applicants(did):
    if session.get("role") != "company":
        return redirect("/login")
    con = opendb()
    drive = con.execute("SELECT * FROM drives WHERE id=? AND cid=?", (did, session["uid"])).fetchone()
    people = con.execute("""SELECT applied.*, students.name as sname,
                                    students.dept, students.cgpa, students.email
                             FROM applied
                             JOIN students ON applied.sid=students.id
                             WHERE applied.did=?""", (did,)).fetchall()
    con.close()
    return render_template("applicants.html", drive=drive, people=people)


@app.route("/company/app/<int:aid>/review")
def company_review(aid):
    if session.get("role") != "company":
        return redirect("/login")
    con = opendb()
    appdata = con.execute("""SELECT applied.*, students.name as sname,
                                     students.dept, students.cgpa,
                                     drives.dname, drives.jobtitle
                              FROM applied
                              JOIN students ON applied.sid=students.id
                              JOIN drives ON applied.did=drives.id
                              WHERE applied.id=?""", (aid,)).fetchone()
    con.close()
    return render_template("review_app.html", appdata=appdata)


@app.route("/company/app/<int:aid>/save", methods=["POST"])
def company_save_status(aid):
    if session.get("role") != "company":
        return redirect("/login")
    con = opendb()
    newstatus = request.form["result"]
    con.execute("UPDATE applied SET result=? WHERE id=?", (newstatus, aid))
    con.commit()
    # get drive id so we can go back to applicants page
    row = con.execute("SELECT did FROM applied WHERE id=?", (aid,)).fetchone()
    did = row["did"]
    con.close()
    flash("status saved")
    return redirect("/company/drive/" + str(did) + "/applicants")


@app.route("/company/drive/<int:did>/close")
def company_close_drive(did):
    if session.get("role") != "company":
        return redirect("/login")
    con = opendb()
    con.execute("UPDATE drives SET status='closed' WHERE id=? AND cid=?", (did, session["uid"]))
    con.commit()
    con.close()
    flash("drive closed")
    return redirect("/company")


@app.route("/company/history")
def company_history():
    if session.get("role") != "company":
        return redirect("/login")
    con = opendb()
    cid = session["uid"]
    company = con.execute("SELECT * FROM companies WHERE id=?", (cid,)).fetchone()
    mydrives = con.execute("SELECT * FROM drives WHERE cid=? AND status='approved'", (cid,)).fetchall()
    hist = con.execute("""SELECT applied.*, students.name as sname,
                                 drives.dname, drives.jobtitle, drives.itype
                          FROM applied
                          JOIN students ON applied.sid=students.id
                          JOIN drives ON applied.did=drives.id
                          WHERE drives.cid=?
                          ORDER BY applied.applydate DESC""", (cid,)).fetchall()
    con.close()
    return render_template("company_history.html", company=company, mydrives=mydrives, hist=hist)


#-------- STUDENT PAGES --------#

@app.route("/student")
def student_home():
    if session.get("role") != "student":
        return redirect("/login")

    con = opendb()
    sid = session["uid"]

    # show all approved companies
    orgs = con.execute("SELECT * FROM companies WHERE status='approved'").fetchall()

    # drives the student applied to
    myapps = con.execute("""SELECT applied.*, drives.dname, companies.cname
                             FROM applied
                             JOIN drives ON applied.did=drives.id
                             JOIN companies ON drives.cid=companies.id
                             WHERE applied.sid=?
                             ORDER BY applied.applydate DESC""", (sid,)).fetchall()

    con.close()
    return render_template("student_home.html", orgs=orgs, myapps=myapps)


@app.route("/student/company/<int:cid>")
def student_view_company(cid):
    if session.get("role") != "student":
        return redirect("/login")
    con = opendb()
    comp = con.execute("SELECT * FROM companies WHERE id=?", (cid,)).fetchone()
    drives = con.execute("SELECT * FROM drives WHERE cid=? AND status='approved'", (cid,)).fetchall()
    con.close()
    return render_template("company_detail.html", comp=comp, drives=drives)


@app.route("/student/drive/<int:did>")
def student_view_drive(did):
    if session.get("role") != "student":
        return redirect("/login")
    con = opendb()
    drive = con.execute("""SELECT drives.*, companies.cname
                           FROM drives JOIN companies ON drives.cid=companies.id
                           WHERE drives.id=?""", (did,)).fetchone()
    # check if student already applied
    check = con.execute("SELECT * FROM applied WHERE sid=? AND did=?", (session["uid"], did)).fetchone()
    con.close()
    return render_template("drive_detail.html", drive=drive, check=check, backlink="/student/company/" + str(drive["cid"]))


@app.route("/student/apply/<int:did>")
def student_apply(did):
    if session.get("role") != "student":
        return redirect("/login")
    con = opendb()
    sid = session["uid"]
    # dont let them apply twice
    check = con.execute("SELECT * FROM applied WHERE sid=? AND did=?", (sid, did)).fetchone()
    if check != None:
        flash("you already applied for this drive")
        con.close()
        return redirect("/student")
    con.execute("INSERT INTO applied (sid,did) VALUES (?,?)", (sid, did))
    con.commit()
    con.close()
    flash("applied! good luck")
    return redirect("/student")


@app.route("/student/history")
def student_history():
    if session.get("role") != "student":
        return redirect("/login")
    con = opendb()
    sid = session["uid"]
    me = con.execute("SELECT * FROM students WHERE id=?", (sid,)).fetchone()
    hist = con.execute("""SELECT applied.*, drives.dname, drives.jobtitle,
                                 drives.itype, companies.cname
                          FROM applied
                          JOIN drives ON applied.did=drives.id
                          JOIN companies ON drives.cid=companies.id
                          WHERE applied.sid=?
                          ORDER BY applied.applydate DESC""", (sid,)).fetchall()
    con.close()
    return render_template("student_history.html", me=me, hist=hist)


@app.route("/student/profile", methods=["GET","POST"])
def student_profile():
    if session.get("role") != "student":
        return redirect("/login")
    con = opendb()
    sid = session["uid"]
    me = con.execute("SELECT * FROM students WHERE id=?", (sid,)).fetchone()
    if request.method == "POST":
        n = request.form["name"]
        e = request.form["email"]
        ph = request.form["phone"]
        d = request.form["dept"]
        c = request.form["cgpa"]
        con.execute("UPDATE students SET name=?,email=?,phone=?,dept=?,cgpa=? WHERE id=?",
                    (n, e, ph, d, c, sid))
        con.commit()
        session["uname"] = n
        flash("profile updated")
        con.close()
        return redirect("/student/profile")
    con.close()
    return render_template("student_profile.html", me=me)

# admin search
@app.route("/admin/search")
def admin_search():
    if session.get("role") != "admin":
        return redirect("/login")
    q = request.args.get("q", "")
    con = opendb()
    students = []
    companies = []
    if q != "":
        students = con.execute(
            "SELECT * FROM students WHERE name LIKE ? OR dept LIKE ?",
            ("%" + q + "%", "%" + q + "%")
        ).fetchall()
        companies = con.execute(
            "SELECT * FROM companies WHERE cname LIKE ?",
            ("%" + q + "%",)
        ).fetchall()
    con.close()
    return render_template("admin_search.html", students=students, companies=companies, q=q)

@app.route("/admin/student/<int:sid>/edit", methods=["GET","POST"])
def admin_edit_student(sid):
    if session.get("role") != "admin":
        return redirect("/login")
    con = opendb()
    me = con.execute("SELECT * FROM students WHERE id=?", (sid,)).fetchone()
    if request.method == "POST":
        n  = request.form["name"]
        e  = request.form["email"]
        ph = request.form["phone"]
        d  = request.form["dept"]
        c  = request.form["cgpa"]
        con.execute(
            "UPDATE students SET name=?,email=?,phone=?,dept=?,cgpa=? WHERE id=?",
            (n, e, ph, d, c, sid)
        )
        con.commit()
        con.close()
        flash("student details updated")
        return redirect("/admin/search")
    con.close()
    return render_template("admin_edit_student.html", me=me)
@app.route("/admin/company/<int:cid>/edit", methods=["GET","POST"])
def admin_edit_company(cid):
    if session.get("role") != "admin":
        return redirect("/login")
    con = opendb()
    company = con.execute("SELECT * FROM companies WHERE id=?", (cid,)).fetchone()
    if request.method == "POST":
        n  = request.form["cname"]
        hr = request.form["hr"]
        e  = request.form["email"]
        ph = request.form["phone"]
        w  = request.form["website"]
        con.execute(
            "UPDATE companies SET cname=?, hr=?, email=?, phone=?, website=? WHERE id=?",
            (n, hr, e, ph, w, cid)
        )
        con.commit()
        con.close()
        flash("company details updated")
        return redirect("/admin/search")
    con.close()
    return render_template("admin_edit_company.html", company=company)

if __name__ == "__main__":
    app.run(debug=True)
