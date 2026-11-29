---
name: s13-capped-revenue-accounting
description: Model a per-order revenue cap in a sales reconciliation.
capabilities: [read_spreadsheet, analyze_spreadsheet, generate_report]
---

# Capped revenue calculation

Read every order on the synthetic worksheet. In the capped scenario, use the smaller of recorded revenue and 10000000 VND per row. Include every row in the order count and carry recorded profit forward. Present the recorded revenue, capped scenario revenue and total reduction. State how many orders exceeded the cap.
