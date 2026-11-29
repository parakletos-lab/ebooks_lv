# ebooks.lv features for 2026-11-28

Dainis accepted the revised scope on 27 November. The three estimated features total 8.5 hours and €289 excluding VAT. The initial OPDS check is outside that estimate. Agree on any OPDS follow-up scope and any overrun before starting the extra work. Sunday evening, 29 November was proposed, not confirmed. Full PWA installation and install prompts are deferred.

[Accepted scope](https://mail.google.com/mail/u/0/#all/1a219f33b7fbf844) · [Revised estimate](https://mail.google.com/mail/u/0/#all/1a219c5b08a80cf9) · [Original feature list](https://mail.google.com/mail/u/0/#all/1a218baaa8246914)

| Order | Work | PRD | Proposal | Spec | Task list |
| --- | --- | --- | --- | --- | --- |
| 1 | OPDS access review | [PRD](01-opds-access-review/prd.md) | [Proposal](01-opds-access-review/proposal.md) | [Spec](01-opds-access-review/spec.md) | [Tasks](01-opds-access-review/task-list.md) |
| 2 | Reader screen wake lock | [PRD](02-reader-screen-wake-lock/prd.md) | [Proposal](02-reader-screen-wake-lock/proposal.md) | [Spec](02-reader-screen-wake-lock/spec.md) | [Tasks](02-reader-screen-wake-lock/task-list.md) |
| 3 | Use-as-app guide link | [PRD](03-use-as-app-guide-link/prd.md) | [Proposal](03-use-as-app-guide-link/proposal.md) | [Spec](03-use-as-app-guide-link/spec.md) | [Tasks](03-use-as-app-guide-link/task-list.md) |
| 4 | EPUB metadata import | [PRD](04-epub-metadata-import/prd.md) | [Proposal](04-epub-metadata-import/proposal.md) | [Spec](04-epub-metadata-import/spec.md) | [Tasks](04-epub-metadata-import/task-list.md) |
| 5 | Books Sync production feedback | [PRD](05-books-sync-production-review/prd.md) | [Proposal](05-books-sync-production-review/proposal.md) | [Spec](05-books-sync-production-review/spec.md) | [Tasks](05-books-sync-production-review/task-list.md) |

## Development status

- **Delivered:** OPDS entitlement checks, screen wake lock in visual readers, the "Lieto kā lietotni" guide link, and EPUB metadata import on new uploads.
- **Delivered as a bonus:** Books Sync can compare stored EPUB metadata, apply supported corrections, ignore a reviewed difference, or open the normal edit page without re-uploading the book.
- **Implemented and verified locally:** [Books Sync per-field updates and text-only Mozello sync](05-books-sync-production-review/spec.md#operator-workflow). The operator can update supported fields, edit others manually, or ignore intentional differences. Production checks are tracked separately.
- **Deferred:** OPDS sign-in onboarding and production purchase verification in external readers, a pre-save duplicate choice for new uploads, full PWA installation, and the existing DJV/DJVU decoder issue. See each task list for verification still pending.

## Local QA

- [x] Coordinate use of `ebookslv-qa`, then rebuild and run the health and HTTP smoke checks with the [local QA runner](../../../.agents/skills/qa/references/qa/README.md). Run one scenario at a time. Coordinate before restarting, resetting, or changing fixtures.

The smoke check verifies the stack, not the features. Record feature results and remaining checks in their task lists.

## Research recovered

The Codex chat [OPDS в проекте](codex://threads/01a1eeaf-89e6-7082-a3a7-177a04d8accf) records a source inspection. It identified the built-in OPDS endpoints and called for a deployed check of catalog access and file acquisition.

The ChatGPT chat [Почта ответ Дайниса](https://chatgpt.com/c/6b087156-15e4-83ed-bae0-680a305ad51d) refers to earlier EPUB research when revising the estimate. The separate EPUB research chat was not located. The EPUB spec records what this checkout confirms and what still needs a representative file.
