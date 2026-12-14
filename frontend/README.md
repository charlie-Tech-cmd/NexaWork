# NexaWork workspace frontend

React + TypeScript + Vite client for the existing FastAPI backend. The messaging/files slice extends main at `f808143`; deploy its matching API and additive migration before this client. No sample records or mock API are included in the application.

## Run locally

Use Node 24 (or Node >=22.12). Start PostgreSQL, Redis and FastAPI using the root repository instructions. From the repository root:

```sh
cd frontend
npm ci
npm run dev
```

Open http://127.0.0.1:3000. The development server forwards `/api` requests to `http://127.0.0.1:8000`. To use a different local backend, copy `.env.example` to `.env.local` and set `API_PROXY_TARGET`. This is a server-side development setting, not a browser secret.

Sign in as a member, organization administrator, or with an employee ID. New organizations can use **Create a workspace**, then sign in through **Administrator**. Refreshing the page intentionally ends the in-memory session.

## Implemented workflows

- Organization onboarding; member, administrator and employee-ID sign-in.
- Password recovery request and reset-token entry. Real delivery can be enabled by configuring the backend SMTP provider; local development defaults to simulated email.
- Workspace overview showing the actual organization and signed-in identity.
- Active people directory, 20 records per page, search within the current page, invitation creation and name/email edits. Invitees choose their password when accepting their one-time, expiring link. Local email delivery is simulated, so administrators can copy and share the acceptance link securely. No invented totals or server-wide search.
- Regions → branches → departments → teams, with parent-scoped listing and creation. Team creation includes the backend-required `department_id`.
- Role listing, creation and inspection of assigned permissions.
- Organization name/handle updates.
- Direct/group conversations, paged history, per-member seen status, replies that link back to and highlight the original message, private file attachments and a conversation-scoped Files view. Seen status updates while the conversation is open; delivery remains poll-based, not real-time. The Files navigation and conversation tab follow the authenticated backend policy. The development `.env.example` enables uploads to private local storage using the explicitly unscanned development-only mode; use synthetic files only. Production uploads still require persistent private storage, ClamAV and rate limits. See [setup and release gates](../docs/MESSAGING_FILES_SETUP.md).
- Public and private collaboration channels with public joining, moderator-managed private invitations and membership, channel messages/replies, and the existing file-sharing policy.
- Organization-wide company announcements. Active organization members can read the feed; publishing is controlled by the `ANNOUNCEMENT_CREATE` organization role permission.
- Light and dark themes that follow the device preference until changed and remember the selected theme in the browser.
- Loading, empty, validation, permission-denied, network failure, retry and session-expiry states.

Channel search, channel notifications and real-time delivery are not included yet. Audio/video meetings and the AI workplace assistant remain planned. This frontend also does not include employee-record administration, role/permission assignment, account deactivation, super-admin operations, hierarchy editing, or presence. These remain explicit follow-on workflows, not inactive controls pretending to work. The broken admin dashboard aggregate endpoint is not used.

## Security and integration

Authorization remains enforced by FastAPI. Channel creation and announcement publishing follow backend-reported capabilities and server-side role permissions; channel membership and message access are checked by the API. Administrator sign-in uses its separate endpoint. UI mode does not grant access.

Bearer tokens exist only in React memory, never localStorage, sessionStorage, URLs or logs. The non-sensitive theme preference alone is stored in localStorage. Requests omit cookies, reject redirects and time out after 20 seconds. Navigating away cancels list requests. Changed resource identifiers hide old records before new results arrive. Mutations are not automatically retried. There are no remote fonts, analytics or third-party assets. Text is escaped by React.

The session-token statement above concerns authenticated API access. Invitation tokens are single-use, expiring acceptance links returned to the authorized inviter so they can be shared securely while local email delivery is simulated.

The 12-character minimum on new passwords is a frontend UX rule, not a replacement for missing backend password validation. Known backend audit findings remain release blockers; this change does not alter authentication or authorization rules.

## Validation

```sh
npm run format:check
npm test
npm run build
npm audit
```

The tests cover the HTTP boundary and hierarchy contracts. Browser checks against an isolated fixture API are documented in `../docs/FRONTEND_DELIVERY.md`; they are not evidence of real database integration. The CI workflow runs formatting, tests, build and dependency audit.

## Hosting contract

`npm run build` produces `dist/`. The Render Blueprint in the repository root
hosts this as a static site and deploys FastAPI separately; `VITE_API_BASE_URL`
points the browser to the API service. `vite preview` is a local preview only and
does not provide the development API proxy. Configure restrictive CSP and other
response security headers in the hosting layer; the frontend needs same-origin
scripts/styles and API access to the configured backend. Do not expose the
development server in production. The current Render staging plan uses free
services: the API can sleep after inactivity and the free database expires after
30 days. It is not suitable for production data.

Rollback is removal of the separately hosted frontend bundle; no backend schemas or migrations change.

## Public landing page

`/` is the modern-office landing page. `/sign-in` opens login, `/get-started`
opens the existing organization onboarding form, and `/workspace` requires a
session. Refreshing a protected workspace returns to sign-in. Unknown URLs show
a not-found page. Production hosting must serve `index.html` for these client
routes while forwarding `/api/*` to FastAPI.

Office photos are self-hosted in `public/images` with responsive sources, lazy
loading below the fold, alt text and an image-error fallback. Attribution and
license sources are recorded in `../.interface-forge/LANDING-DESIGN.md`.
The landing page highlights implemented direct/group messaging and private file
sharing, channels and company announcements. File availability is explicitly
conditional on workspace enablement; channel creation and announcement
publishing follow organization role permissions. Meetings and the AI workplace
assistant remain marked Planned. Illustrative interface previews are labeled
as sample content, not live screenshots. It makes no customer, metric, legal
page or public-contact claims.

## Brand system

Colors and typography are shared through `src/brand.css`; `Wordmark.tsx` and `Icon.tsx` serve public and authenticated screens. Follow the [brand system and comparative research](../.interface-forge/BRAND-SYSTEM.md) for new pages. See [brand rollout validation](../docs/BRAND_ROLLOUT_REVIEW.md) for tested flows and limitations.
