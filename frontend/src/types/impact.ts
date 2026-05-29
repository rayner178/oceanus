export interface KPIDeltas {
  sites_monitored: number;
  sites_monitored_delta_pct: number;
  live_coral_cover_pct: number;
  live_coral_cover_pct_delta_pct: number;
  co2_sequestered_tonnes: number;
  co2_sequestered_tonnes_delta_pct: number;
  hectares_restored: number;
  hectares_restored_delta_pct: number;
  ecological_alerts: number;
  ecological_alerts_delta_pct: number;
  species_observed: number;
  species_observed_delta_pct: number;
}

export interface CoralTrendPoint {
  year: number;
  mean: number;
  ci_low: number;
  ci_high: number;
}

export interface CarbonEcosystemPoint {
  year: number;
  mangroves: number;
  seagrass: number;
}

export interface WQIDistribution {
  excellent: number;
  good: number;
  poor: number;
  critical: number;
}

export interface PrioritySitePoint {
  name: string;
  region: string;
  coral_pct: number;
  wqi_label: string;
  dhw: number;
  status: "normal" | "warning" | "critical";
  temp_sparkline: number[];
}

export interface RestorationGoal {
  name_es: string;
  name_en: string;
  current: number;
  target: number;
  unit: string;
}

export interface CarbonProjectionPoint {
  year: number;
  optimistic: number;
  base: number;
  conservative: number;
}

export interface ImpactReportResponse {
  kpis: KPIDeltas;
  coral_trend: CoralTrendPoint[];
  carbon_by_ecosystem: CarbonEcosystemPoint[];
  wqi_distribution: WQIDistribution;
  priority_sites: PrioritySitePoint[];
  restoration_goals: RestorationGoal[];
  carbon_projection: CarbonProjectionPoint[];
}
