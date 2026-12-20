Service status
Status

# Is the API up right now?

The box below is a live reading: your browser asks `/api/status` and shows exactly what came back. Nothing on this page is cached or typed by hand.

Live reading: see the page in a browser.

## What the reading covers

- `/api/status` answers `{"ok": true, "checkout": ..., "version": ...}` after the service runs one query against its account database. It proves the service process and its database are answering.
- It does not test a scrape, a search or a rendered page. A passing reading is not proof that every route works.
- A reading from one browser at one moment is not a monitor. If the box says unreachable, that can be your network.

## Uptime history

There is no external uptime monitor attached to this service, so we publish no uptime percentage, no incident history and no service-level agreement. The history box reads [status.json](/status.json). When an external monitor is attached and its numbers are written there, they appear in that box with the monitor named. Until then it says unmonitored.

Security and procurement facts are on [Security](/security.html) and [Enterprise](/enterprise.html).

[Get 1,500 free credits every month →](/trial.html) [Read the API docs](/docs.html)
