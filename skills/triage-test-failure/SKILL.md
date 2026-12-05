---
name: triage-test-failure
description: Summarize a failed test run and suggest the smallest next check. Use when the user shares failed test output or a CI failure log.
license: MIT
---

# Triage a test failure

1. Identify the failing command, test name, and first relevant error. Use the exact error text when it helps locate the problem.
2. Separate observed facts from likely causes. Indicate whether the evidence points to an assertion failure, setup problem, or missing input.
3. Suggest one narrow check or rerun. Keep it specific to the supplied framework and name. If the log gives no framework or command, ask for the missing context.
4. Return the failure, the evidence, and the next check in three short sections.

Example request: “pytest reports that the expected status was 200 and the actual status was 404. What should I check?”

Example result: identify the failing response assertion and suggest checking which route the test calls against the routes registered by the fixture. Leave the root cause open until the route is inspected.
