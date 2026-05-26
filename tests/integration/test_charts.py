import pytest
import uuid
import json
import os
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import HTTPException, status, UploadFile, Response

from app.modules.auth.schemas import AuthenticatedUser
from app.modules.charts.models import Chart, ChartType
from app.modules.charts.schemas import ChartUploadMetadata
from app.modules.charts.api import upload_chart, list_charts, get_unique_tags, get_chart, delete_chart, download_chart
from app.modules.charts.service import ChartService

@pytest.fixture
def anyio_backend():
    return "asyncio"

def make_user(org_id: str, roles=None, user_id=None) -> AuthenticatedUser:
    return AuthenticatedUser(
        id=user_id or str(uuid.uuid4()),
        organization_id=org_id,
        email="scientist@ngo.org",
        full_name="Ocean Scientist",
        roles=roles or ["member"],
    )

# ── Test 1: Upload PNG válido retorna 201 con metadata ─────────────────────
@pytest.mark.anyio
async def test_upload_png_success():
    service_mock = AsyncMock(spec=ChartService)
    org_id = str(uuid.uuid4())
    user_id = str(uuid.uuid4())
    user = make_user(org_id, user_id=user_id)

    dummy_chart = Chart(
        id=uuid.uuid4(),
        organization_id=uuid.UUID(org_id),
        uploaded_by=uuid.UUID(user_id),
        title="Valid PNG",
        description="Test description",
        chart_type=ChartType.PNG,
        storage_url="/mock/path.png",
        file_size_bytes=100,
        file_hash="mockhash",
        tags=["tag1"],
        dataset_id=None,
        r_package="ggplot2",
        is_interactive=False,
        is_deleted=False,
        created_at=datetime.now(timezone.utc),
    )
    # service.upload_chart returns (Chart, is_duplicate)
    service_mock.upload_chart.return_value = (dummy_chart, False)

    file_mock = AsyncMock(spec=UploadFile)
    file_mock.filename = "test.png"
    file_mock.content_type = "image/png"
    file_mock.read.return_value = b"pngbytes"

    response_mock = MagicMock(spec=Response)

    result = await upload_chart(
        response=response_mock,
        file=file_mock,
        title="Valid PNG",
        description="Test description",
        tags='["tag1"]',
        dataset_id=None,
        r_package="ggplot2",
        is_interactive=False,
        current_user=user,
        service=service_mock,
    )

    assert result.title == "Valid PNG"
    assert result.chart_type == ChartType.PNG
    service_mock.upload_chart.assert_called_once()


# ── Test 2: Upload HTML sanitiza scripts no permitidos ────────────────────
@pytest.mark.anyio
async def test_html_sanitization_script_domains():
    from app.modules.charts.service import ChartService
    service = ChartService(MagicMock())

    # Allowed CDN script
    allowed_html = '<script src="https://cdn.plot.ly/plotly-2.12.1.min.js"></script><div>Chart</div>'
    sanitized = service.sanitize_html_content(allowed_html)
    assert "cdn.plot.ly" in sanitized

    # Disallowed external script
    disallowed_html = '<script src="https://malicious.com/hack.js"></script><div>Chart</div>'
    sanitized_disallowed = service.sanitize_html_content(disallowed_html)
    assert "malicious.com" not in sanitized_disallowed
    assert "script" not in sanitized_disallowed or "src" not in sanitized_disallowed


# ── Test 3: Upload >10MB retorna 413 ───────────────────────────────────────
@pytest.mark.anyio
async def test_upload_exceeds_max_size():
    from app.modules.charts.service import ChartService
    service = ChartService(MagicMock())
    user = make_user(str(uuid.uuid4()))
    metadata = ChartUploadMetadata(title="Large Chart")

    # Exceeds 10MB
    large_bytes = b"0" * (10 * 1024 * 1024 + 1)

    with pytest.raises(HTTPException) as exc:
        await service.upload_chart(
            file_bytes=large_bytes,
            filename="large.png",
            content_type="image/png",
            metadata=metadata,
            current_user=user,
        )
    assert exc.value.status_code == status.HTTP_413_REQUEST_ENTITY_TOO_LARGE


# ── Test 4: MIME no permitido retorna 415 ─────────────────────────────────
@pytest.mark.anyio
async def test_upload_unsupported_mime():
    from app.modules.charts.service import ChartService
    service = ChartService(MagicMock())
    user = make_user(str(uuid.uuid4()))
    metadata = ChartUploadMetadata(title="Invalid MIME")

    with pytest.raises(HTTPException) as exc:
        await service.upload_chart(
            file_bytes=b"bytes",
            filename="unsafe.exe",
            content_type="application/x-msdownload",
            metadata=metadata,
            current_user=user,
        )
    assert exc.value.status_code == status.HTTP_415_UNSUPPORTED_MEDIA_TYPE


# ── Test 5: Duplicado mismo SHA256 + org retorna 200 con header X-Duplicate ─
@pytest.mark.anyio
async def test_upload_duplicate_chart():
    service_mock = AsyncMock(spec=ChartService)
    org_id = str(uuid.uuid4())
    user = make_user(org_id)

    dummy_chart = Chart(
        id=uuid.uuid4(),
        organization_id=uuid.UUID(org_id),
        uploaded_by=uuid.UUID(user.id),
        title="Duplicate",
        chart_type=ChartType.PNG,
        storage_url="/mock/path.png",
        file_size_bytes=100,
        file_hash="duplicatehash",
        tags=[],
        is_deleted=False,
        created_at=datetime.now(timezone.utc),
    )
    # is_duplicate = True
    service_mock.upload_chart.return_value = (dummy_chart, True)

    file_mock = AsyncMock(spec=UploadFile)
    file_mock.filename = "test.png"
    file_mock.content_type = "image/png"
    file_mock.read.return_value = b"pngbytes"

    response_mock = MagicMock(spec=Response)
    headers_dict = {}
    response_mock.headers = headers_dict

    result = await upload_chart(
        response=response_mock,
        file=file_mock,
        title="Duplicate",
        description=None,
        tags=None,
        dataset_id=None,
        r_package=None,
        is_interactive=False,
        current_user=user,
        service=service_mock,
    )

    assert result.title == "Duplicate"
    assert response_mock.status_code == status.HTTP_200_OK
    assert headers_dict.get("X-Duplicate") == "true"


# ── Test 6: GET /charts solo retorna charts de la organización del JWT ───
@pytest.mark.anyio
async def test_list_charts_tenant_isolation():
    service_mock = AsyncMock(spec=ChartService)
    org_id = str(uuid.uuid4())
    user = make_user(org_id)

    await list_charts(
        chart_type=None,
        tags=None,
        dataset_id=None,
        r_package=None,
        uploaded_by=None,
        current_user=user,
        service=service_mock,
    )

    # Verify that the service lists charts using the current user context
    service_mock.list_charts.assert_called_once()
    call_kwargs = service_mock.list_charts.call_args[1]
    assert call_kwargs.get("current_user") == user


# ── Test 7: DELETE solo funciona para uploader o admin ────────────────────
@pytest.mark.anyio
async def test_delete_chart_permissions():
    from app.modules.charts.service import ChartService
    from app.modules.charts.repository import ChartRepository
    
    repo_mock = AsyncMock(spec=ChartRepository)
    repo_mock.session = AsyncMock()
    service = ChartService(repo_mock)

    chart_id = uuid.uuid4()
    org_id = uuid.uuid4()
    uploader_id = uuid.uuid4()

    dummy_chart = Chart(
        id=chart_id,
        organization_id=org_id,
        uploaded_by=uploader_id,
        title="Delete Me",
        storage_url="mock_path",
        is_deleted=False,
    )
    repo_mock.get_chart_by_id.return_value = dummy_chart
    repo_mock.soft_delete_chart.return_value = None

    # 1. Non-uploader, non-admin should raise 403 Forbidden
    other_user = make_user(str(org_id), roles=["member"])
    with pytest.raises(HTTPException) as exc:
        await service.delete_chart(chart_id, other_user)
    assert exc.value.status_code == status.HTTP_403_FORBIDDEN

    # 2. Uploader should succeed
    uploader_user = make_user(str(org_id), roles=["member"], user_id=str(uploader_id))
    with patch("os.path.exists", return_value=False):
        await service.delete_chart(chart_id, uploader_user)
    repo_mock.soft_delete_chart.assert_called_once_with(chart_id)

    # 3. Admin should succeed even if not uploader
    repo_mock.soft_delete_chart.reset_mock()
    admin_user = make_user(str(org_id), roles=["admin"])
    with patch("os.path.exists", return_value=False):
        await service.delete_chart(chart_id, admin_user)
    repo_mock.soft_delete_chart.assert_called_once_with(chart_id)


# ── Test 8: Chart con is_deleted=true retorna 404 ──────────────────────────
@pytest.mark.anyio
async def test_get_chart_not_found_or_deleted():
    from app.modules.charts.service import ChartService
    from app.modules.charts.repository import ChartRepository

    repo_mock = AsyncMock(spec=ChartRepository)
    service = ChartService(repo_mock)

    chart_id = uuid.uuid4()
    user = make_user(str(uuid.uuid4()))

    # Repo returns None because chart is deleted or not found
    repo_mock.get_chart_by_id.return_value = None

    with pytest.raises(HTTPException) as exc:
        await service.get_chart_metadata_and_url(chart_id, user)
    assert exc.value.status_code == status.HTTP_404_NOT_FOUND
