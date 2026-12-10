import frappe


def execute():
	"""Reconcile used to count DialogBrain's HTTP 429 against the thread that met it, so a busy
	workspace ended with hundreds of threads skipped "after 5 failures" that never failed on
	their own. Their counts are reset (the record and its ``date_from`` stay, so the next pass
	re-reads each of them from the date it was first missed); real failures are untouched.
	Idempotent."""
	from dialogbrain.sync.reconcile import _status_text

	settings = "DialogBrain Settings"
	value = frappe.db.get_single_value(settings, "reconcile_failures")
	if not value:
		return
	try:
		failures = frappe.parse_json(value)
	except Exception:  # noqa: BLE001 - a corrupt value is left for reconcile to replace
		return
	if not isinstance(failures, dict):
		return
	changed = False
	for record in failures.values():
		if isinstance(record, dict) and "HTTP 429" in str(record.get("error") or ""):
			if record.get("count"):
				record["count"] = 0
				changed = True
	if not changed:
		return
	frappe.db.set_single_value(settings, "reconcile_failures", frappe.as_json(failures))
	frappe.db.set_single_value(settings, "reconcile_status", _status_text(failures))
