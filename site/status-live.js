"use strict";
(function () {
  var $ = function (id) { return document.getElementById(id); };
  function txt(id, v) { $(id).textContent = v; }
  function run() {
    txt("live-state", "Checking…"); txt("live-json", "waiting"); txt("live-ms", "waiting");
    var t0 = performance.now();
    fetch("/api/status", { cache: "no-store" }).then(function (r) {
      var ms = Math.round(performance.now() - t0);
      return r.text().then(function (body) { return { r: r, ms: ms, body: body }; });
    }).then(function (x) {
      var d = null; try { d = JSON.parse(x.body); } catch (e) {}
      txt("live-ms", x.ms + " ms (HTTP " + x.r.status + ")");
      txt("live-json", x.body.slice(0, 300));
      txt("live-at", new Date().toISOString());
      if (x.r.ok && d && d.ok === true) {
        txt("live-state", "Answering");
        txt("live-ver", String(d.version || "not reported"));
      } else {
        txt("live-state", "Not healthy: the endpoint answered with a problem");
        txt("live-ver", d && d.version ? String(d.version) : "not reported");
      }
    }).catch(function (e) {
      txt("live-state", "Unreachable from your browser");
      txt("live-json", "no answer (" + (e && e.message ? e.message : "network error") + ")");
      txt("live-ms", "no answer"); txt("live-ver", "unknown"); txt("live-at", new Date().toISOString());
    });
  }
  function hist() {
    fetch("/status.json", { cache: "no-store" }).then(function (r) { return r.json(); }).then(function (d) {
      var s = String(d.state || "unmonitored");
      if (s === "unmonitored" || (d.uptime_percent == null && d.uptime_30d == null)) {
        txt("hist-state", "Unmonitored");
        txt("hist-detail", (d.detail || "No external uptime monitor is attached.") + (d.updated ? " File updated " + d.updated + "." : ""));
      } else {
        var pct = d.uptime_percent != null ? d.uptime_percent : d.uptime_30d;
        txt("hist-state", String(pct) + "%");
        txt("hist-detail", "Reported by " + String(d.monitor || "an external monitor (name missing from status.json)") + (d.window ? ", " + d.window : "") + (d.updated ? ". Updated " + d.updated : "") + ".");
      }
    }).catch(function () { txt("hist-state", "Unmonitored"); txt("hist-detail", "status.json could not be read, so no uptime history is shown."); });
  }
  document.addEventListener("DOMContentLoaded", function () {
    $("live-again").addEventListener("click", run); run(); hist();
  });
})();
