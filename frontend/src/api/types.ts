export type Severity = 'low' | 'medium' | 'high' | 'critical'
export type Role = 'admin' | 'analyst' | 'viewer'
export type AlertStatus = 'new' | 'acknowledged' | 'in_progress' | 'resolved' | 'false_positive'
export type IncidentStatus = 'open' | 'investigating' | 'contained' | 'resolved' | 'closed'

export const SEVERITIES: Severity[] = ['critical', 'high', 'medium', 'low']
export const ALERT_STATUSES: AlertStatus[] = ['new', 'acknowledged', 'in_progress', 'resolved', 'false_positive']
export const INCIDENT_STATUSES: IncidentStatus[] = ['open', 'investigating', 'contained', 'resolved', 'closed']
export const EVENT_TYPES = [
  'login_success', 'login_failure', 'logout', 'privileged_logon', 'sudo_command', 'account_created',
  'account_deleted', 'account_locked', 'group_membership_change', 'log_cleared', 'process_created',
  'service_installed', 'other',
] as const

export interface Page<T> { items: T[]; total: number; limit: number; offset: number }

export interface User {
  id: number; username: string; email: string; full_name: string | null; role: Role
  is_active: boolean; last_login_at: string | null; created_at: string
}
export interface UserBrief { id: number; username: string; full_name: string | null }

export interface SecurityEvent {
  id: number; timestamp: string; received_at: string; host: string; os_type: 'windows' | 'linux' | 'other'
  source: string; event_type: string; severity: Severity; username: string | null; src_ip: string | null
  event_code: string | null; wazuh_rule_level: number | null; message: string
  raw?: Record<string, unknown> | null
}

export interface Alert {
  id: number; rule: string; title: string; description: string; mitre_technique: string | null
  severity: Severity; status: AlertStatus; src_ip: string | null; username: string | null; host: string | null
  event_count: number; first_seen: string; last_seen: string; assignee_id: number | null
  incident_id: number | null; created_at: string; updated_at: string
}
export interface AlertDetail extends Alert { events: SecurityEvent[] }

export interface Note { id: number; author_id: number | null; body: string; created_at: string }
export interface Incident {
  id: number; title: string; description: string; severity: Severity; status: IncidentStatus
  assignee_id: number | null; created_by_id: number | null; created_at: string; updated_at: string
  closed_at: string | null; alert_count: number
}
export interface IncidentDetail extends Incident { alerts: Alert[]; notes: Note[] }

export interface CountItem { key: string; count: number }
export interface TimeBucket { bucket: string; count: number; failures: number }

export interface DashboardSummary {
  hours: number; events_total: number; events_by_severity: Record<Severity, number>
  events_by_os: Record<string, number>; login_failures: number; login_successes: number
  open_alerts: number; open_alerts_by_severity: Record<Severity, number>; open_incidents: number
  top_source_ips: CountItem[]; top_targeted_users: CountItem[]; top_rules: CountItem[]
  timeline: TimeBucket[]; latest_alerts: Alert[]
}

export interface IpInvestigation {
  ip: string; version: number; scope: string; watchlisted: boolean; watchlist_reason: string | null
  total_events: number; first_seen: string | null; last_seen: string | null; login_failures: number
  login_successes: number; risk_score: number; risk_level: Severity; targeted_users: CountItem[]
  hosts: CountItem[]; event_types: CountItem[]; timeline: TimeBucket[]; alerts: Alert[]
  recent_events: SecurityEvent[]
}

export interface SecurityReport {
  generated_at: string; period_from: string; period_to: string; generated_by: string
  events_total: number; events_by_severity: Record<Severity, number>; events_by_type: Record<string, number>
  events_by_host: CountItem[]; alerts_total: number; alerts_by_severity: Record<Severity, number>
  alerts_by_rule: CountItem[]; alerts_by_status: Record<string, number>; incidents_total: number
  incidents_by_status: Record<string, number>; top_attacker_ips: CountItem[]; top_targeted_users: CountItem[]
  critical_alerts: Alert[]; recommendations: string[]
}

export interface WatchlistEntry { id: number; network: string; reason: string; added_by_id: number | null; created_at: string }
export interface AuditEntry { id: number; user_id: number | null; action: string; target: string | null; details: Record<string, unknown> | null; created_at: string }
