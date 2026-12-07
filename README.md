# Face Attendance System (Django)

A web-based employee attendance system that uses face recognition. An employee stands in front of the camera, the system recognises the face and automatically records check-in and check-out. Staff can manage employees and view daily attendance on a dashboard, and export it as CSV.

Built with Django, Django REST Framework, PostgreSQL and InsightFace.

## Screenshots
<img width="944" height="389" alt="image" src="https://github.com/user-attachments/assets/28274c2e-951b-405d-998e-b307962cbd7b" />

**Register an employee (staff only)**

![Register employee](<img width="1903" height="811" alt="image" src="https://github.com/user-attachments/assets/3405f2e7-7e69-4d6a-9f23-6fea3f9f637b" />
)

**Dashboard with daily summary and CSV export (staff only)**

![Dashboard](<img width="1894" height="817" alt="image" src="https://github.com/user-attachments/assets/f6f91b2e-fe7b-455b-abbb-00be723df389" />
)

---

## Features

- **Face-based attendance:** first scan of the day is check-in, second is check-out
- **Late marking:** check-in after the configured office start time is marked `late`
- **Employee registration:** upload one photo, the system stores only a face embedding (the photo is not saved)
- **Duplicate protection:** one record per employee per day (database constraint), 30-second cooldown between scans
- **Rejects bad input:** no face, more than one face, or an unrecognised face never creates attendance
- **Staff dashboard:** daily present / late / absent counts, department summary, attendance table
- **CSV export** with date, department and employee filters
- **Access control:** registration, reports and dashboard need staff login; only the scan endpoint is public, with rate limiting
- **Soft delete:** removing an employee keeps their attendance history
- **Automated tests** for attendance rules, matching and API permissions

## Tech stack

| Area | Tools |
|---|---|
| Backend | Django 5, Django REST Framework |
| Face recognition | InsightFace (`buffalo_l`), ONNX Runtime, OpenCV, NumPy |
| Database | PostgreSQL (SQLite fallback for quick local runs) |
| Cache | Local memory (Redis supported through `REDIS_URL`) |
| Frontend | Django templates, vanilla JavaScript (`getUserMedia` for the camera) |
| Static files | WhiteNoise |

## How it works

**Registration**
1. Staff opens `/register/` and submits employee ID, name, department and a photo.
2. InsightFace detects the face. The photo must contain exactly one face.
3. A 512-dimension embedding is computed and stored in the database. The photo is discarded.

**Scanning**
1. The kiosk page (`/`) captures a frame from the webcam and posts it to `/api/attendance/mark/`.
2. The server extracts the face embedding and compares it with all active employees using cosine similarity.
3. If the best score is at or above the threshold (default `0.45`), the employee is matched. Otherwise the scan is rejected.
4. The attendance service applies the rules: check-in, check-out, or already complete. A 30-second cooldown ignores repeated scans.
5. The response tells the kiosk what happened, and the dashboard reads the same records.

## Project structure

```
face_attendance/            Django project package
  settings.py               Configuration (reads .env)
  urls.py                   Pages and API routes
  context.py                Template context (organisation name)
employees/
  models.py                 Employee model (stores the embedding)
  views.py                  Register / list / remove API
  serializers.py            Input validation
  admin.py                  Admin configuration
faces/
  engine.py                 InsightFace loading and embedding extraction
  matching.py               Cosine similarity matching
  recognizer.py             Identifies an employee from an image
  management/commands/
    download_model.py       One-time model download
attendance/
  models.py                 AttendanceRecord (unique per employee and date)
  service.py                Check-in / check-out rules
  views.py                  Mark, list, export and dashboard endpoints
  tests.py                  Automated tests
templates/                  Kiosk, register and dashboard pages
```

## API endpoints

| Method | Endpoint | Access | Description |
|---|---|---|---|
| POST | `/api/attendance/mark/` | Public (rate limited) | Send `image`, get check-in/check-out result |
| GET | `/api/attendance/` | Staff | Records. Filters: `date`, `date_from`, `date_to`, `department`, `emp_id` |
| GET | `/api/attendance/export/` | Staff | Same filters, returns CSV |
| GET | `/api/dashboard/` | Staff | Totals and department summary for `?date=` |
| GET | `/api/employees/` | Staff | List active employees |
| POST | `/api/employees/` | Staff | Register (`emp_id`, `name`, `department`, `photo`) |
| DELETE | `/api/employees/<id>/` | Staff | Soft delete |

Pages: `/` (scan), `/register/`, `/dashboard/`, `/admin/`.

`/api/attendance/mark/` responses: `200` ok, `404` face not recognised, `422` no face or multiple faces, `400` missing image, `429` rate limit.

## Setup (Windows)

Requirements: Python 3.10 to 3.12, PostgreSQL, Git.

```bash
git clone https://github.com/AnJaLi21Patil/face-attendance-django.git
cd face-attendance-django

python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

copy .env.example .env
```

On Linux or macOS use `source venv/bin/activate` and `cp .env.example .env`.

Create a PostgreSQL database and user (pgAdmin or `psql`):

```sql
CREATE DATABASE face_attendance;
CREATE USER attendance_user WITH PASSWORD 'your-password';
ALTER DATABASE face_attendance OWNER TO attendance_user;
```

Edit `.env` with your values (see below), then:

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py download_model
python manage.py runserver
```

Open `http://localhost:8000/`. The camera works on `localhost` or over HTTPS only.

If `insightface` fails to install on Windows, install the Microsoft C++ Build Tools and try again.

## Configuration (`.env`)

| Variable | Default | Purpose |
|---|---|---|
| `SECRET_KEY` | dev key | Django secret key. Set your own outside local development |
| `DEBUG` | `1` | Set `0` in production |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | Comma separated |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT` | empty | If `POSTGRES_DB` is empty, SQLite is used |
| `REDIS_URL` | empty | Shared cache for multiple workers |
| `ORGANISATION_NAME` | `Peaceful Organisation` | Shown in the navigation bar |
| `OFFICE_START_TIME` | `09:00` | Check-ins after this time are `late` |
| `FACE_MATCH_THRESHOLD` | `0.45` | Minimum cosine similarity to accept a match |
| `ATTENDANCE_COOLDOWN_SECONDS` | `30` | Ignore repeated scans within this window |
| `TIME_ZONE` | `Asia/Kolkata` | Used for dates and late calculation |

Never commit `.env`. It is listed in `.gitignore`.

## Usage

1. Log in at `/admin/` with the superuser.
2. Register employees at `/register/` (one clear photo with exactly one face).
3. Employees scan their face at `/` to check in and check out.
4. View attendance and export CSV at `/dashboard/`.

## Tests

```bash
python manage.py test
```

The tests cover check-in/check-out/late/cooldown rules, matching, duplicate registration, soft delete, permissions and CSV export. The face model is mocked, so the tests run without InsightFace.

## Security and privacy

- Only face embeddings are stored. Photos are never saved.
- Registration, reports and dashboard require staff login (session authentication with CSRF protection).
- The public scan endpoint is rate limited (30 requests per minute per IP).
- Secrets live in `.env`. With `DEBUG=0` the app enables HTTPS redirect and secure cookies.
- Face data is biometric data. Get employee consent and follow the applicable data protection rules (for example India's DPDP Act).

## Limitations

- **No liveness detection:** a printed photo or a photo on a phone screen could be accepted.
- Snapshot based: each scan is one captured frame, not a continuous video stream.
- Matching compares against every active employee on each scan. This is fine for small and medium teams. For thousands of employees, use a vector index such as pgvector.
- Each server worker loads its own copy of the model (around 1 GB of RAM).
- Currently runs locally. Production deployment is not set up yet.

## Roadmap

- Docker and docker-compose (Postgres, Redis, Nginx, HTTPS)
- Liveness / anti-spoofing check (for example blink detection)
- Late and absence reports, monthly summary
- Pagination and search for large employee lists

## Credits

- [InsightFace](https://github.com/deepinsight/insightface) for face detection and recognition models
