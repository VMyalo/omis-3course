"""End-to-end HTTP tests: auth middleware, role guards and key flows."""

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient


def register(client: TestClient, email: str, role: str = "student", group: str = "IV-1"):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "API User",
            "password": "password123",
            "role": role,
            "group": group,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def login(client: TestClient, email: str) -> str:
    response = client.post(
        "/api/v1/auth/login", data={"username": email, "password": "password123"}
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_health_is_public(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}


def test_registration_login_and_me(client: TestClient) -> None:
    user = register(client, "api-student@example.com")
    token = login(client, user["email"])

    me = client.get("/api/v1/auth/me", headers=auth(token))
    assert me.status_code == 200
    assert me.json()["id"] == user["id"]
    assert me.json()["role"] == "student"


def test_missing_and_invalid_token_are_rejected(client: TestClient) -> None:
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/auth/me", headers=auth("bad.token")).status_code == 401


def test_wrong_password_is_401(client: TestClient) -> None:
    register(client, "wrong-pass@example.com")
    response = client.post(
        "/api/v1/auth/login",
        data={"username": "wrong-pass@example.com", "password": "nope"},
    )
    assert response.status_code == 401
    assert response.json()["code"] == "invalid_credentials"


def test_role_guards(client: TestClient) -> None:
    student_token = login(client, register(client, "guard-student@example.com")["email"])
    teacher_token = login(
        client, register(client, "guard-teacher@example.com", role="teacher")["email"]
    )

    course_payload = {"title": "API Course", "description": "desc"}
    assert (
        client.post("/api/v1/courses", json=course_payload, headers=auth(student_token)).status_code
        == 403
    )
    created = client.post("/api/v1/courses", json=course_payload, headers=auth(teacher_token))
    assert created.status_code == 201
    course_id = created.json()["id"]

    assert (
        client.post(f"/api/v1/courses/{course_id}/enroll", headers=auth(teacher_token)).status_code
        == 403
    )
    assert (
        client.post(f"/api/v1/courses/{course_id}/enroll", headers=auth(student_token)).status_code
        == 200
    )
    assert client.get("/api/v1/courses/me/enrolled", headers=auth(student_token)).json()


def test_full_student_learning_flow_over_http(client: TestClient) -> None:
    teacher = register(client, "flow-teacher@example.com", role="teacher")
    student = register(client, "flow-student@example.com")
    teacher_token = login(client, teacher["email"])
    student_token = login(client, student["email"])

    course_id = client.post(
        "/api/v1/courses",
        json={"title": "Flow course", "description": ""},
        headers=auth(teacher_token),
    ).json()["id"]
    client.post(f"/api/v1/courses/{course_id}/enroll", headers=auth(student_token))
    module_id = client.post(
        f"/api/v1/courses/{course_id}/modules",
        json={"title": "Module", "position": 1},
        headers=auth(teacher_token),
    ).json()["id"]
    client.post(
        f"/api/v1/modules/{module_id}/lessons",
        json={
            "title": "Lesson",
            "content": "Text",
            "interaction_prompt": "Pick",
            "interaction_options": ["A", "B"],
            "interaction_correct": "B",
        },
        headers=auth(teacher_token),
    )
    lessons = client.get(f"/api/v1/courses/{course_id}/lessons", headers=auth(student_token))
    lesson_id = lessons.json()[0]["id"]
    result = client.post(
        f"/api/v1/lessons/{lesson_id}/complete",
        json={"choice_answer": "B", "seconds_spent": 60},
        headers=auth(student_token),
    )
    assert result.status_code == 200
    assert result.json()["correct"] is True

    test_id = client.post(
        f"/api/v1/courses/{course_id}/tests",
        json={
            "title": "Quiz",
            "topic": "Basics",
            "questions": [
                {
                    "type": "single_choice",
                    "prompt": "Pick B",
                    "options": ["A", "B"],
                    "correct_answer": "B",
                    "points": 1,
                }
            ],
        },
        headers=auth(teacher_token),
    ).json()["id"]
    question_id = client.get(f"/api/v1/tests/{test_id}", headers=auth(student_token)).json()[
        "questions"
    ][0]["id"]
    submit = client.post(
        f"/api/v1/tests/{test_id}/submit",
        json={"answers": {str(question_id): "B"}},
        headers=auth(student_token),
    )
    assert submit.json()["score"] == 100.0

    deadline = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    assignment_id = client.post(
        f"/api/v1/courses/{course_id}/assignments",
        json={"title": "Task", "description": "Do it", "deadline": deadline},
        headers=auth(teacher_token),
    ).json()["id"]
    submission_id = client.post(
        f"/api/v1/assignments/{assignment_id}/submit",
        json={"content": "My solution"},
        headers=auth(student_token),
    ).json()["id"]
    graded = client.post(
        f"/api/v1/submissions/{submission_id}/grade",
        json={"score": 90, "feedback": "Good"},
        headers=auth(teacher_token),
    )
    assert graded.json()["score"] == 90

    notes = client.get("/api/v1/notifications", headers=auth(student_token))
    assert notes.status_code == 200
    note_id = notes.json()[0]["id"]
    read = client.post(f"/api/v1/notifications/{note_id}/read", headers=auth(student_token))
    assert read.json()["is_read"] is True

    leaderboard = client.get("/api/v1/users/leaderboard", headers=auth(student_token))
    assert len(leaderboard.json()) >= 2


def test_forum_chat_and_reports_over_http(client: TestClient) -> None:
    teacher = register(client, "report-teacher@example.com", role="teacher")
    student = register(client, "report-student@example.com")
    teacher_token = login(client, teacher["email"])
    student_token = login(client, student["email"])
    course_id = client.post(
        "/api/v1/courses",
        json={"title": "Report course", "description": ""},
        headers=auth(teacher_token),
    ).json()["id"]
    client.post(f"/api/v1/courses/{course_id}/enroll", headers=auth(student_token))

    helper = register(client, "report-helper@example.com")
    client.post(f"/api/v1/courses/{course_id}/enroll", headers=auth(login(client, helper["email"])))
    thread = client.post(
        f"/api/v1/courses/{course_id}/threads",
        json={"title": "Question", "content": "Need help"},
        headers=auth(student_token),
    )
    assert thread.status_code == 201
    thread_id = thread.json()["id"]
    post = client.post(
        f"/api/v1/threads/{thread_id}/posts",
        json={"content": "Here is the answer"},
        headers=auth(login(client, helper["email"])),
    ).json()
    accepted = client.post(
        f"/api/v1/threads/{thread_id}/accept",
        json={"post_id": post["id"]},
        headers=auth(teacher_token),
    )
    assert accepted.json()["is_accepted"] is True

    client.post(
        f"/api/v1/courses/{course_id}/chat",
        json={"content": "hello"},
        headers=auth(student_token),
    )
    assert (
        client.get(f"/api/v1/courses/{course_id}/chat", headers=auth(student_token)).json()[0][
            "content"
        ]
        == "hello"
    )

    assert (
        client.get(
            f"/api/v1/analytics/courses/{course_id}", headers=auth(teacher_token)
        ).status_code
        == 200
    )
    csv_response = client.get(
        f"/api/v1/analytics/courses/{course_id}/export.csv", headers=auth(teacher_token)
    )
    assert csv_response.status_code == 200
    assert "text/csv" in csv_response.headers["content-type"]
    pdf_response = client.get(
        f"/api/v1/analytics/courses/{course_id}/export.pdf", headers=auth(teacher_token)
    )
    assert pdf_response.content.startswith(b"%PDF")
    assert (
        client.get("/api/v1/analytics/groups/IV-1", headers=auth(student_token)).status_code == 403
    )
    assert client.get("/api/v1/gamification/me", headers=auth(student_token)).status_code == 200
    assert client.get("/api/v1/gamification/badges", headers=auth(student_token)).json()
