# tests/integration/test_monitorea.py
# Integration tests for FUNDEMAR MONITOREA reporting capabilities on Oceanus.

import pytest
import uuid
import time
import os
from datetime import datetime, timezone, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import HTTPException, status

from app.modules.auth.schemas import AuthenticatedUser
from app.modules.charts.models import Report, TipoInforme, Ecosistema
from app.modules.charts.schemas import ReportCreate
from app.modules.charts.repository import ReportRepository
from app.modules.charts.service import ReportService
from app.modules.charts.api import create_report, list_reports, get_report, download_report

@pytest.fixture
def anyio_backend():
    return "asyncio"


def make_user(org_id: str, roles=None, user_id=None) -> AuthenticatedUser:
    return AuthenticatedUser(
        id=user_id or str(uuid.uuid4()),
        organization_id=org_id,
        email="cientifico@fundemar.org",
        full_name="Scientist",
        roles=roles or ["scientist"],
    )


# ── Test 1: Aislamiento Multi-Tenant de Reportes ────────────────────────────
@pytest.mark.anyio
async def test_aislamiento_tenant_report_data():
    org_a = str(uuid.uuid4())
    org_b = str(uuid.uuid4())
    user_a = make_user(org_a)
    user_b = make_user(org_b)
    
    session_mock = MagicMock()
    repo = ReportRepository(session_mock)
    service = ReportService(repo)
    
    report_a = Report(
        id=uuid.uuid4(),
        organization_id=uuid.UUID(org_a),
        tipo=TipoInforme.CAMPAÑA_SITIO,
        titulo="Report A",
        ecosistemas_incluidos=[Ecosistema.CORAL],
        sitios_incluidos=[],
        formato_salida="html_interactivo",
        creado_por=uuid.UUID(user_a.id),
        status="completed",
        created_at=datetime.now(timezone.utc),
    )
    
    # Mock repository behavior
    async def mock_get_report(org_id, report_id):
        if org_id == uuid.UUID(org_a):
            return report_a
        return None
        
    repo.get_report_by_id = mock_get_report
    
    # User A can get their report metadata and signed URL
    res_a = await service.get_report_metadata_and_url(report_a.id, user_a)
    assert res_a.titulo == "Report A"
    assert res_a.signed_url is not None
    
    # User B from another tenant gets 404 (isolation enforced)
    with pytest.raises(HTTPException) as exc:
        await service.get_report_metadata_and_url(report_a.id, user_b)
    assert exc.value.status_code == status.HTTP_404_NOT_FOUND


# ── Test 2: HTML Sanitization (Bleach whitelist enforcement) ───────────────
@pytest.mark.anyio
async def test_informe_html_sanitizado():
    service = ReportService(MagicMock())
    
    # Allowed scripts inside CDNs
    allowed_html = '<html><script src="https://cdn.plot.ly/plotly-2.12.1.min.js"></script><div>Chart</div></html>'
    sanitized = service.sanitize_html_content(allowed_html)
    assert "cdn.plot.ly" in sanitized
    assert "div" in sanitized
    
    # Disallowed external script
    disallowed_html = '<html><script src="https://unsafe-domain.com/malicious.js"></script><div>Unsafe</div></html>'
    sanitized_bad = service.sanitize_html_content(disallowed_html)
    assert "unsafe-domain.com" not in sanitized_bad
    assert "script" not in sanitized_bad or "src" not in sanitized_bad



# ── Test 3: Signed URL HMAC validation & Expiration ────────────────────────
@pytest.mark.anyio
async def test_firma_hmac_informe_expira():
    service = ReportService(MagicMock())
    report_id = uuid.uuid4()
    
    # Generate signed URL
    signed_url = service.generate_report_signed_url(report_id)
    assert "signature=" in signed_url
    assert "expires=" in signed_url
    
    # Parse signature and expires from url
    from urllib.parse import urlparse, parse_qs
    parsed = urlparse(signed_url)
    qs = parse_qs(parsed.query)
    expires = int(qs["expires"][0])
    signature = qs["signature"][0]
    
    # Valid signature passes
    assert service.verify_report_signed_url(report_id, expires, signature) is True
    
    # Tampered signature fails
    assert service.verify_report_signed_url(report_id, expires, signature + "tamper") is False
    
    # Expired link fails
    expired_time = int(time.time()) - 10
    expired_signature = service.generate_report_signed_url(report_id) # Regenerates fresh signature
    assert service.verify_report_signed_url(report_id, expired_time, signature) is False


# ── Test 4: R Engine Fallback execution ─────────────────────────────────────
@pytest.mark.anyio
async def test_informe_r_fallback():
    org_id = uuid.uuid4()
    user = make_user(str(org_id))
    
    report = Report(
        id=uuid.uuid4(),
        organization_id=org_id,
        tipo=TipoInforme.CAMPAÑA_SITIO,
        titulo="Test Fallback",
        ecosistemas_incluidos=[Ecosistema.CORAL],
        sitios_incluidos=[],
        formato_salida="html_interactivo",
        creado_por=uuid.UUID(user.id),
        status="pending",
        created_at=datetime.now(timezone.utc),
    )
    
    service = ReportService(MagicMock())
    
    # Patch shutil.which to return None so that Rscript is not found, triggering mock fallback
    with patch("shutil.which", return_value=None):
        file_path = await service.generate_report_file(report)
        assert file_path is not None
        assert os.path.exists(file_path)
        
        # Read the file content to verify it matches mock HTML
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
        assert "Plotly.newPlot" in content
        assert "Test Fallback" in content
        
        # Clean up temporary test file
        if os.path.exists(file_path):
            os.remove(file_path)
