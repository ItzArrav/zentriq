# Zentriq Test Plan — https://example.com/

- **Role / state:** guest
- **Planner:** openai/gpt-4o-mini (json_schema)
- **Generated:** 2026-12-10 10:10 UTC

## Application summary

End-to-end web application QA audit

## Risk areas

- Accessibility
- Navigation

## Execution summary

| Status | Count |
| --- | --- |
| PASS | 3 |
| FAIL | 1 |
| BLOCKED | 0 |
| NOT_RUN | 0 |
| TOTAL | 4 |

## Testability findings

| Area | Issue | Fix |
| --- | --- | --- |
| Accessibility | Missing H1 element | Add an H1 element to the page. |

## Test cases

### TC-001 [P0] Smoke check for page load

- **Category / technique:** Smoke / Smoke
- **Role / state:** guest
- **Action:** `smoke_check` via `none` → `-`
- **Test data:** `-`
- **Preconditions:** 
- **Expected:** Page loads with zero uncaught page errors and zero 5xx responses
- **Status:** `PASS`
- **Actual:** Loaded 'Example Domain' at https://example.com/ with 0 page errors and 0 5xx responses.

Steps:
1. Load the page at https://example.com/

### TC-002 [P1] Verify navigation to Learn more link

- **Category / technique:** Functional / Navigation
- **Role / state:** guest
- **Action:** `click_element` via `text` → `Learn more`
- **Test data:** `-`
- **Preconditions:** 
- **Expected:** Navigates to https://iana.org/help/example-domains with zero uncaught page errors and zero 5xx responses
- **Status:** `PASS`
- **Actual:** Clicked 'Learn more' (URL https://example.com/ -> https://example.com/).

Steps:
1. Click on the 'Learn more' link

### TC-003 [P1] Verify that the page has no console errors

- **Category / technique:** Functional / Navigation
- **Role / state:** guest
- **Action:** `verify_error_handling` via `url` → `-`
- **Test data:** `-`
- **Preconditions:** 
- **Expected:** Page loads with zero uncaught page errors and zero 5xx responses
- **Status:** `PASS`
- **Actual:** Reloaded https://example.com cleanly (0 page errors, 0 5xx; 0 console errors, 4 requests).

Steps:
1. Load the page at https://example.com/

### TC-004 [P3] Check for accessible names and heading structure

- **Category / technique:** Accessibility / Accessibility
- **Role / state:** guest
- **Action:** `accessibility_check` via `none` → `-`
- **Test data:** `-`
- **Preconditions:** 
- **Expected:** All interactive controls have accessible names AND the page exposes an H1
- **Status:** `FAIL`
- **Actual:** AssertionError: Accessibility findings: no H1 element | healer: no grounded alternative locator found
- **Screenshot:** `tc-004.png`

Steps:
1. Check for accessible names on interactive controls
2. Check for H1 element presence
