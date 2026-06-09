# TODO - Page wiring + sink to logged-in account

## Goal
Remove placeholders and make pages render user-specific data for the authenticated account.

## Backend
- [ ] Create a new `backend/frontend/views.py` (or similar) with authenticated Django views for:
  - accounts center (`home/accounts`)
  - dashboard (`home/dashboard`)
  - trophies (`home/trophies`)
  - music (`home/music`)
  - stories (`home/stories`)
  - chat (`home/chat`)
  - avatars (`home/avatars`)
  - notifications (`home/notifications`)
- [ ] Replace corresponding `TemplateView` entries in `backend/backend/urls.py` with those views.
- [ ] Use `LoginRequiredMixin` so unauthenticated users are redirected to `/home/login`.
- [ ] Inject minimal context: `user`, plus any “counts” you want to show immediately.

## Frontend
After backend wiring, remove demo datasets and hard-coded user fields:
- [ ] dashboard.html: replace stats/map/activity/squad/stories/now-playing placeholders with API-driven JS.
- [ ] trophies.html: replace `const trophies=[...]` with API call to `/api/trophies/?mine=1` and render earned/unearned.
- [ ] music.html: replace `regions` + `queue` arrays and fake “Linked · maya.travels” with API-driven content.
- [ ] accounts.html: replace hard-coded `@Explorer`, username/email/bio/stats/achievements with API-driven data or session-provided context.

## Testing
- [ ] login as user A and user B; confirm pages are different for each.

