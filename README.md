# Student Portal

## MySQL setup

1. Start your MySQL server.
2. Open `schema.sql` in MySQL Workbench and execute it. This creates the
   `student_portal` database and its `students` table.
3. Install the Python dependencies:

   ```powershell
   .\venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   ```

4. Copy `.env.example` to `.env`, then set the MySQL username and password
   configured for your server. The app loads these values into Flask's
   configuration and uses PyMySQL to connect. Open `.env` and replace both
   placeholder values:

   ```powershell
   Copy-Item .env.example .env
   ```

5. Run the application from the project folder:

   ```powershell
   python app.py
   ```

Student records are saved to MySQL; uploaded photos are saved under
`static/uploads/`. After a successful submission, the app redirects to the
students index. If saving fails, the form stays open and displays an error.
The database and uploaded files are excluded from Git.
`MYSQL_HOST`, `MYSQL_PORT`, and `MYSQL_DATABASE` can also be changed in `.env`;
the defaults are `127.0.0.1`, `3306`, and `student_portal`.
Before using real student data or deploying publicly, add authentication and
CSRF protection.
