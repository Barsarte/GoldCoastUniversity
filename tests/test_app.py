import io
import os
import tempfile
import unittest
from unittest.mock import MagicMock, patch

import pymysql

from app import app


class SaveStudentTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.upload_path = os.path.join(self.temp_dir.name, "uploads")
        self.original_config = {
            "UPLOAD_FOLDER": app.config["UPLOAD_FOLDER"],
            "TESTING": app.config["TESTING"],
            "MYSQL_HOST": app.config["MYSQL_HOST"],
            "MYSQL_PORT": app.config["MYSQL_PORT"],
            "MYSQL_DATABASE": app.config["MYSQL_DATABASE"],
            "MYSQL_USER": app.config["MYSQL_USER"],
            "MYSQL_PASSWORD": app.config["MYSQL_PASSWORD"],
        }
        app.config.update(
            UPLOAD_FOLDER=self.upload_path,
            TESTING=True,
            MYSQL_HOST="127.0.0.1",
            MYSQL_PORT="3306",
            MYSQL_DATABASE="student_portal",
            MYSQL_USER="test_user",
            MYSQL_PASSWORD="test_password",
        )
        self.client = app.test_client()

    def tearDown(self):
        app.config.update(self.original_config)
        self.temp_dir.cleanup()

    def form_data(self, state="Abia State", lga="Aba North"):
        return {
            "firstname": "Ada",
            "middlename": "",
            "lastname": "Okafor",
            "email": "ada@example.com",
            "dob": "2005-04-15",
            "gender": "female",
            "phone": "08012345678",
            "address": "1 Campus Road",
            "state": state,
            "lga": lga,
            "nextofkin": "Grace Okafor",
            "exam_score": "320",
            "image": (io.BytesIO(b"\x89PNG\r\n\x1a\nimage data"), "student.png", "image/png"),
        }

    def test_student_records_link_is_available_from_home(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'href="/students">Student Records</a>', response.data)

    def test_saves_student_and_uploaded_image(self):
        connection = MagicMock()
        cursor = MagicMock()
        connection.cursor.return_value.__enter__.return_value = cursor

        with patch("app.pymysql.connect", return_value=connection) as connect:
            response = self.client.post(
                "/save-student",
                data=self.form_data(),
                content_type="multipart/form-data",
            )

        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["Location"], "/students")
        connect.assert_called_once_with(
            host="127.0.0.1",
            port=3306,
            user="test_user",
            password="test_password",
            database="student_portal",
            charset="utf8mb4",
            autocommit=False,
        )
        query, values = cursor.execute.call_args.args
        self.assertIn("INSERT INTO students", query)
        self.assertEqual(values[1:5], ("Ada", "", "Okafor", "ada@example.com"))
        connection.commit.assert_called_once_with()
        connection.close.assert_called_once_with()
        uploaded_files = os.listdir(self.upload_path)
        self.assertEqual(len(uploaded_files), 1)

    def test_database_failure_keeps_user_on_form_and_notifies_them(self):
        connection = MagicMock()
        cursor = MagicMock()
        cursor.execute.side_effect = pymysql.MySQLError("database unavailable")
        connection.cursor.return_value.__enter__.return_value = cursor

        with patch("app.pymysql.connect", return_value=connection):
            response = self.client.post(
                "/save-student",
                data=self.form_data(),
                content_type="multipart/form-data",
            )

        self.assertEqual(response.status_code, 500)
        self.assertIn(b"Student Portal Form", response.data)
        self.assertIn(b"We couldn&#39;t save your submission", response.data)
        connection.rollback.assert_called_once_with()
        connection.close.assert_called_once_with()
        self.assertEqual(os.listdir(self.upload_path), [])

    def test_students_index_fetches_and_displays_all_records(self):
        connection = MagicMock()
        cursor = MagicMock()
        cursor.fetchall.return_value = [
            {
                "id": 1,
                "firstname": "Ada",
                "middlename": "",
                "lastname": "Okafor",
                "gender": "female",
                "exam_score": 320,
                "status": "undecided",
            }
        ]
        connection.cursor.return_value.__enter__.return_value = cursor

        with patch("app.pymysql.connect", return_value=connection):
            response = self.client.get("/students")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Ada  Okafor", response.data)
        self.assertIn(b"320", response.data)
        self.assertIn(
            "SELECT id, firstname, middlename, lastname, gender, exam_score, status",
            cursor.execute.call_args.args[0],
        )

    def test_student_detail_displays_record_and_status_update_form(self):
        connection = MagicMock()
        cursor = MagicMock()
        cursor.fetchone.return_value = {
            "id": 7,
            "image": "student.png",
            "firstname": "Ada",
            "middlename": "U",
            "lastname": "Okafor",
            "email": "ada@example.com",
            "dob": "2005-04-15",
            "gender": "female",
            "phone": "08012345678",
            "address": "1 Campus Road",
            "state": "Abia State",
            "city": "Aba North",
            "nextofkin": "Grace Okafor",
            "exam score": 320,
            "status": "undecided",
        }
        connection.cursor.return_value.__enter__.return_value = cursor

        with patch("app.pymysql.connect", return_value=connection):
            response = self.client.get("/students/7")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Ada U Okafor", response.data)
        self.assertIn(b'data-student-id="7"', response.data)
        self.assertIn(b'data-update-url="/update_status"', response.data)

    def test_updates_student_admission_status(self):
        connection = MagicMock()
        cursor = MagicMock()
        cursor.rowcount = 1
        connection.cursor.return_value.__enter__.return_value = cursor

        with patch("app.pymysql.connect", return_value=connection):
            response = self.client.post(
                "/update_status",
                json={"student_id": 7, "status": "admitted"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, {"status": "admitted"})
        self.assertEqual(
            cursor.execute.call_args.args,
            ("UPDATE students SET status = %s WHERE id = %s", ("admitted", 7)),
        )
        connection.commit.assert_called_once_with()

    def test_rejects_invalid_status_without_database_update(self):
        with patch("app.pymysql.connect") as connect:
            response = self.client.post(
                "/update_status",
                json={"student_id": 7, "status": "pending"},
            )

        self.assertEqual(response.status_code, 400)
        self.assertIn("valid admission status", response.json["error"])
        connect.assert_not_called()

    def test_rejects_lga_that_does_not_belong_to_state(self):
        with patch("app.pymysql.connect") as connect:
            response = self.client.post(
                "/save-student",
                data=self.form_data(lga="Wrong Local Government"),
                content_type="multipart/form-data",
            )

        self.assertEqual(response.status_code, 400)
        self.assertIn(b"Select a valid state and local government.", response.data)
        connect.assert_not_called()

    def test_home_link_is_hidden_on_home_and_dashboard_is_not_in_header(self):
        home_page = self.client.get("/")
        portal_page = self.client.get("/portal")

        self.assertNotIn(b'class="nav-home', home_page.data)
        self.assertIn(b'class="nav-home', portal_page.data)
        self.assertNotIn(b">Dashboard</a>", portal_page.data)


if __name__ == "__main__":
    unittest.main()
