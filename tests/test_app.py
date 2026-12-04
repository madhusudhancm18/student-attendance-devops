import pytest
from app import create_app


@pytest.fixture
def client(tmp_path):
    db_file = tmp_path / "test_attendance.db"
    app = create_app({"TESTING": True, "DATABASE_PATH": str(db_file)})
    with app.test_client() as client:
        yield client


def login_teacher(client):
    return client.post(
        "/login",
        data={"username": "teacher", "password": "password123"},
        follow_redirects=True,
    )


def test_health_endpoint(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.get_json() == {"status": "healthy"}


def test_login_success_and_failure(client):
    bad = client.post("/login", data={"username": "teacher", "password": "wrong"}, follow_redirects=True)
    assert b"Invalid username or password" in bad.data

    good = login_teacher(client)
    assert b"Dashboard Overview" in good.data


def test_student_crud_and_attendance_percentage(client):
    login_teacher(client)

    res = client.post(
        "/students",
        data={"roll_no": "4IS001", "name": "Aarav Sharma", "department": "ISE", "semester": "5"},
        follow_redirects=True,
    )
    assert b"Aarav Sharma" in res.data

    client.post("/attendance", data={"date": "2026-12-01", "status_1": "Present"}, follow_redirects=True)
    client.post("/attendance", data={"date": "2026-12-02", "status_1": "Absent"}, follow_redirects=True)

    report = client.get("/reports")
    assert b"50.0%" in report.data

    csv_res = client.get("/reports/export")
    assert csv_res.status_code == 200
    assert b"4IS001,Aarav Sharma" in csv_res.data
