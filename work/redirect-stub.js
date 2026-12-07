// Static redirect page: instant meta refresh + canonical, works on any static host.
const BASE_URL = "https://recommendation-letters.com";
const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/"/g, "&quot;");

module.exports = function redirectStub(target, label) {
  return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>${esc(label)}</title>
<link rel="canonical" href="${BASE_URL}${target}">
<meta http-equiv="refresh" content="0; url=${target}">
<script>location.replace(${JSON.stringify(target)});</script>
</head>
<body>
<p>This page has moved to <a href="${target}">${esc(label)}</a>.</p>
</body>
</html>
`;
};
