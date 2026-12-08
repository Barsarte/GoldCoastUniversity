from datetime import date
import json
import os
import re
import secrets
import uuid

from flask import (
    Flask,
    abort,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)
import pymysql
from dotenv import load_dotenv

from werkzeug.utils import secure_filename


load_dotenv()

app = Flask(__name__)
print("FILES IN DATA FOLDER:", os.listdir(
    os.path.join(app.static_folder, "data")
))
location_file = os.path.join(
    app.static_folder, "data", "Regions-Cities.json"
)

print("LOCATION FILE:", location_file)
print("FILE EXISTS:", os.path.isfile(location_file))

app.config.update(
    MAX_CONTENT_LENGTH=5 * 1024 * 1024,
    SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
    UPLOAD_FOLDER=os.path.join(app.static_folder, "uploads"),
    MYSQL_HOST=os.environ.get("MYSQL_HOST", "127.0.0.1"),
    MYSQL_PORT=os.environ.get("MYSQL_PORT", "3306"),
    MYSQL_DATABASE=os.environ.get("MYSQL_DATABASE", "student_portal"),
    MYSQL_USER=os.environ.get("MYSQL_USER"),
    MYSQL_PASSWORD=os.environ.get("MYSQL_PASSWORD"),
)


def get_db():
    if "db" not in g:
        if not app.config["MYSQL_USER"] or not app.config["MYSQL_PASSWORD"]:
            raise RuntimeError(
                "Set MYSQL_USER and MYSQL_PASSWORD in the project .env file or environment."
            )
        try:
            port = int(app.config["MYSQL_PORT"])
        except ValueError as error:
            raise RuntimeError("MYSQL_PORT must be a valid port number.") from error

        g.db = pymysql.connect(
            host=app.config["MYSQL_HOST"],
            port=port,
            user=app.config["MYSQL_USER"],
            password=app.config["MYSQL_PASSWORD"],
            database=app.config["MYSQL_DATABASE"],
            charset="utf8mb4",
            autocommit=False,
        )
    return g.db


@app.teardown_appcontext
def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def load_locations():
    locations_path = os.path.join(app.static_folder, "data", "Regions-Cities.json")
    with open(locations_path, encoding="utf-8") as locations_file:
        return json.load(locations_file)


def render_form_error(message, status_code=400):
    return render_template("portal_form.html", error=message), status_code


@app.route("/", methods=["GET"])
def home():
    return render_template("index.html")


@app.route("/dashboard", methods=["GET"])
def dashboard():
    db = get_db()
    with db.cursor(pymysql.cursors.DictCursor) as cursor:
        cursor.execute(
            """
            SELECT id, firstname, lastname, email, region, city, exam_score
            FROM students
            ORDER BY id DESC
            LIMIT 5
            """
        )
        recent_students = cursor.fetchall()
    return render_template("dashboard.html", recent_students=recent_students)


@app.route("/students", methods=["GET"])
def students():
    print("STEP 1: Entered students route", flush=True)

    db = get_db()
    print("STEP 2: Database connection obtained", flush=True)

    with db.cursor(pymysql.cursors.DictCursor) as cursor:
        print("STEP 3: Executing SQL query", flush=True)

        cursor.execute(
            """
            SELECT id, firstname, middlename, lastname, gender,
                   exam_score, region, city, status
            FROM students
            ORDER BY id DESC
            """
        )

        print("STEP 4: SQL query executed", flush=True)

        student_records = cursor.fetchall()
        print("STEP 5: Records fetched", flush=True)

    html = render_template("students.html", students=student_records)

    print("STEP 6: HTML rendered", len(html), "characters", flush=True)

    return html


@app.route("/students/<int:id>", methods=["GET"])
def student_detail(id):
    db = get_db()
    with db.cursor(pymysql.cursors.DictCursor) as cursor:
        cursor.execute("SELECT * FROM students WHERE id = %s", (id,))
        student = cursor.fetchone()
    if student is None:
        abort(404)
    return render_template("student_details.html", student=student)


@app.route("/update_status", methods=["POST"])
def update_status():
    if not request.is_json:
        return jsonify(error="Expected a JSON request."), 400

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="A JSON object is required."), 400

    student_id = payload.get("student_id")
    status = payload.get("status")
    if (
        isinstance(student_id, bool)
        or not isinstance(student_id, int)
        or student_id < 1
    ):
        return jsonify(error="Select a valid student."), 400
    if not isinstance(status, str) or status not in {
        "admitted",
        "undecided",
        "rejected",
    }:
        return jsonify(error="Select a valid admission status."), 400

    db = None
    try:
        db = get_db()
        with db.cursor() as cursor:
            cursor.execute(
                "UPDATE students SET status = %s WHERE id = %s",
                (status, student_id),
            )
            if cursor.rowcount == 0:
                cursor.execute("SELECT id FROM students WHERE id = %s", (student_id,))
                if cursor.fetchone() is None:
                    return jsonify(error="Student not found."), 404
        db.commit()
    except (pymysql.MySQLError, RuntimeError):
        if db is not None:
            try:
                db.rollback()
            except pymysql.MySQLError:
                app.logger.exception("Could not roll back failed status update")
        app.logger.exception("Could not update student admission status")
        return jsonify(error="Could not save the admission status. Please try again."), 500

    return jsonify(status=status)


@app.route("/portal", methods=["GET"])
def portal():
    return render_template("portal_form.html")


@app.route("/save-student", methods=["POST"])
def save_student():
    field_names = (
        "firstname",
        "lastname",
        "email",
        "dob",
        "gender",
        "phone",
        "address",
        "region",
        "city",
        "nextofkin",
        "exam_score",
    )
    student = {name: request.form.get(name, "").strip() for name in field_names}
    student["middlename"] = request.form.get("middlename", "").strip()

    if any(not student[name] for name in field_names):
        return render_form_error("Please complete all required fields.")
    if student["gender"] not in {"male", "female"}:
        return render_form_error("Select a valid gender.")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", student["email"]):
        return render_form_error("Enter a valid email address.")

    try:
        date_of_birth = date.fromisoformat(student["dob"])
    except ValueError:
        return render_form_error("Enter a valid date of birth.")
    if date_of_birth > date.today():
        return render_form_error("Date of birth cannot be in the future.")

    try:
        exam_score = int(student["exam_score"])
    except ValueError:
        return render_form_error("Exam score must be a whole number from 0 to 100.")
    if not 0 <= exam_score <= 100:
        return render_form_error("Exam score must be from 0 to 100.")

    locations = load_locations()

    selected_region = next(
        (
            location for location in locations
            if location["region"] == student["region"]
        ),
        None,
    )

    if selected_region is None or student["city"] not in selected_region["cities"]:
        return render_form_error("Select a valid region and city/town.")

    image = request.files.get("image")
    if image is None or not image.filename:
        return render_form_error("Choose a student image to upload.")

    safe_original_name = secure_filename(image.filename)
    extension = os.path.splitext(safe_original_name)[1].lower()
    allowed_image_types = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".bmp": "image/bmp",
    ".tif": "image/tiff",
    ".tiff": "image/tiff",
    ".ico": "image/x-icon",
    ".avif": "image/avif",
}
    if extension not in allowed_image_types or image.mimetype != allowed_image_types[extension]:
       return render_form_error(
        "Unsupported image format. Please upload JPG, JPEG, JFIF, PNG, GIF, WEBP, BMP, TIF, TIFF, ICO, or AVIF."
    )

    image_filename = uuid.uuid4().hex + extension
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    image_path = os.path.join(app.config["UPLOAD_FOLDER"], image_filename)
    image.save(image_path)

    db = None
    try:
        db = get_db()
        with db.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO students (
    image, firstname, middlename, lastname, email, dob, gender,
    phone, address, region, city, nextofkin, exam_score) 
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    image_filename,
                    student["firstname"],
                    student["middlename"],
                    student["lastname"],
                    student["email"],
                    student["dob"],
                    student["gender"],
                    student["phone"],
                    student["address"],
                    student["region"],
                    student["city"],
                    student["nextofkin"],
                    student["exam_score"],
                ),
            )
        db.commit()
    except (pymysql.MySQLError, RuntimeError):
        if db is not None:
            try:
                db.rollback()
            except pymysql.MySQLError:
                app.logger.exception("Could not roll back failed student submission")
        try:
            os.remove(image_path)
        except OSError:
            app.logger.exception("Could not remove uploaded image after database failure")
        app.logger.exception("Could not save student submission")
        return render_form_error(
            "We couldn't save your submission because of a database error. Please try again.",
            status_code=500,
        )

    flash("Student submission saved successfully.", "success")
    return redirect(url_for("students"), code=303)


if __name__ == "__main__":
    app.run(debug=True)
