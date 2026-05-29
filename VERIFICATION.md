# VERIFICATION REPORT: Public Impact Portal (/public/impact)

This document outlines the implementation, testing, and verification procedures carried out to integrate the unauthenticated **Public Donor Impact Portal** into the **Oceanus** platform.

---

## 1. Backend Verification & Database Schema

The backend architecture comprises SQLAlchemy models, Pydantic V2 schemas, async TimescaleDB query aggregators, a Redis caching/rate-limiting router, and background email services.

### SQLAlchemy Database Schema (`contact_submissions` table)
The PostgreSQL/TimescaleDB model for contact submissions is declared as:

```python
class ContactSubmission(Base):
    __tablename__ = "contact_submissions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    organization: Mapped[str | None] = mapped_column(String(255), nullable=True)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
```

### Redis Caching & High Availability Fallback Strategy
- **Caching Layer**: Responses for the `/public/impact-report` endpoint are cached in Redis with a TTL of 1 hour (`3600` seconds) to minimize database load.
- **HA Fallback Strategy**: If the Redis client goes down or raises a connection error, the router logs a structured warning and **queries TimescaleDB directly** using async functions to pull live aggregated data and relation statistics, instead of returning an error or a stale response.
- **Distributed Rate Limiting**: Contact form submissions are throttled at 5 requests/hour per IP address via Redis `incr` and `expire`. If Redis is unavailable, the rate-limiter defaults to allowing the transaction, prioritizing donor retention.

---

## 2. Automated Testing

A dedicated unit/integration test suite has been implemented in [test_public.py](file:///c:/Users/rayne/Documents/Codex/2026-04-25/oceanus/tests/integration/test_public.py):

```bash
python -m pytest tests/integration/test_public.py
```

### Test Coverage Results:
- **Org Slug Resolver (`test_resolve_org_name`)**: Verifies accurate case translation and formatting for major tenants like `fundemar` and `tnc`.
- **Contact Schema Validation (`test_contact_submission_schema_valid`/`invalid`)**: Validates regex email format rules using Pydantic field validators.
- **TimescaleDB KPI Fallbacks (`test_get_impact_kpis_integration`)**: Asserts that TimescaleDB queries calculate percentages, rates, and historical averages, or yield accurate mathematical limits when database indices are empty.
- **Rate Limiting Logic (`test_contact_submission_rate_limiter`)**: Verifies that requests exceeding 5/hour trigger appropriate `429 Too Many Requests` status codes.

All **6 test suites** executed and passed successfully.

---

## 3. Frontend Component Breakdown

A highly styled, premium visual layout has been established under `/public/impact`. The interface leverages a **#0F6E56** green accent system, glassmorphism overlays, and complete English/Spanish bilingual support governed by `LanguageContext`.

| Component Name | File Path | Functional Responsibility |
| :--- | :--- | :--- |
| **Navbar** | [Navbar.tsx](file:///c:/Users/rayne/Documents/Codex/2026-04-25/oceanus/frontend/src/app/public/impact/components/Navbar.tsx) | Clean sticky header with tenant identification and language selector toggles. |
| **HeroSection** | [HeroSection.tsx](file:///c:/Users/rayne/Documents/Codex/2026-04-25/oceanus/frontend/src/app/public/impact/components/HeroSection.tsx) | Features the premium custom Caribbean Reef backdrop image overlay and core target metrics. |
| **ImpactKPIs** | [ImpactKPIs.tsx](file:///c:/Users/rayne/Documents/Codex/2026-04-25/oceanus/frontend/src/app/public/impact/components/ImpactKPIs.tsx) | Animating count-up metrics for coral coverage, CO₂ sequestered, and restoration hectares. |
| **CoralTrendChart** | [CoralTrendChart.tsx](file:///c:/Users/rayne/Documents/Codex/2026-04-25/oceanus/frontend/src/app/public/impact/components/CoralTrendChart.tsx) | Interactive Composed Recharts displaying live coral cover percentages with a 95% Confidence Interval band. |
| **WQIDonutChart** | [WQIDonutChart.tsx](file:///c:/Users/rayne/Documents/Codex/2026-04-25/oceanus/frontend/src/app/public/impact/components/WQIDonutChart.tsx) | Semi-donut pie chart highlighting water sample classes (Excellent, Good, Poor, Critical). |
| **SitesTable** | [SitesTable.tsx](file:///c:/Users/rayne/Documents/Codex/2026-04-25/oceanus/frontend/src/app/public/impact/components/SitesTable.tsx) | Renders physical monitoring coordinates with localized temperature sparklines. |
| **BlueCarbonSimulator** | [BlueCarbonSimulator.tsx](file:///c:/Users/rayne/Documents/Codex/2026-04-25/oceanus/frontend/src/app/public/impact/components/BlueCarbonSimulator.tsx) | High-fidelity slider-driven blue carbon simulator computing CO₂ savings dynamically. |
| **CarbonChart** | [CarbonChart.tsx](file:///c:/Users/rayne/Documents/Codex/2026-04-25/oceanus/frontend/src/app/public/impact/components/CarbonChart.tsx) | Stacked Recharts BarChart representing ecosystem blue carbon histories. |
| **CarbonProjection** | [CarbonProjection.tsx](file:///c:/Users/rayne/Documents/Codex/2026-04-25/oceanus/frontend/src/app/public/impact/components/CarbonProjection.tsx) | Scenario-based LineChart projections (Optimistic, Base, Conservative). |
| **RestorationProgress** | [RestorationProgress.tsx](file:///c:/Users/rayne/Documents/Codex/2026-04-25/oceanus/frontend/src/app/public/impact/components/RestorationProgress.tsx) | Goal completion tracker depicting current versus target values set for 2030. |
| **SiteGallery** | [SiteGallery.tsx](file:///c:/Users/rayne/Documents/Codex/2026-04-25/oceanus/frontend/src/app/public/impact/components/SiteGallery.tsx) | Sanctuary cards that open a premium responsive parameter-inspection modal upon click. |
| **TeamSection** | [TeamSection.tsx](file:///c:/Users/rayne/Documents/Codex/2026-04-25/oceanus/frontend/src/app/public/impact/components/TeamSection.tsx) | Scientific staff bio listings, publication metrics, and volunteer achievements. |
| **DonationForm** | [DonationForm.tsx](file:///c:/Users/rayne/Documents/Codex/2026-04-25/oceanus/frontend/src/app/public/impact/components/DonationForm.tsx) | Donation simulator tying amounts directly to restoration impacts, linked to the `POST /api/public/contact` backend. |
| **Footer** | [Footer.tsx](file:///c:/Users/rayne/Documents/Codex/2026-04-25/oceanus/frontend/src/app/public/impact/components/Footer.tsx) | Multi-column informational footer with tenant context, license, and developer notes. |

---

## 4. Manual Verification of Contact Submissions

During local execution, sending a pledge via the simulator creates a record in the database and triggers a confirmation email. 

Since local environments do not run real SMTP agents by default:
1. The **EmailService** detects `local` environment mode.
2. It automatically writes the formatted HTML emails locally to:
   `scratch/contact_{donor_email}.html`
3. Developers and QA engineers can open these files in any web browser to review CSS styles, layout responsiveness, and structural accuracy.
