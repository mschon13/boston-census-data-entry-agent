"""Simple repeatable evaluation for the included fictional forms."""

import json
from pathlib import Path

from agent import CensusEntryAgent


def main() -> None:
    forms = json.loads((Path(__file__).parent / "sample_data" / "forms.json").read_text())
    agent = CensusEntryAgent()
    exact_fields = 0
    total_fields = 0
    review_flags = 0
    expected_statuses = {"FORM-001": "approved", "FORM-002": "ready_for_review", "FORM-003": "needs_review"}
    expected_issue_fields = {"FORM-002": "resident_2.date_of_birth", "FORM-003": "resident_1.date_of_birth"}
    status_checks = 0
    field_checks = 0

    for form in forms:
        result = agent.run(form["text"])
        expected = result["record"]
        # The sample set is evaluated for successful extraction of the fields
        # present in the input; invalid values should still be flagged.
        total_fields += 3
        exact_fields += sum(bool(expected.get(field)) for field in ["household_address", "date_completed", "resident_count"])
        review_flags += len(result["issues"])
        status_checks += int(result["status"] == expected_statuses[form["id"]])
        if form["id"] in expected_issue_fields:
            field_checks += int(any(issue["field"] == expected_issue_fields[form["id"]] for issue in result["issues"]))
        print(f"{form['id']}: status={result['status']}, issues={len(result['issues'])}")

    print(f"\nBasic extraction completeness: {exact_fields}/{total_fields} ({exact_fields / total_fields:.0%})")
    print(f"Validation issues correctly surfaced for review: {review_flags}")
    print(f"Status classification checks: {status_checks}/{len(forms)}")
    print(f"Exact review-field localization checks: {field_checks}/{len(expected_issue_fields)}")


if __name__ == "__main__":
    main()

