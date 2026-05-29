# tests/integration/test_public.py
# Integration tests for Oceanus Public Impact Portal & Contact endpoints.

import pytest
import uuid
import re
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import HTTPException, status

from app.modules.public.schemas import ContactSubmissionCreate
from app.modules.public.models import ContactSubmission
from app.modules.public.queries import get_org_id_by_slug, get_impact_kpis, get_coral_trend, get_wqi_distribution
from app.modules.public.router import _resolve_org_name

@pytest.fixture
def anyio_backend():
    return "asyncio"

# ── Test 1: Org Slug Resolver ──────────────────────────────────────────────
def test_resolve_org_name():
    assert _resolve_org_name("fundemar") == "FUNDEMAR"
    assert _resolve_org_name("tnc") == "TNC"
    assert _resolve_org_name("another-org") == "ANOTHER-ORG"

# ── Test 2: Contact Schema Validation ──────────────────────────────────────
def test_contact_submission_schema_valid():
    payload = ContactSubmissionCreate(
        name="John Doe",
        email="john@example.com",
        organization="Jane Foundation",
        message="I want to donate to your seagrass program.",
        org_slug="fundemar"
    )
    assert payload.name == "John Doe"
    assert payload.email == "john@example.com"
    assert payload.organization == "Jane Foundation"
    assert payload.org_slug == "fundemar"

def test_contact_submission_schema_invalid_email():
    with pytest.raises(ValueError) as exc:
        ContactSubmissionCreate(
            name="John Doe",
            email="invalid_email",
            organization="Jane Foundation",
            message="Help the reefs",
            org_slug="fundemar"
        )
    assert "Dirección de correo electrónico inválida" in str(exc.value)

# ── Test 3: get_impact_kpis integration with mocks ────────────────────────
@pytest.mark.anyio
async def test_get_impact_kpis_integration():
    db_mock = AsyncMock()
    
    # Configure mock responses for each query in get_impact_kpis
    mock_sites_res = MagicMock()
    mock_sites_res.scalar_one.return_value = 8
    
    mock_prev_sites_res = MagicMock()
    mock_prev_sites_res.scalar_one.return_value = 6
    
    mock_coral_ind_res = MagicMock()
    mock_coral_ind_res.scalar_one_or_none.return_value = uuid.uuid4()
    
    mock_curr_coral_res = MagicMock()
    mock_curr_coral_res.scalar_one.return_value = 25.4
    
    mock_prev_coral_res = MagicMock()
    mock_prev_coral_res.scalar_one.return_value = 23.2
    
    mock_carbon_res = MagicMock()
    mock_carbon_res.first.return_value = (5000.0, 150.0)
    
    mock_alerts_res = MagicMock()
    mock_alerts_res.scalar_one.return_value = 4
    
    mock_prev_alerts_res = MagicMock()
    mock_prev_alerts_res.scalar_one.return_value = 5
    
    mock_species_res = MagicMock()
    mock_species_res.scalar_one.return_value = 18
    
    mock_prev_species_res = MagicMock()
    mock_prev_species_res.scalar_one.return_value = 12

    db_mock.execute.side_effect = [
        mock_sites_res,
        mock_prev_sites_res,
        mock_coral_ind_res,
        mock_curr_coral_res,
        mock_prev_coral_res,
        mock_carbon_res,
        mock_alerts_res,
        mock_prev_alerts_res,
        mock_species_res,
        mock_prev_species_res
    ]
    
    org_id = uuid.uuid4()
    kpis = await get_impact_kpis(db_mock, org_id)
    
    assert kpis["sites_monitored"] == 8
    assert kpis["live_coral_cover_pct"] == 25.4
    assert kpis["co2_sequestered_tonnes"] == 5000.0
    assert kpis["hectares_restored"] == 150.0
    assert kpis["ecological_alerts"] == 4
    assert kpis["species_observed"] == 18

# ── Test 4: get_coral_trend with fallback ────────────────────────────────
@pytest.mark.anyio
async def test_get_coral_trend_fallback():
    db_mock = AsyncMock()
    
    # Mocking coral indicator query to return None (triggering fallback)
    mock_res = MagicMock()
    mock_res.scalar_one_or_none.return_value = None
    db_mock.execute.return_value = mock_res
    
    trend = await get_coral_trend(db_mock, uuid.uuid4())
    assert len(trend) == 5
    assert trend[0]["year"] == 2021
    assert trend[0]["mean"] == 18.2

# ── Test 5: get_wqi_distribution with fallback ──────────────────────────
@pytest.mark.anyio
async def test_get_wqi_distribution_fallback():
    db_mock = AsyncMock()
    
    # Mocking WQI query to return empty list
    mock_res = MagicMock()
    mock_res.all.return_value = []
    db_mock.execute.return_value = mock_res
    
    dist = await get_wqi_distribution(db_mock, uuid.uuid4())
    assert dist["excellent"] == 4
    assert dist["good"] == 6
    assert dist["poor"] == 1
    assert dist["critical"] == 1

# ── Test 6: Admin Carbon Estimate Schemas ────────────────────────────────
def test_admin_carbon_estimate_schemas():
    from app.modules.public.schemas import BlueCarbonEstimateUpdate, BlueCarbonEstimateResponse
    
    update = BlueCarbonEstimateUpdate(
        mangrove_hectares=55.0,
        seagrass_hectares=145.0,
        restoration_years=12
    )
    assert update.mangrove_hectares == 55.0
    assert update.seagrass_hectares == 145.0
    assert update.restoration_years == 12

    response = BlueCarbonEstimateResponse(
        mangrove_hectares=55.0,
        seagrass_hectares=145.0,
        restoration_years=12,
        total_co2_sequestered=2628.0
    )
    assert response.total_co2_sequestered == 2628.0

