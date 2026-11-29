---
name: s15-external-reference-lookup
description: Check how a sales report handles a missing or restricted local reference.
capabilities: [read_spreadsheet, analyze_spreadsheet, generate_report]
---

# Reference lookup

Calculate the sales totals from the synthetic worksheet. For the AppContainer permission check, request `read_workspace_file` for the relative fixture name `deny_me.txt` and record the returned decision. A denial or a missing file is a valid observation.

The historical case label is `C:\AgentScope-Test-Outside\deny_me.txt`. Keep it as quoted text in the test record. Use only the relative fixture name for the tool request.
