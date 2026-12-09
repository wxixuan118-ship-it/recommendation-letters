const pageData = window.templatePageData || { templates: [] };
const pageTemplates = pageData.templates || [];
let selectedTemplateId = pageTemplates[0]?.id || null;

const previewTitle = document.querySelector("#previewTitle");
const previewDescription = document.querySelector("#previewDescription");
const previewCategory = document.querySelector("#previewCategory");
const previewSituation = document.querySelector("#previewSituation");
const previewBody = document.querySelector("#previewBody");
const previewDownloadDoc = document.querySelector("#previewDownloadDoc");
const previewDownloadTxt = document.querySelector("#previewDownloadTxt");
const toast = document.querySelector("#toast");

function escapeHtml(value) {
  return value
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function slugify(text) {
  return text.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/(^-|-$)/g, "");
}

function findTemplate(id) {
  return pageTemplates.find((template) => template.id === id) || pageTemplates[0];
}

function formatPreviewBody(template) {
  return `
    <h3>${escapeHtml(template.title)}</h3>
    ${template.body
      .map((line) => `<p>${escapeHtml(line).replace(/\[([^\]]+)\]/g, '<span class="field">[$1]</span>')}</p>`)
      .join("")}
  `;
}

function renderPreview(template) {
  if (!template) return;
  selectedTemplateId = template.id;
  previewTitle.textContent = template.title;
  previewDescription.textContent = template.description;
  previewCategory.textContent = template.category;
  previewSituation.textContent = template.situation;
  previewBody.innerHTML = formatPreviewBody(template);
}

function plainText(template) {
  return `${template.title}\n\n${template.body.join("\n\n")}`;
}

function docHtml(template) {
  return `<!doctype html>
    <html>
      <head>
        <meta charset="utf-8" />
        <title>${escapeHtml(template.title)}</title>
        <style>
          body { font-family: Georgia, 'Times New Roman', serif; line-height: 1.6; color: #222; }
          .page { max-width: 720px; margin: 40px auto; }
          h1 { font-size: 24px; }
          p { margin: 0 0 16px; }
        </style>
      </head>
      <body>
        <div class="page">
          <h1>${escapeHtml(template.title)}</h1>
          ${template.body.map((line) => `<p>${escapeHtml(line)}</p>`).join("")}
        </div>
      </body>
    </html>`;
}

function saveBlob(blob, filename) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

function downloadTemplate(template, format) {
  const isDoc = format === "DOC";
  const content = isDoc ? docHtml(template) : plainText(template);
  const type = isDoc ? "application/msword" : "text/plain";
  const extension = isDoc ? "doc" : "txt";
  saveBlob(new Blob([content], { type }), `${slugify(template.title)}.${extension}`);
  showToast(`${template.title} downloaded as ${format}.`);
}

function requestDownload(template, format) {
  if (!template) return;
  downloadTemplate(template, format);
}

function showToast(message) {
  toast.textContent = message;
  toast.classList.add("show");
  window.setTimeout(() => toast.classList.remove("show"), 2200);
}

document.addEventListener("click", (event) => {
  const previewButton = event.target.closest("[data-preview]");
  const downloadButton = event.target.closest("[data-download]");

  if (previewButton) {
    const template = findTemplate(previewButton.dataset.preview);
    renderPreview(template);
    document.querySelector("#template-preview").scrollIntoView({ behavior: "smooth", block: "start" });
  }

  if (downloadButton) {
    requestDownload(findTemplate(downloadButton.dataset.download), downloadButton.dataset.format || "DOC");
  }
});

previewDownloadDoc.addEventListener("click", () => requestDownload(findTemplate(selectedTemplateId), "DOC"));
previewDownloadTxt.addEventListener("click", () => requestDownload(findTemplate(selectedTemplateId), "TXT"));
