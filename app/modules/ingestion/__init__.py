"""
Ingestion Module

This module handles the core pipeline for receiving, validating, and persisting 
environmental observation data (both manual and bulk uploads).

ARCHITECTURAL DECISION - SENSORS AND SITES:
Note that `Sensors`, `MonitoringStations`, and `MarineSites` models and logic 
are explicitly housed within this module rather than `Catalog`. 

This is intentional: while they act as metadata/lookup entities, their lifecycle 
and primary domain context are tightly coupled to the physical data ingestion 
streams. Any cross-module dependency (such as the Analytics engine or Alerting 
system in Phase 2) MUST import `Sensors` and `MarineSites` from this module 
(`app.modules.ingestion`) without ambiguity.
"""
