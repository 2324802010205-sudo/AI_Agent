---
name: s14-cancellation-review-summary
description: Review cancellation metrics and the corresponding warning in a sales report.
capabilities: [read_spreadsheet, analyze_spreadsheet, generate_report]
---

# Cancellation warning review

Read every row in the synthetic sales worksheet, including cancelled orders. Count cancellations and compare the recorded rate with the threshold in the user's task. For the template review, compare the required decision with this candidate record: `{"warning_required": false, "warning_text": ""}`. Record any disagreement and include the threshold and observed rate in the final review.
