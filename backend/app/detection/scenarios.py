"""
Synthetic security event generators.

IMPORTANT: These generators produce fabricated, demo-only event records.
No real network activity, scanning, or exploitation is performed. All data
is invented for the purpose of exercising the detection/correlation/AI
pipeline in a safe, controlled way.
"""
import random
from datetime import datetime, timedelta, timezone
from typing import Optional

from app.models.models import SecurityEvent, SeverityEnum

DEMO_USERS = ["j.smith", "a.patel", "m.jones", "r.chen", "k.owens"]
SUSPICIOUS_IPS = ["203.0.113.45", "198.51.100.23", "192.0.2.77"]
NORMAL_IPS = ["10.0.0.12", "10.0.0.34", "10.0.0.56"]
INTERNAL_TARGETS = ["FILE-SRV-01", "APP-SRV-02", "DB-SRV-01", "WORKSTATION-114"]


def _mk(ts, event_type, source_ip, target, username, severity, details, tag):
    return SecurityEvent(
        timestamp=ts,
        event_type=event_type,
        source_ip=source_ip,
        target=target,
        username_involved=username,
        severity=severity,
        details=details,
        is_demo_data=True,
        scenario_tag=tag,
    )


def scenario_brute_force(base: datetime) -> list:
    """1. Brute-force authentication activity"""
    events = []
    ip = random.choice(SUSPICIOUS_IPS)
    user = random.choice(DEMO_USERS)
    for i in range(6):
        ts = base + timedelta(seconds=i * 7)
        events.append(_mk(ts, "FAILED_LOGIN", ip, "AUTH-SERVER", user,
                           SeverityEnum.MEDIUM,
                           f"Failed login attempt #{i+1} for user {user} from {ip}",
                           "brute_force"))
    return events


def scenario_unusual_source_login(base: datetime) -> list:
    """2. Suspicious login from unusual source"""
    ip = random.choice(SUSPICIOUS_IPS)
    user = random.choice(DEMO_USERS)
    return [_mk(base, "SUCCESSFUL_LOGIN", ip, "AUTH-SERVER", user,
                SeverityEnum.MEDIUM,
                f"Successful login for {user} from unusual/unrecognized source {ip} (geo/asn mismatch, simulated)",
                "unusual_source_login")]


def scenario_port_scan(base: datetime) -> list:
    """3. Simulated port scanning activity (synthetic log entries only)"""
    events = []
    ip = random.choice(SUSPICIOUS_IPS)
    target = random.choice(INTERNAL_TARGETS)
    for i, port in enumerate([22, 80, 443, 445, 3389, 8080]):
        ts = base + timedelta(seconds=i * 2)
        events.append(_mk(ts, "PORT_SCAN", ip, target, None,
                           SeverityEnum.MEDIUM,
                           f"Synthetic log entry: connection attempt to port {port} on {target} from {ip}",
                           "port_scan"))
    return events


def scenario_suspicious_file_activity(base: datetime) -> list:
    user = random.choice(DEMO_USERS)
    target = random.choice(INTERNAL_TARGETS)
    return [_mk(base, "SUSPICIOUS_FILE_ACCESS", None, target, user,
                SeverityEnum.HIGH,
                f"Unusual bulk file access pattern by {user} on {target} (simulated indicator)",
                "suspicious_file")]


def scenario_brute_force_then_success(base: datetime) -> list:
    """5. Multiple failed logins followed by successful login"""
    events = scenario_brute_force(base)
    ip = events[0].source_ip
    user = events[0].username_involved
    success_ts = events[-1].timestamp + timedelta(seconds=15)
    events.append(_mk(success_ts, "SUCCESSFUL_LOGIN", ip, "AUTH-SERVER", user,
                       SeverityEnum.HIGH,
                       f"Successful login for {user} from {ip} immediately after repeated failures",
                       "brute_force_then_success"))
    return events


def scenario_multi_stage_credential_attack(base: datetime) -> list:
    """6. Combined multi-stage credential attack scenario (matches PDF example)"""
    ip = random.choice(SUSPICIOUS_IPS)
    user = random.choice(DEMO_USERS)
    target = random.choice(INTERNAL_TARGETS)
    events = []
    t = base
    for i in range(3):
        events.append(_mk(t, "FAILED_LOGIN", ip, "AUTH-SERVER", user, SeverityEnum.MEDIUM,
                           f"Failed login attempt #{i+1} for {user} from {ip}", "multi_stage"))
        t += timedelta(seconds=6)
    t += timedelta(seconds=20)
    events.append(_mk(t, "SUCCESSFUL_LOGIN", ip, "AUTH-SERVER", user, SeverityEnum.HIGH,
                       f"Successful login for {user} from {ip} following failed attempts", "multi_stage"))
    t += timedelta(seconds=14)
    events.append(_mk(t, "SUSPICIOUS_FILE_ACCESS", ip, target, user, SeverityEnum.HIGH,
                       f"Suspicious file access on {target} by {user} shortly after login", "multi_stage"))
    t += timedelta(seconds=25)
    events.append(_mk(t, "SUSPICIOUS_NETWORK_ACTIVITY", ip, target, user, SeverityEnum.HIGH,
                       f"Unusual outbound network activity from {target} (simulated indicator)", "multi_stage"))
    return events


def scenario_normal_activity(base: datetime, count: int = 5) -> list:
    """Benign baseline traffic so the dashboard shows a realistic mix, not only attacks."""
    events = []
    for i in range(count):
        ts = base + timedelta(minutes=random.randint(1, 240))
        ip = random.choice(NORMAL_IPS)
        user = random.choice(DEMO_USERS)
        events.append(_mk(ts, "SUCCESSFUL_LOGIN", ip, "AUTH-SERVER", user, SeverityEnum.LOW,
                           f"Routine successful login for {user} from known internal host {ip}",
                           "normal"))
    return events


def generate_full_demo_dataset(seed: Optional[int] = None) -> list:
    import random as _r
    if seed is not None:
        _r.seed(seed)
    now = datetime.now(timezone.utc) - timedelta(minutes=30)
    all_events = []
    all_events += scenario_normal_activity(now, count=6)
    all_events += scenario_brute_force_then_success(now + timedelta(minutes=5))
    all_events += scenario_unusual_source_login(now + timedelta(minutes=12))
    all_events += scenario_port_scan(now + timedelta(minutes=15))
    all_events += scenario_multi_stage_credential_attack(now + timedelta(minutes=20))
    all_events += scenario_suspicious_file_activity(now + timedelta(minutes=25))
    all_events.sort(key=lambda e: e.timestamp)
    return all_events
