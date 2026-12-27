/* Keep the indexed URL free of campaign parameters. Static canonicals already omit query strings. */
(function () {
  var link = document.querySelector('link[rel="canonical"]');
  if (!link || !link.href) return;
  try {
    var url = new URL(link.href, location.origin);
    var keys = Array.from(url.searchParams.keys());
    var dirty = keys.some(function (key) { return key.toLowerCase().indexOf("utm_") === 0; });
    if (!dirty && !url.search) return;
    keys.forEach(function (key) {
      if (key.toLowerCase().indexOf("utm_") === 0) url.searchParams.delete(key);
    });
    if (Array.from(url.searchParams.keys()).some(function (key) { return key.toLowerCase().indexOf("utm_") === 0; })) {
      url.search = "";
    }
    url.hash = "";
    link.setAttribute("href", url.origin + url.pathname + (url.searchParams.toString() ? "?" + url.searchParams.toString() : ""));
  } catch (err) {}
})();
