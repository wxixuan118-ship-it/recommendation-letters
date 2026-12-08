// Pages merged into a stronger page so one keyword has one main URL.
// Each retired path gets a static redirect stub (the host ignores _redirects),
// is skipped by the generators and the sitemap, and internal links point at the target.
const retiredPages = {
  // Same "letter of recommendation template" keyword group as the homepage
  "letter-of-recommendation-template": "/",
  "recommendation-letter-template": "/",
  "free-recommendation-letter-template": "/",
  "editable-recommendation-letter-template": "/",
  "word-recommendation-letter-template": "/",
  "pdf-recommendation-letter-template": "/",
  "downloadable-recommendation-letter-sample": "/",
  "fill-in-the-blank-recommendation-letter": "/",
  "format-of-recommendation-letter": "/",
  // Closer main page exists
  "academic-letter-of-recommendation-template": "/letter-of-recommendation-template-for-student/",
  "recommendation-letter-template-for-scholarship": "/letter-of-recommendation-template-for-scholarship/",
  // Same keyword as a rewritten main page (merged 2026-12-08)
  "letter-of-recommendation-residency-template": "/residency-letter-of-recommendation-template/",
  "medical-residency-letter-of-recommendation-template": "/residency-letter-of-recommendation-template/",
  "letter-of-recommendation-for-immigration-template": "/immigration-recommendation-letter-template/",
  "landlord-letter-of-recommendation-template": "/landlord-recommendation-letter-template/",
  // Blog post duplicating a school guide (merged 2026-12-08)
  "blog/albany-medical-college-letters-of-recommendation": "/medical-schools/albany-medical-college/letters-of-recommendation/",
};

module.exports = { retiredPages, isRetired: (slug) => Object.hasOwn(retiredPages, slug) };
