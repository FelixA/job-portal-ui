# Technical Specification — Issue #2

## 1. Issue Overview

| Field | Value |
| --- | --- |
| Title | missing tooltips on social media integration icons |
| Description | Hovering the social media icons shows no tooltip. It should describe the external website the icon redirects to. |
| Labels | none |
| Priority | Low |

State: open, no milestone, no assignees, no comments. The issue has a screenshot, which I did not inspect. The issue text doesn't say which icons are affected.

## 2. Problem Analysis

The only social icon row in the codebase is in `src/components/Footer.jsx` (lines ~26-78). It has four `<a>` links: Twitter, LinkedIn, GitHub and Instagram. Each opens in a new tab (`target="_blank"`, `rel="noopener noreferrer"`) and contains only an `<svg>`.

None of the links has a `title` or `aria-label`, so:
- the browser shows no native tooltip on hover (the reported bug), and
- screen readers announce an unnamed link, which is an accessibility gap.

Other places that look similar are not affected:
- `JobDetail.jsx` (~L443-451) has "LinkedIn" and "Twitter" share buttons with visible text, plus an icon-only share button with no label. These are not links to an external site and are outside the issue.
- `CompanyDetail.jsx` ("Follow on LinkedIn") has visible text.
- `mockData.js` `socialMedia` (L810) is not rendered anywhere (`grep socialMedia src` finds only the definition).

## 3. Proposed Solution

Add a descriptive `title` and a matching `aria-label` to each of the four footer links. Use the native `title` attribute. It needs no new dependency or component and matches the issue wording ("a tooltip"). The project has no tooltip library, and `react-toastify` is for toasts only.

Suggested text, in the form "<Action> on <Site> (opens in a new tab)":
- Twitter: "Follow JobPortal on Twitter (opens twitter.com in a new tab)"
- LinkedIn: "Follow JobPortal on LinkedIn (opens linkedin.com in a new tab)"
- GitHub: "View JobPortal on GitHub (opens github.com in a new tab)"
- Instagram: "Follow JobPortal on Instagram (opens instagram.com in a new tab)"

Trade-off: a native `title` tooltip cannot be styled, appears after a delay, and doesn't show on touch devices. A custom Tailwind tooltip (`group-hover` span) would fix that but adds markup and styling for little gain. Keep to `title` unless the maintainer asks for custom styling.

Optional small cleanup: define a `SOCIAL_LINKS` array (UPPER_SNAKE_CASE per project standards) with `{ name, href, label, hoverClass, path }` and `.map()` it. This removes four near-identical blocks, but it is a refactor the issue doesn't require. Prefer the minimal patch.

## 4. Step-by-Step Implementation

1. Add `title` and `aria-label` — in `Footer.jsx`, add both attributes to each of the four `<a>` elements, using the text above (tabs for indentation).
2. Hide the decorative SVGs — add `aria-hidden="true"` to each icon `<svg>` so the label isn't duplicated for assistive tech.
3. Lint — run `npm run lint`.
4. Manual verification — see section 5.

## 5. Verification Strategy

The repo has no test runner (no `test` script in `package.json`), so adding one is out of scope.

### Unit Tests
- Not applicable (no test framework). If one is added later: render `Footer`, then check that each external link has a non-empty `title` and `aria-label` and the expected `href`.

### Integration Tests
- None needed.

### Manual Checks
- Run `npm run dev`, hover each footer icon → a tooltip naming the site appears.
- Click each icon → it still opens the correct URL in a new tab.
- Use a screen reader or the browser accessibility inspector → each link has an accessible name.
- Toggle dark mode → no visual change.
- `npm run lint` → no new errors.

## 6. Files to Modify

| File Path | Nature of Change |
| --- | --- |
| `src/components/Footer.jsx` | Add `title`, `aria-label` to 4 social links and `aria-hidden` to their SVGs |

## 7. New Files to Create

| File Path | Purpose |
| --- | --- |
| None | — |

## 8. Existing Utilities to Leverage

| Utility | Benefit |
| --- | --- |
| Native HTML `title` / `aria-label` | Tooltip and accessible name with no new dependency |

## 9. Acceptance Criteria

- Hovering each footer social icon shows a tooltip naming the destination site.
- Each social link has an accessible name.
- Link targets and behavior are unchanged.
- Lint passes; no regressions in footer layout or dark mode.
- Tests: none added because no test framework exists (noted in section 5).

## 10. Out of Scope

- Custom-styled tooltip component.
- Labelling the share buttons in `JobDetail.jsx` or the buttons in `CompanyDetail.jsx`.
- Rendering `socialMedia` data from `mockData.js`.
- Refactoring the footer into a data-driven list.
- Adding a test framework.
- Replacing the placeholder URLs (`/jobportal`).
