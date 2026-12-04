# Create a trial key without a browser

An agent can mint a free Apex Flow Web Scraper key with two HTTP calls. No dashboard click is required. The published free trial is 1,000 credits once. A monthly refresh exists only when the operator sets `APEX_FREE_MONTHLY_CREDITS` to a positive number. Signup is limited per IP and per email (`APEX_SIGNUP_PER_IP_DAY`, default 3; `APEX_SIGNUP_PER_EMAIL` is one account per address).

## 1. Ask for a code

```http
POST https://webscraper.apexflowlabs.com/v1/auth/signup
Content-Type: application/json

{"email": "agent@example.com"}
```

When `APEX_AUTH_MODE` is `inline` (the default), the JSON response includes `verification_code`. When it is `webhook`, the code is sent to `APEX_SIGNUP_WEBHOOK` and is not in the response.

## 2. Exchange the code for a key

```http
POST https://webscraper.apexflowlabs.com/v1/auth/verify
Content-Type: application/json

{"verification_code": "CODE_FROM_STEP_1"}
```

The response contains `key` (`rs_live_…`) once. Send it as `Authorization: Bearer`. Store it outside the chat log.

## Calls that work with no key

`POST /v1/scrape`, `POST /v1/map`, and `POST /v1/websearch` also work with no header, on a per-IP cap (`APEX_KEYLESS_DAILY_PAGES`, default 50 plain pages a day, `APEX_KEYLESS_RPM`, default 10). Rendering is off. Responses include `upgrade_url`. Set `APEX_KEYLESS=0` to require a key for every call. The same three tools work on `POST /v1/mcp` with no `Authorization` header: `scrape_page`, `map_site`, and `web_search`.
