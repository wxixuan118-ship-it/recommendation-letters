// Pages merged into a stronger page so one keyword has one main URL.
// Each retired path is deleted from public/ (the server 301-redirects it to the page
// below, see seo-fix/), is skipped by the generators and the sitemap, and internal
// links point at the page that replaced it.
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
  "format-of-recommendation-letter": "/structure-of-a-recommendation-letter/",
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
  // Legacy pages replaced by stronger pages (merged 2026-12-08)
  "can-i-write-my-own-recommendation-letter": "/recommendation-letter-faq/",
  "what-makes-a-strong-recommendation-letter": "/recommendation-letter-faq/",
  "who-should-write-a-recommendation-letter": "/recommendation-letter-faq/",
  "blog/how-to-write-an-email-asking-for-a-letter-of-recommendation": "/how-to-ask-for-a-recommendation-letter/",
  "blog/how-to-ask-someone-to-write-a-letter-of-recommendation": "/how-to-ask-for-a-recommendation-letter/",
  "blog/law-school-letter-of-recommendation-sample": "/law-school-recommendation-letter-template/",
  // Same search intent as a stronger page; unique sections folded into it (merged 2026-12-09)
  "recommendation-letter-example": "/letter-of-recommendation-sample/",
  "recommendation-letter-from-employer-sample": "/recommendation-letter-for-employee-template/",
  "recommendation-letter-writing-guide": "/how-to-write-a-letter-of-recommendation/",
  "blog/how-to-ask-for-a-letter-of-recommendation-via-email": "/how-to-ask-for-a-recommendation-letter/",
  // Legacy flat .html copies (only the file is stubbed)
  "blog/how-to-ask-for-a-letter-of-recommendation-via-email.html": "/how-to-ask-for-a-recommendation-letter/",
  "blog/what-is-a-notarized-letter.html": "/blog/what-is-a-notarized-letter/",
  "pages/letter-of-recommendation-example-for-coworker.html": "/coworker-recommendation-letter-example/",
  "pages/letter-of-recommendation-template-for-coworker.html": "/coworker-recommendation-letter-example/",
  "pages/letter-of-recommendation-example-for-employee.html": "/recommendation-letter-for-employee-template/",
  "pages/sample-recommendation-letter-for-employee.html": "/recommendation-letter-for-employee-template/",
  "pages/letter-of-recommendation-request-letter.html": "/how-to-ask-for-a-recommendation-letter/",
  "pages/letter-of-recommendation-template-for-graduate-school.html": "/graduate-school-recommendation-letter-sample/",
  "pages/letter-of-recommendation-template-for-scholarship.html": "/letter-of-recommendation-template-for-scholarship/",
  "pages/letter-of-recommendation-template-google-docs.html": "/",
  "pages/letter-of-recommendation-template-word.html": "/",
  "pages/personal-letter-of-recommendation-template.html": "/personal-recommendation-letter-template/",
  "pages/sample-recommendation-letter-for-student.html": "/letter-of-recommendation-template-for-student/",
};

module.exports = { retiredPages, isRetired: (slug) => Object.hasOwn(retiredPages, slug) };
