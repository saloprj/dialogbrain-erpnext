import frappe


def execute():
	"""Reconcile used to count DialogBrain's HTTP 429 against the thread that met it, so a busy
	workspace ended with hundreds of threads skipped "after 5 failures" that never failed on
	their own. Those records are dropped (the threads are checked again on the next pass);
	real failures are kept. Idempotent."""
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
	kept = {k: r for k, r in failures.items() if "HTTP 429" not in str((r or {}).get("error") or "")}
	if len(kept) == len(failures):
		return
	frappe.db.set_single_value(settings, "reconcile_failures", frappe.as_json(kept) if kept else None)
	if not kept:
		frappe.db.set_single_value(settings, "reconcile_status", "OK")
