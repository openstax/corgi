import pytest
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from app.data_models.models import Job, JobMin
from app.db.schema import Jobs


@pytest.mark.unit
@pytest.mark.nondestructive
def test_get_jobs(
    monkeypatch, testclient_with_session, mock_jobs_service, fake_data
):
    monkeypatch.setattr(
        "app.api.endpoints.jobs.jobs_service", mock_jobs_service
    )

    response = testclient_with_session.get("/api/jobs")
    assert response.status_code == 200
    payload = response.json()
    assert len(payload) != 0
    first = payload[0]
    assert Job(**first) == Job.model_validate(fake_data.FAKE_JOB)


@pytest.mark.unit
@pytest.mark.nondestructive
def test_list_jobs_hides_legacy_unsafe_artifact_url(
    monkeypatch, testclient_with_session, mock_jobs_service, fake_data, caplog
):
    caplog.set_level("DEBUG", logger="app.data_models.models")
    monkeypatch.setattr(
        "app.api.endpoints.jobs.jobs_service", mock_jobs_service
    )
    fake_data.FAKE_BOOK_JOB.artifact_url = "ftp://example.com/artifact.zip"

    response = testclient_with_session.get("/api/jobs?range_start=0")

    assert response.status_code == 200
    assert response.json()[0]["artifact_urls"][0]["url"] is None
    assert (
        "Omitting invalid stored artifact URL for job 1, book test"
        in caplog.text
    )
    assert "ftp://example.com/artifact.zip" not in caplog.text


@pytest.mark.unit
@pytest.mark.nondestructive
def test_check_jobs_no_query(
    monkeypatch, testclient_with_session, mock_jobs_service, fake_data
):
    monkeypatch.setattr(
        "app.api.endpoints.jobs.jobs_service", mock_jobs_service
    )

    def mock_get_items_order_by(self, *args, **kwargs):
        assert "skip" in kwargs
        assert kwargs["skip"] == 0
        assert "limit" in kwargs
        assert kwargs["limit"] == 20
        return [fake_data.FAKE_JOB]

    mock_jobs_service.get_items_order_by = mock_get_items_order_by

    response = testclient_with_session.get("/api/jobs/check")
    assert response.status_code == 200
    payload = response.json()
    assert len(payload) == 1
    first = payload[0]
    assert JobMin(**first) == JobMin.model_validate(fake_data.FAKE_JOB)


@pytest.mark.unit
@pytest.mark.nondestructive
@pytest.mark.parametrize("status_id,return_count", [(1, 1), (3, 0)])
def test_check_jobs_with_status_id(
    monkeypatch,
    testclient_with_session,
    mock_jobs_service,
    fake_data,
    status_id,
    return_count,
):
    def get_items_by(db, *, skip=0, limit=100, **kwargs):
        assert skip == 0
        assert limit == 20
        assert "status_id" in kwargs
        assert kwargs["status_id"] == status_id
        return [j for j in [fake_data.FAKE_JOB] if j.status_id == status_id]

    mock_jobs_service.get_items_by = get_items_by

    monkeypatch.setattr(
        "app.api.endpoints.jobs.jobs_service", mock_jobs_service
    )

    response = testclient_with_session.get(
        f"/api/jobs/check?status_id={status_id}"
    )
    assert response.status_code == 200
    payload = response.json()
    assert len(payload) == return_count
    if return_count > 0:
        first = payload[0]
        assert JobMin(**first) == JobMin.model_validate(fake_data.FAKE_JOB)


@pytest.mark.unit
@pytest.mark.nondestructive
@pytest.mark.parametrize("job_type_id,return_count", [(3, 1), (1, 0)])
def test_check_jobs_with_job_type(
    monkeypatch,
    testclient_with_session,
    mock_jobs_service,
    fake_data,
    job_type_id,
    return_count,
):
    def get_items_by(db, *, skip=0, limit=100, **kwargs):
        assert skip == 0
        assert limit == 20
        assert "job_type_id" in kwargs
        assert kwargs["job_type_id"] == job_type_id
        return [j for j in [fake_data.FAKE_JOB] if j.job_type_id == job_type_id]

    mock_jobs_service.get_items_by = get_items_by

    monkeypatch.setattr(
        "app.api.endpoints.jobs.jobs_service", mock_jobs_service
    )

    response = testclient_with_session.get(
        f"/api/jobs/check?job_type_id={job_type_id}"
    )
    assert response.status_code == 200
    payload = response.json()
    assert len(payload) == return_count
    if return_count > 0:
        first = payload[0]
        assert JobMin(**first) == JobMin.model_validate(fake_data.FAKE_JOB)


@pytest.mark.unit
@pytest.mark.nondestructive
def test_check_jobs_filters_compile_to_integer_binds(
    monkeypatch, testclient_with_session, mock_jobs_service
):
    """Filters from the query string must be ints, or psycopg 3 sends VARCHAR
    and Postgres rejects `integer = character varying`"""
    captured = {}

    def get_items_by(db, *, skip=0, limit=100, **kwargs):
        captured.update(kwargs)
        return []

    mock_jobs_service.get_items_by = get_items_by
    monkeypatch.setattr(
        "app.api.endpoints.jobs.jobs_service", mock_jobs_service
    )

    response = testclient_with_session.get(
        "/api/jobs/check?status_id=1&job_type_id=3"
    )
    assert response.status_code == 200
    assert captured == {"status_id": 1, "job_type_id": 3}

    sql = str(
        sa.select(Jobs)
        .filter_by(**captured)
        .compile(dialect=postgresql.dialect())
    )
    assert "::VARCHAR" not in sql


@pytest.mark.unit
@pytest.mark.nondestructive
@pytest.mark.parametrize("param", ["status_id", "job_type_id"])
def test_check_jobs_rejects_non_integer_filters(testclient_with_session, param):
    response = testclient_with_session.get(f"/api/jobs/check?{param}=abc")
    assert response.status_code == 422


@pytest.mark.unit
@pytest.mark.nondestructive
def test_list_job_page(
    monkeypatch, testclient_with_session, mock_jobs_service, fake_data
):
    monkeypatch.setattr(
        "app.api.endpoints.jobs.jobs_service", mock_jobs_service
    )

    response = testclient_with_session.get("/api/jobs/pages/1")
    assert response.status_code == 200
    payload = response.json()
    assert len(payload) == 1
    first = payload[0]
    assert Job(**first) == Job.model_validate(fake_data.FAKE_JOB)


@pytest.mark.unit
@pytest.mark.nondestructive
def test_get_job(
    monkeypatch, testclient_with_session, mock_jobs_service, fake_data
):
    monkeypatch.setattr(
        "app.api.endpoints.jobs.jobs_service", mock_jobs_service
    )

    response = testclient_with_session.get("/api/jobs/1")
    assert response.status_code == 200
    payload = response.json()
    assert Job(**payload) == Job.model_validate(fake_data.FAKE_JOB)


@pytest.mark.unit
@pytest.mark.nondestructive
@pytest.mark.parametrize(
    "artifact_url",
    [
        "ftp://example.com/artifact.zip",
        "/relative/artifact.zip",
        "https://bad host.example/artifact.zip",
        "https://%zz/artifact.zip",
        "https://example.com\\evil/artifact.zip",
    ],
)
def test_get_job_hides_legacy_unsafe_artifact_url(
    artifact_url,
    monkeypatch,
    testclient_with_session,
    mock_jobs_service,
    fake_data,
):
    monkeypatch.setattr(
        "app.api.endpoints.jobs.jobs_service", mock_jobs_service
    )
    fake_data.FAKE_BOOK_JOB.artifact_url = artifact_url

    response = testclient_with_session.get("/api/jobs/1")

    assert response.status_code == 200
    assert response.json()["artifact_urls"][0]["url"] is None


@pytest.mark.unit
@pytest.mark.nondestructive
def test_get_job_404(
    monkeypatch, testclient_with_session, mock_jobs_service, fake_data
):
    monkeypatch.setattr(
        "app.api.endpoints.jobs.jobs_service", mock_jobs_service
    )

    def mock_get(*_):
        return None

    mock_jobs_service.get = mock_get

    response = testclient_with_session.get("/api/jobs/2")
    assert response.status_code == 404


@pytest.mark.unit
@pytest.mark.nondestructive
def test_create_job(
    monkeypatch, testclient_with_session, mock_jobs_service, fake_data
):
    monkeypatch.setattr(
        "app.api.endpoints.jobs.jobs_service", mock_jobs_service
    )

    response = testclient_with_session.post(
        "/api/jobs/",
        data=Job.model_validate(fake_data.FAKE_JOB).model_dump_json(),
    )
    assert response.status_code == 200
    payload = response.json()
    assert Job(**payload) == Job.model_validate(fake_data.FAKE_JOB)


@pytest.mark.unit
@pytest.mark.nondestructive
def test_update_job(
    monkeypatch, testclient_with_session, mock_jobs_service, fake_data
):
    monkeypatch.setattr(
        "app.api.endpoints.jobs.jobs_service", mock_jobs_service
    )

    response = testclient_with_session.put("/api/jobs/1", json={"status_id": 3})
    assert response.status_code == 200
    payload = response.json()
    updated_job = Job.model_validate(fake_data.FAKE_JOB)
    updated_job.status_id = "3"
    assert Job(**payload) == updated_job


@pytest.mark.unit
@pytest.mark.nondestructive
@pytest.mark.parametrize("original_status_id", [4, 5, 6])
def test_update_job_ignore_status_id(
    original_status_id,
    monkeypatch,
    testclient_with_session,
    mock_jobs_service,
    fake_data,
):
    monkeypatch.setattr(
        "app.api.endpoints.jobs.jobs_service", mock_jobs_service
    )

    # GIVEN: a job with a status id in range [4, 6]
    def mock_get(*_args, **_kwargs):
        job = fake_data.FAKE_JOB
        # Bypass SQLAlchemy instrumentation to avoid clearing the status relationship
        job.__dict__["status_id"] = original_status_id
        return job

    mock_jobs_service.get = mock_get

    # WHEN: the status_id is updated
    response = testclient_with_session.put("/api/jobs/1", json={"status_id": 3})
    assert response.status_code == 200
    payload = response.json()
    updated_job = Job.model_validate(fake_data.FAKE_JOB)

    # THEN: status_id should stay the same
    updated_job.status_id = str(original_status_id)
    assert Job(**payload) == updated_job


@pytest.mark.unit
@pytest.mark.nondestructive
def test_update_job_404(
    monkeypatch, testclient_with_session, mock_jobs_service, fake_data
):
    monkeypatch.setattr(
        "app.api.endpoints.jobs.jobs_service", mock_jobs_service
    )

    def mock_get(*_args, **_kwargs):
        return None

    mock_jobs_service.get = mock_get
    response = testclient_with_session.put("/api/jobs/1", json={"status_id": 3})
    assert response.status_code == 404


@pytest.mark.unit
@pytest.mark.nondestructive
def test_update_job_requires_login(
    monkeypatch, testclient, mock_jobs_service, fake_data
):
    monkeypatch.setattr(
        "app.api.endpoints.jobs.jobs_service", mock_jobs_service
    )
    original_status_id = fake_data.FAKE_JOB.status_id

    # WHEN: an update is sent without a session
    response = testclient.put("/api/jobs/1", json={"status_id": 3})

    # THEN: it is rejected and the job is left alone
    assert response.status_code == 401
    assert fake_data.FAKE_JOB.status_id == original_status_id


@pytest.mark.unit
@pytest.mark.nondestructive
def test_get_job_error(
    monkeypatch, testclient_with_session, mock_jobs_service, fake_data
):
    monkeypatch.setattr(
        "app.api.endpoints.jobs.jobs_service", mock_jobs_service
    )

    response = testclient_with_session.get("/api/jobs/error/1")
    assert response.status_code == 200
    payload = response.json()
    assert payload == ""


@pytest.mark.unit
@pytest.mark.nondestructive
def test_get_job_error_404(
    monkeypatch, testclient_with_session, mock_jobs_service, fake_data
):
    monkeypatch.setattr(
        "app.api.endpoints.jobs.jobs_service", mock_jobs_service
    )

    def mock_get(*_args, **_kwargs):
        return None

    mock_jobs_service.get = mock_get

    response = testclient_with_session.get("/api/jobs/error/1")
    assert response.status_code == 404
