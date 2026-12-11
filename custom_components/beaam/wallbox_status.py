"""Derived live values for a Beaam charging point.

Pure functions without Home Assistant imports, so the rules can be checked
without a running HA. They turn the raw CHARGING_POINT_AC states (and the
charging-mode setting) into values a person can read at a glance.

NEOOM does not document the values of CP_STATE_CODE and EV_STATE_CODE. Seen on
a Compleo Solo N+ so far: CP_STATE_CODE AVAILABLE / CHARGING / UNAVAILABLE,
EV_STATE_CODE STANDBY / CONNECTED / CHARGING.

CP_STATE_CODE UNAVAILABLE with a vehicle still connected matched the station's
own OCPP state "Finishing": the charging process has ended and the station waits
for the cable to be unplugged. It starts no new process - not even for later
solar surplus - until the vehicle has been disconnected longer than the
station's disconnect timeout (30 s on a Compleo) and plugged in again. So it is
reported as its own status. Otherwise the status is built from EV_STATE_CODE and
the measured power first, and CP_STATE_CODE is only a fallback.
"""

# Above this power a charging point counts as charging. Standby draw of the
# station itself stays well below it.
CHARGING_POWER_THRESHOLD_W = 100

# Above this current a phase counts as in use.
PHASE_CURRENT_THRESHOLD_A = 1.0

STATUS_AVAILABLE = "available"
STATUS_WAITING_FOR_SOLAR = "waiting_for_solar"
STATUS_CONNECTED = "connected"
STATUS_FINISHED = "finished"
STATUS_NOT_READY = "not_ready"
STATUS_CHARGING_SOLAR = "charging_solar"
STATUS_CHARGING_FAST = "charging_fast"
STATUS_CHARGING = "charging"
STATUS_ERROR = "error"
STATUS_OFFLINE = "offline"
STATUS_UNKNOWN = "unknown"

STATUS_OPTIONS = [
    STATUS_AVAILABLE,
    STATUS_WAITING_FOR_SOLAR,
    STATUS_CONNECTED,
    STATUS_FINISHED,
    STATUS_NOT_READY,
    STATUS_CHARGING_SOLAR,
    STATUS_CHARGING_FAST,
    STATUS_CHARGING,
    STATUS_ERROR,
    STATUS_OFFLINE,
    STATUS_UNKNOWN,
]

MODE_SOLAR = "EXCESS_CONSUMPTION"
MODE_FAST = "FAST_CHARGING"

_EV_PLUGGED = {"CONNECTED", "CHARGING", "SUSPENDED", "SUSPENDEDEV", "SUSPENDEDEVSE"}
_EV_UNPLUGGED = {"STANDBY", "DISCONNECTED", "AVAILABLE"}
_CP_FAULT = {"FAULTED", "ERROR", "FAULTY"}
_CP_BLOCKED = {"UNAVAILABLE"}


def state_map(payload):
    """{key: value} from a /things/{id}/states payload."""
    return {s.get("key"): s.get("value") for s in (payload or {}).get("states", [])}


def _number(value):
    if isinstance(value, bool) or value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _upper(value):
    return str(value).strip().upper() if value not in (None, "") else None


def charging_status(states, mode=None):
    """One readable status out of the raw charging-point states.

    states: {key: value} of the charging point; mode: OPERATING_MODE_EMS value.
    """
    if not states:
        return STATUS_UNKNOWN

    if states.get("CONNECTION") is False:
        return STATUS_OFFLINE

    errors = states.get("ERROR_CODES")
    if isinstance(errors, list) and any(str(e).strip() for e in errors):
        return STATUS_ERROR

    cp = _upper(states.get("CP_STATE_CODE"))
    ev = _upper(states.get("EV_STATE_CODE"))
    power = _number(states.get("ACTIVE_POWER"))

    if power is not None and power >= CHARGING_POWER_THRESHOLD_W:
        if mode == MODE_SOLAR:
            return STATUS_CHARGING_SOLAR
        if mode == MODE_FAST:
            return STATUS_CHARGING_FAST
        return STATUS_CHARGING

    if cp in _CP_FAULT:
        return STATUS_ERROR

    plugged = None
    if ev in _EV_PLUGGED:
        plugged = True
    elif ev in _EV_UNPLUGGED:
        plugged = False
    elif cp == "AVAILABLE":
        plugged = False
    elif cp == "CHARGING":
        plugged = True

    if cp in _CP_BLOCKED:
        # The station takes no new charging process in this state.
        return STATUS_FINISHED if plugged else STATUS_NOT_READY

    if plugged is None:
        return STATUS_UNKNOWN
    if not plugged:
        return STATUS_AVAILABLE
    if mode == MODE_SOLAR:
        return STATUS_WAITING_FOR_SOLAR
    return STATUS_CONNECTED


def active_phases(states):
    """Number of phases currently carrying charging current (0-3), or None."""
    currents = [_number(states.get(f"CURRENT_P{i}")) for i in (1, 2, 3)]
    if all(c is None for c in currents):
        return None
    return sum(1 for c in currents if c is not None and c >= PHASE_CURRENT_THRESHOLD_A)


def session_energy_kwh(states):
    """Energy of the current (or last) charging process in kWh, or None."""
    wh = _number(states.get("CHARGING_PROCESS_ENERGY"))
    return None if wh is None else round(wh / 1000, 2)


def session_duration_text(states):
    """Duration of the current charging process as 'h:mm', or None."""
    seconds = _number(states.get("CHARGING_TIME"))
    if seconds is None or seconds < 0:
        return None
    minutes = int(seconds // 60)
    return f"{minutes // 60}:{minutes % 60:02d}"
