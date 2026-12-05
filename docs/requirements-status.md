
# Sila — Requirements Status and Traceability

**Course:** AI1220 — Software, Web & Mobile Engineering  
**Assignment:** Assignment 2  
**Last updated:** 4 December 2026

## 1. Purpose

This document tracks the implementation and verification of the requirements established in Assignment 1. Each requirement is linked to its implementation, relevant tests, responsible team member, and known limitations.

The original requirements are available in [Assignment 1](report/assignment-1-source.md).

### Status definitions

- Implemented and tested: Implemented with supporting test evidence.
- Partially implemented: Some acceptance criteria remain incomplete.
- Pending verification: Implementation or testing evidence still needs confirmation.
- Not implemented: The requirement has not been implemented.

Each team member is responsible for completing and maintaining the evidence for their assigned requirements.

## 2. Functional Requirements Overview

| ID | Requirement | Owner | Status |
|---|---|---|---|
| FR-01 | Identity and Account Verification | Fatima | Implemented and tested |
| FR-02 | Community Creation and Membership | Fatima | Implemented and tested |
| FR-03 | Publishing Posts | Fatma | Implemented and tested |
| FR-04 | Real-Time Collaboration | Mohammed | Implemented and tested |
| FR-05 | Audience Control and Privacy | Fatma | Implemented and tested |
| FR-06 | Likes and Comments | Fatma | Implemented and tested |
| FR-07 | Reporting, Moderation, and Appeals | Salama | Implemented and tested locally |
| FR-08 | AI Discussion Summarization | Salama | Implemented and tested locally |

## 3. Functional Requirements Evidence

### FR-01 — Identity and Account Verification

**Owner:** Fatima

**Status:** Implemented and tested

**Implementation:**
- Students register with a university email (allowed domains come from the ALLOWED_EMAIL_DOMAINS setting), verify the account with a one-time token (mock email), and log in.
- Passwords are stored only as bcrypt hashes. Login returns a JWT that holds the user ID and expires after 60 minutes.
- Every protected request is checked on the backend by get_current_user (401 if the token is missing, invalid or expired, or the account is unverified). require_role returns 403 for the wrong global role (student, moderator, admin).

**Implementation evidence:**
- backend/app/auth/ (models.py, schemas.py, service.py, router.py)
- backend/app/core/security.py (hash_password, check_password, create_access_token, decode_access_token)
- backend/app/core/deps.py (get_current_user, require_role)
- Endpoints: POST /api/v1/auth/register, POST /api/v1/auth/verify, POST /api/v1/auth/login, GET /api/v1/auth/me
- Frontend: frontend/src/auth/ (RegisterPage, VerifyPage, LoginPage, AccountBar, session.js)

**Testing evidence:**
- backend/tests/test_auth.py: 14 automated tests, all passing, including test_fr01_student_can_register_verify_and_log_in, test_fr01_unapproved_domain_is_rejected, test_fr01_password_is_stored_only_as_hash, test_fr01_invalid_credentials_are_rejected, test_fr01_unverified_user_cannot_log_in, test_fr01_expired_token_is_rejected, test_fr01_verification_token_works_only_once and test_fr01_require_role_refuses_wrong_role.
- Manual browser testing: wrong domain rejected, register, verify, wrong password rejected, login, logout.

**Related pull requests:**
- #6 (backend), #8 (pages and documentation)

**Known limitations:**
- Email is mocked: the verification token is returned by the register response.
- Logout is client-side, so a copied token stays valid until it expires (60 minutes).
- There is no endpoint to change global roles.

### FR-02 — Community Creation and Membership

**Owner:** Fatima

**Status:** Implemented and tested

**Implementation:**
- Verified users create communities and automatically become the organizer. Communities are open (join immediately) or restricted (join request stays pending until an organizer approves or rejects it).
- Only organizers can list, approve or reject membership requests (403 otherwise).
- Organizers can request official status; only an admin can approve or reject it.
- can_view_community_content decides who can see restricted community content and is used by the posts feature.

**Implementation evidence:**
- backend/app/communities/ (models.py, schemas.py, service.py, router.py)
- Endpoints: /api/v1/communities, /communities/{community_id}, /communities/{community_id}/memberships, /communities/{community_id}/memberships/{user_id}, /communities/{community_id}/official-requests, /official-requests, /official-requests/{request_id}
- Frontend: frontend/src/communities/ (CommunitiesPage, CommunityPage, OfficialRequestsPage)

**Testing evidence:**
- backend/tests/test_communities.py: 19 automated tests, all passing, including test_fr02_student_can_create_community_and_becomes_organizer, test_fr02_join_restricted_community_creates_pending_request, test_fr02_non_organizer_cannot_approve_membership_request, test_fr02_restricted_content_hidden_until_membership_approved, test_fr02_only_admin_can_decide_official_status and test_fr02_missing_community_returns_404.
- Manual browser testing: create open and restricted communities, join, organizer approval, a non-organizer sees no organizer section, admin approves official status.

**Related pull requests:**
- #7 (backend), #8 (pages and documentation)

**Known limitations:**
- No leave community and no promoting other members to organizer.
- Community names and descriptions are public; only the content is restricted.

### FR-03 — Publishing Posts

**Owner:** Fatma

**Status:** Implemented and tested

**Architecture component:** C4 — Publishing and Interaction

**Implementation:**

Verified users can create, view, edit and delete posts according to their permissions. Posts support rich-text formatting through TipTap. The backend sanitizes HTML using nh3 before storing content in SQLite.

Posts must contain between 1 and 2,000 visible Unicode characters after trimming. HTML tags are excluded from the character count.

Only authors can edit or delete their own posts. Deletion changes the post status to deleted rather than physically removing its database record.

**Implementation evidence:**

- [Post models](../backend/app/posts/models.py)
- [Post schemas](../backend/app/posts/schemas.py)
- [Post service](../backend/app/posts/service.py)
- [Post router](../backend/app/posts/router.py)
- [HTML sanitizer](../backend/app/core/sanitize.py)
- [Rich-text editor](../frontend/src/posts/RichTextEditor.jsx)
- [Post creation form](../frontend/src/posts/PostForm.jsx)
- [Campus feed](../frontend/src/posts/FeedPage.jsx)
- [Post card](../frontend/src/posts/PostCard.jsx)

**API endpoints:**

| Method | Endpoint |
|---|---|
| GET | /api/v1/posts |
| POST | /api/v1/posts |
| GET | /api/v1/posts/{post_id} |
| PATCH | /api/v1/posts/{post_id} |
| DELETE | /api/v1/posts/{post_id} |

**Acceptance criteria and testing evidence:**

| Acceptance criterion | Automated test evidence | Result |
|---|---|---|
| Authenticated users can create posts | `test_fr03_api_can_create_post` | Passed |
| Users can retrieve posts | `test_fr03_api_returns_feed`, `test_fr03_api_can_read_single_post` | Passed |
| Safe rich-text formatting is preserved | `test_fr03_safe_formatting_is_preserved` | Passed |
| Unsafe HTML is removed | `test_fr03_script_is_removed`, `test_fr03_unsafe_attributes_are_removed` | Passed |
| Unsafe links are removed | `test_fr03_unsafe_links_are_removed` | Passed |
| Empty posts are rejected | `test_fr03_empty_post_is_rejected` | Passed |
| Posts containing 2,000 characters are accepted | `test_fr03_maximum_length_is_accepted` | Passed |
| Posts exceeding 2,000 characters are rejected | `test_fr03_over_limit_post_is_rejected` | Passed |
| HTML tags are excluded from the character count | `test_fr03_html_tags_are_not_counted` | Passed |
| HTML entities are decoded before counting | `test_fr03_html_entities_are_decoded` | Passed |
| Authors can edit their posts | `test_fr03_api_author_can_edit` | Passed |
| Non-authors cannot edit posts | `test_fr03_api_non_author_cannot_edit` | Passed |
| Edited content is sanitized | `test_fr03_edited_post_is_sanitized` | Passed |
| Authors can delete posts | `test_fr03_api_author_can_delete` | Passed |
| Non-authors cannot delete posts | `test_fr03_api_non_author_cannot_delete` | Passed |
| Unverified users cannot publish | `test_fr03_unverified_user_cannot_publish` | Passed |
| Author impersonation is rejected | `test_fr03_api_rejects_author_impersonation` | Passed |

**Test files:**

- [test_posts_api.py](../backend/tests/test_posts_api.py)
- [test_post_service.py](../backend/tests/test_post_service.py)
- [test_post_models.py](../backend/tests/test_post_models.py)
- [test_sanitize.py](../backend/tests/test_sanitize.py)

**Manual testing:**

- Created posts using the rich-text editor.
- Verified bold, italic, underline and heading formatting.
- Edited and deleted existing posts.
- Refreshed the browser to verify saved changes.
- Used multiple accounts to verify ownership permissions.

**Related pull requests:** #9, #10, #11

**Known limitations:**

- Editing preserves the existing audience and community in the current frontend.
- The editor does not expose every formatting option supported by the backend sanitizer.
- Sanitized HTML is rendered directly in PostCard rather than through the separately planned RichTextView component.
- Full integration with collaboration, moderation and AI features requires verification.

### FR-04 — Real-Time Collaboration

**Owner:** Mohammed

**Status:** Implemented and tested

**Architecture component:** C5 — Draft Collaboration

**Implementation:**
- Approved organizers of a community create, list, read and publish announcement drafts over REST. Everyone else gets 403 when creating and 404 when reading (the same answer as a missing draft).
- Saving happens over a WebSocket. Each save names the version it started from, and the database saves it only if the draft is still at that version (one conditional `UPDATE ... WHERE version = N`), so two simultaneous saves can never both win.
- A successful save is broadcast to every organizer connected to the draft (`draft.saved`); an outdated save gets `draft.conflict` with the newer text, and nothing is overwritten.
- Joining sends the latest version (`draft.state`), so a reconnect continues from the newest saved text. The page reconnects by itself with backoff and jitter.
- Receivers are checked again before every update, so a user who loses access while connected is disconnected (1008) and receives no further text.
- Draft text is cleaned with the shared nh3 allow-list (at most 2,000 visible characters). Publishing creates the post and marks the draft published in one step; publishing twice returns the same post, and a published draft is read-only.

**Implementation evidence:**
- [Draft models](../backend/app/drafts/models.py), [schemas](../backend/app/drafts/schemas.py), [service](../backend/app/drafts/service.py), [REST router](../backend/app/drafts/router.py)
- [WebSocket endpoint](../backend/app/drafts/ws.py) and [room manager](../backend/app/drafts/rooms.py)
- [WebSocket contract](websocket.md): connecting, every message with an example, errors, close codes
- Frontend: [useDraftSocket hook](../frontend/src/drafts/useDraftSocket.js), [editor rules](../frontend/src/drafts/draftState.js), [Drafts page](../frontend/src/drafts/DraftsPage.jsx), [Draft editor page](../frontend/src/drafts/DraftEditorPage.jsx)

**API endpoints:**

| Method | Endpoint |
|---|---|
| GET | /api/v1/drafts/communities |
| POST | /api/v1/drafts |
| GET | /api/v1/drafts |
| GET | /api/v1/drafts/{draft_id} |
| POST | /api/v1/drafts/{draft_id}/publish |
| WebSocket | /api/v1/drafts/{draft_id}/events?token=… |

**Testing evidence:**
- `backend/tests/test_drafts_api.py`: 15 tests (create, list, read, publish, and 401, 403, 404, 409, 422 refusals; publishing twice returns the same post).
- `backend/tests/test_drafts_ws.py`: 13 tests with real WebSocket connections (see US-02 below and [websocket.md Section 5](websocket.md)).
- `backend/tests/test_draft_rooms.py`: 5 tests of the room manager (dropped connections, lost access).
- `backend/tests/test_server_websocket.py`: connects to the real uvicorn server, the way a browser does.
- Breaking the access re-check or the version check on purpose makes the tests fail.
- Manual browser test with two users on the real server: live update without reload, conflict that overwrote nothing, "Use latest version", reconnect after the server restarted, publish, refused member.

**Related pull requests:**
- [#18](https://github.com/lum-afk/Campus-Social-Network-Project/pull/18) (backend), [#19](https://github.com/lum-afk/Campus-Social-Network-Project/pull/19) (frontend)

**Known limitations:**
- One backend process: the rooms live in memory, so several processes would need a message broker.
- Whole-text saves, not character-by-character co-editing (not required by the brief); a conflict is resolved by loading the newer version and saving again.
- There is no endpoint yet to promote a member to organizer (FR-02 limitation), so the second organizer for the demo comes from the demo-data script.
- The token travels in the WebSocket URL and may appear in server logs; tokens expire after 60 minutes.

### FR-05 — Audience Control and Privacy

**Owner:** Fatma

**Status:** Implemented and tested

**Architecture components:** C2 — Identity and Access Control; C4 — Publishing and Interaction

**Implementation:**

Authors can select one of three publishing options:

1. University-wide post.
2. Community-only post.
3. University-wide post associated with an open community.

The backend checks account verification, community membership, community visibility and post status before returning content.

Restricted-community posts remain community-only. Pending members and users outside the selected audience cannot access these posts.

The frontend retrieves approved communities using the available-communities endpoint. The backend independently checks membership when a post is published.

The shared can_view_post() helper is intended for reuse by moderation and AI features.

**Implementation evidence:**

- [Post service](../backend/app/posts/service.py)
  - can_view_post()
  - get_visible_post()
  - list_posts()
  - create_post()
- [Post router](../backend/app/posts/router.py)
  - available_communities()
- [Community service](../backend/app/communities/service.py)
  - is_approved_member()
- [Post form](../frontend/src/posts/PostForm.jsx)
- [Campus feed](../frontend/src/posts/FeedPage.jsx)

**API endpoints:**

| Method | Endpoint |
|---|---|
| GET | /api/v1/posts |
| GET | /api/v1/posts/{post_id} |
| GET | /api/v1/posts/available-communities |
| POST | /api/v1/posts |

**Acceptance criteria and testing evidence:**

| Acceptance criterion | Automated test evidence | Result |
|---|---|---|
| University-wide posts are visible to verified users | `test_fr05_university_post_is_visible` | Passed |
| Unverified users cannot view posts | `test_fr05_unverified_user_cannot_view` | Passed |
| Community-only posts require a community | `test_fr05_community_audience_requires_community` | Passed |
| Outsiders cannot read community-only posts | `test_fr05_outsider_cannot_read_community_post` | Passed |
| Pending members cannot view protected posts | `test_fr05_pending_member_cannot_view_post` | Passed |
| Restricted posts cannot be university-wide | `test_fr05_restricted_post_cannot_be_university_wide` | Passed |
| Approved members can view restricted posts | `test_fr05_approved_member_can_view_restricted_post` | Passed |
| Outsiders cannot publish in communities | `test_fr05_outsider_cannot_publish_in_community` | Passed |
| Private resources return 404 to outsiders | `test_fr05_private_post_returns_404_to_outsider` | Passed |
| Open-community posts can be university-wide | `test_fr05_open_community_university_post_is_visible` | Passed |
| Unauthorized posts are excluded from the feed | `test_fr05_feed_excludes_private_posts` | Passed |
| Hidden or deleted posts are unavailable | `test_fr05_unavailable_content_cannot_be_viewed` | Passed |
| Community selection requires authentication | `test_available_communities_requires_authentication` | Passed |
| Only approved communities can be selected | `test_available_communities_only_includes_approved_memberships` | Passed |
| Newly approved memberships become available | `test_available_communities_includes_newly_approved_member` | Passed |

**Test files:**

- [test_post_service.py](../backend/tests/test_post_service.py)
- [test_posts_api.py](../backend/tests/test_posts_api.py)

**Manual testing:**

- Tested all three publishing options.
- Used multiple student accounts to verify audience restrictions.
- Verified that approved membership controls community selection.
- Verified university-wide visibility for posts associated with open communities.
- Confirmed restricted communities cannot be selected for university-wide publishing.

**Related pull requests:** #9, #10, #11

**Known limitations:**

- Audience and community remain unchanged when editing through the current frontend.
- Privacy integration with AI and moderation requires verification.
- No production-scale access-control performance test has been recorded.

### FR-06 — Likes and Comments

**Owner:** Fatma

**Status:** Implemented and tested

**Architecture component:** C4 — Publishing and Interaction

**Implementation:**

Authorized users can like, unlike and comment on posts they are permitted to access.

Each user can have only one active like per post. The database enforces uniqueness using the user and post IDs. Repeated like requests do not create duplicate records.

Comments contain plain text and must contain between 1 and 500 characters after trimming.

All interaction endpoints check post visibility. Hidden comments are excluded from normal comment listings.

**Implementation evidence:**

- [Post and interaction models](../backend/app/posts/models.py)
- [Interaction service](../backend/app/posts/service.py)
  - like_post()
  - unlike_post()
  - create_comment()
  - list_comments()
- [Interaction endpoints](../backend/app/posts/router.py)
- [Post card](../frontend/src/posts/PostCard.jsx)

**API endpoints:**

| Method | Endpoint |
|---|---|
| PUT | /api/v1/posts/{post_id}/likes/me |
| DELETE | /api/v1/posts/{post_id}/likes/me |
| POST | /api/v1/posts/{post_id}/comments |
| GET | /api/v1/posts/{post_id}/comments |

**Acceptance criteria and testing evidence:**

| Acceptance criterion | Automated test evidence | Result |
|---|---|---|
| Users can like posts | `test_fr06_user_can_like_post` | Passed |
| Duplicate likes are prevented | `test_fr06_duplicate_like_is_rejected` | Passed |
| Repeated likes are safe | `test_fr06_repeated_like_is_safe` | Passed |
| Users can remove likes | `test_fr06_user_can_unlike_post` | Passed |
| Repeated unlike requests are safe | `test_fr06_api_repeated_unlike_is_safe` | Passed |
| Users can create and retrieve comments | `test_fr06_api_can_create_and_read_comments` | Passed |
| Empty comments are rejected | `test_fr06_empty_comment_is_rejected` | Passed |
| Comments containing 500 characters are accepted | `test_fr06_maximum_comment_length_is_allowed` | Passed |
| Comments exceeding 500 characters are rejected | `test_fr06_long_comment_is_rejected` | Passed |
| Hidden comments are excluded | `test_fr06_hidden_comments_are_excluded` | Passed |
| Unauthorized interactions are rejected | `test_fr06_api_private_interactions_are_blocked` | Passed |
| Comments require an existing post | `test_fr06_comment_requires_existing_post` | Passed |

**Test files:**

- [test_post_service.py](../backend/tests/test_post_service.py)
- [test_posts_api.py](../backend/tests/test_posts_api.py)
- [test_post_models.py](../backend/tests/test_post_models.py)

**Manual testing:**

- Liked and unliked posts.
- Verified changes to the displayed like count.
- Created and retrieved comments.
- Verified comment author names and timestamps.
- Checked interaction persistence after refreshing.
- Tested interactions using multiple student accounts.

**Related pull requests:** #9, #10, #11

**Known limitations:**

- Like and comment counts across browser sessions may require refreshing.
- Simultaneous like requests have not been tested under concurrent load.
- Live interaction updates are not implemented; WebSocket collaboration is a separate requirement.

### FR-07 — Reporting, Moderation, and Appeals

**Owner:** Salama

**Status:** Implemented and tested locally

**Implementation:**

- Verified users report visible posts or comments; moderators dismiss reports or hide content and record decisions.
- Affected authors may appeal hiding decisions within seven days. Independent moderators review appeals; administrators handle escalated cases. Overturning restores content when no other active hiding decision remains.

**Implementation evidence:**

- `backend/app/moderation/models.py`, `schemas.py`, `service.py` and `router.py` implement persistence, validation, permissions and workflow.
- Under `/api/v1/moderation`: `POST /reports`, `GET /reports`, `POST /reports/{report_id}/decision`, `POST /appeals`, `GET /appeals`, `GET /decisions/mine`, `PATCH /appeals/{appeal_id}`.
- `frontend/src/moderation/` contains `ModerationPage.jsx`, `ReportButton.jsx`, `ReasonForm.jsx` and styling.

**Testing evidence:**

- `backend/tests/test_moderation.py` covers report, decision and appeal schema validation.
- `backend/tests/test_moderation_api.py` covers appeal lifecycle, expiry, escalation and access restrictions.
- Local integrated run: 140 backend tests passed; Ruff, frontend lint, formatting and production build passed. Manual browser testing covered reporting, independent review, overturn and administrator uphold.

**Related pull requests:**

- [PR #13](https://github.com/lum-afk/Campus-Social-Network-Project/pull/13) — merged into main.

**Known limitations:**

- Concurrent moderation requests and production deployment have not been verified. Frontend build reports a non-blocking bundle-size warning.

### FR-08 — AI Discussion Summarization

**Owner:** Salama

**Status:** Implemented and tested locally

**Implementation:**

- Authenticated students can request on-demand summaries of visible discussions.
- Summaries include the original post and eligible comments.
- Generated summaries are explicitly labeled as AI-generated.
- Students can regenerate or dismiss summaries without modifying the original discussion.
- Provider failures do not prevent normal discussion access.

**Implementation evidence:**

- `POST /api/v1/posts/{post_id}/summary`
- `backend/app/ai/`
- `backend/app/core/config.py`
- `frontend/src/ai/DiscussionSummary.jsx`
- `frontend/src/ai/summary.css`
- `frontend/src/posts/PostCard.jsx`
- `docs/openapi.json`
- `docs/ai-setup.md`

**Testing evidence:**

- `test_summary_requires_authentication`
- `test_summary_success`
- `test_summary_rejects_private_discussion`
- `test_summary_rejects_unpublished_posts`
- `test_summary_excludes_hidden_and_deleted_comments`
- `test_provider_valid_summary`
- `test_provider_rejects_invalid_response`
- `test_provider_failure_handling`
- `test_provider_disabled`
- Live LM Studio summarization verified in the browser.
- Regeneration successfully included information from a newly added comment.
- Dismissal, provider unavailability and recovery verified manually.
- Full backend regression suite: 158 tests passed.
- Frontend lint, formatting and production build passed.

**Related pull requests:**

- [PR #14](https://github.com/lum-afk/Campus-Social-Network-Project/pull/14) — merged into feature/moderation and integrated into main through PR #13.

**Known limitations:**

- AI summaries may contain inaccuracies.
- Inference requires a configured and reachable provider.
- Production performance and summary accuracy at scale have not been evaluated.
- Formal accessibility verification remains pending.
- Frontend build reports a non-blocking bundle-size warning.


## 4. User Stories and Acceptance Criteria

### US-01 — Student Publishing a Post

**Owner:** Fatma

**Related requirements:** FR-03, FR-05

**Status:** Implemented and tested

| Acceptance criterion | Evidence | Result |
|---|---|---|
| Valid posts are saved and displayed to the selected audience | `test_fr03_api_can_create_post`, `test_fr05_university_post_is_visible`, `test_fr05_approved_member_can_view_restricted_post` | Passed |
| Empty and oversized posts are rejected | `test_fr03_empty_post_is_rejected`, `test_fr03_over_limit_post_is_rejected` | Passed |
| Users outside the selected audience are denied access | `test_fr05_outsider_cannot_read_community_post`, `test_fr05_api_private_post_is_protected` | Passed |

Manual browser testing verified post creation, audience selection and access restrictions across multiple accounts.

### US-02 — Organizer Collaborating on an Announcement

**Owner:** Mohammed

**Related requirement:** FR-04

**Status:** Implemented and tested

| Acceptance criterion | Evidence | Result |
|---|---|---|
| 1. When one authorized collaborator saves, the other receives the update in real time | `test_fr04_a_save_reaches_every_connected_organizer_live`; manual two-user browser test | Passed |
| 2. An unauthorized user cannot edit the draft | `test_fr04_connection_without_token_is_refused`, `test_fr04_connection_with_bad_token_is_refused`, `test_fr04_member_who_is_not_organizer_is_refused`, `test_fr04_user_who_loses_access_stops_receiving_and_is_disconnected`, `test_fr04_member_who_is_not_organizer_cannot_create_draft` | Passed |
| 3. An outdated edit is detected and does not silently overwrite newer content | `test_fr04_a_save_from_an_old_version_gets_a_conflict`, `test_fr04_publishing_an_outdated_version_is_refused`; manual browser test | Passed |
| 4. After reconnecting, the latest saved version is retrieved | `test_fr04_reconnecting_continues_from_the_latest_version`; manual test restarting the server | Passed |

Demo: log in as Amal and Bilal (see the README's demo accounts), open **Drafts → Spring robotics fair** in two browsers and save in one.

### US-03 — Student Requesting an AI Summary

**Owner:** Salama

**Related requirement:** FR-08

**Status:** Implemented and tested locally

- Students can request summaries on demand.
- Summaries are labeled as AI-generated and include an accuracy warning.
- The original discussion remains accessible.
- Unauthenticated requests and inaccessible discussions are rejected.
- Provider failures display an error without blocking normal discussion access.
- Automated API and provider tests passed.
- Browser testing verified generation, regeneration, dismissal, failure and recovery.

### US-04 — Moderator Reviewing a Report

**Owner:** Salama

**Related requirement:** FR-07

**Status:** Implemented and tested locally

| Acceptance criterion | Evidence | Result |
|---|---|---|
| Resolve a report and hide content | `test_appeal_lifecycle` fixture and hidden-status assertion | Passed |
| Record moderation decisions | `ModerationDecision` model and `decide_report` service | Passed (`test_moderation_decision_audit_record`) |
| Enforce independent review and author-only appeals | `test_appeal_lifecycle`, `test_escalation_and_private_appeals` | Passed |
| Reject expired appeals | `test_expired_appeal` (eight-day-old decision) | Passed |
| Escalate to administrator and uphold hiding | `test_escalation_and_private_appeals` | Passed |

## 5. Non-Functional Requirements

Non-functional requirements are evaluated separately from functional correctness. Passing functional tests does not establish that measurable performance, availability, scalability or accessibility targets have been achieved.

The owners below are proposed verification responsibilities and may be adjusted by the team.

| ID | Requirement and target | Proposed owner | Status and evidence |
|---|---|---|---|
| NFR-01 | 95% of post creation and retrieval requests within 3 seconds with 50 concurrent users | Fatma / Mohammed | Not verified under load |
| NFR-02 | Support 500 registered users and 50 concurrent users while meeting the performance target | Mohammed | Pending verification |
| NFR-03 | 99% monthly availability excluding scheduled maintenance | Mohammed | Not verified: the first release runs on a local machine with no public hosting (optional in the brief), so availability over a month cannot be measured. Kept as a target for a hosted release |
| NFR-04 | Daily backups and restoration within 4 hours | Mohammed | Not implemented: no hosting, so no scheduled backups. The data is one SQLite file (`backend/sila.db`) that can be copied to back it up and copied back to restore it |
| NFR-05 | Secure password hashing, protected functions and production HTTPS | Fatima / All | Pending full verification; post ownership and access tests passed |
| NFR-06 | Restricted community privacy and authorized AI input | Fatma / Salama | Post privacy and authorized AI input verified by local automated tests |
| NFR-07 | At least 4 of 5 first-time users create a post and select its audience without assistance | Fatma | Formal usability study not yet recorded |
| NFR-08 | Keyboard navigation and WCAG 2.2 AA text contrast | All | Full accessibility evaluation not yet recorded |
| NFR-09 | Moderation decisions recorded with actor, action, target and timestamp | Salama | Implemented: moderator ID, action, report-linked target and creation timestamp; verified by `test_moderation_decision_audit_record` |
| NFR-10 | 95% of saved draft updates delivered within 2 seconds with 10 active collaborators | Mohammed | Verified locally: `uv run python -m scripts.measure_draft_latency` connects 10 organizers to the real server and makes 50 saves (500 deliveries). 95% arrived within about 3 ms (slowest about 5 ms) in repeated runs on one laptop. The script reads connections one after another, so the times are an upper bound |

### NFR-06 — Post Privacy Evidence

The posts implementation checks verified identity, approved community membership, selected audience and publication status before content is returned.

The following tests support the post-privacy portion of this requirement:

- `test_fr05_outsider_cannot_read_community_post`
- `test_fr05_pending_member_cannot_view_post`
- `test_fr05_restricted_post_cannot_be_university_wide`
- `test_fr05_feed_excludes_private_posts`
- `test_fr06_api_private_interactions_are_blocked`

AI input privacy is additionally supported by:

- `test_summary_requires_authentication`
- `test_summary_rejects_private_discussion`
- `test_summary_rejects_unpublished_posts`
- `test_summary_excludes_hidden_and_deleted_comments`

These tests verify authentication, discussion visibility and exclusion
of hidden or deleted comments from AI input. Production provider
data-handling policies have not been independently verified.

## 6. Additional Scenarios

| Scenario | Description | Related requirements | Owner | Status |
|---|---|---|---|---|
| SC-01 | Registration and login | FR-01, NFR-05 | Fatima | Passed: tests/test_auth.py and manual browser test |
| SC-02 | Community joining and approval | FR-02 | Fatima | Passed: tests/test_communities.py and manual browser test |
| SC-03 | Post interaction | FR-06 | Fatma | Implemented and tested |
| SC-04 | Official community approval | FR-02 | Fatima | Passed: test_fr02_admin_approves_official_status and manual browser test |
| SC-05 | Load testing | NFR-01, NFR-02 | Fatma / Mohammed | Not verified |
| SC-06 | Monitoring and restoration | NFR-03, NFR-04 | Mohammed | Not applicable to the local first release (no hosting); see NFR-03 and NFR-04 |
| SC-07 | Interface testing | NFR-07, NFR-08 | All | Functional browser checks completed for posts; formal usability and accessibility verification pending |

### SC-03 — Post Interaction Evidence

- `test_fr06_duplicate_like_is_rejected`
- `test_fr06_repeated_like_is_safe`
- `test_fr06_api_like_and_unlike`
- `test_fr06_empty_comment_is_rejected`
- `test_fr06_maximum_comment_length_is_allowed`
- `test_fr06_long_comment_is_rejected`
- `test_fr06_outsider_cannot_interact_with_private_post`

These tests verify interaction permissions, one active like per user and post, unlike functionality and comment validation.

## 7. Testing Summary

### Posts and interactions verification

**Date:** 4 December 2026

| Check | Recorded result |
|---|---|
| Backend pytest suite | 115 passed |
| Backend Ruff check | Passed |
| Frontend ESLint | Passed |
| Frontend Prettier | Passed |
| Frontend production build | Successful |
| Post publishing and editing | Manual checks passed |
| Post deletion | Manual checks passed |
| Audience controls | Manual checks passed |
| Likes and comments | Manual checks passed |
| Multiple-account permissions | Manual checks passed |

The 115 passing tests represent the backend suite available at the time of testing, including authentication, communities, health checks, publishing, interactions and HTML sanitization.

This is not the final test count for the complete integrated application.

### Known development warnings

- The recorded development JWT secret produced key-length warnings. A sufficiently long random secret must be configured.
- The frontend build produced a bundle-size warning. The build completed successfully, but bundle optimization remains a possible improvement.

### Final integration verification

- Integrated backend verification at commit f68686f: 192 tests passed in 44.15 seconds.
- Ruff lint and formatting passed (61 files). ESLint, Prettier and Vite production build passed. npm reported zero vulnerabilities. Non-blocking bundle-size and install-script warnings were observed.
- Integrated automated tests passed for the application at commit f68686f. Feature-level manual browser verification was also completed.
- Clean Git worktree installation verified using uv sync --locked and npm ci. Mohammed reported fresh-clone verification during feature development.
- The final submission revision will be identified by the assignment-2 Git tag.

## 8. Contribution and Review Evidence

| Owner | Implementation area | Pull requests |
|---|---|---|
| Fatma | Posts, audience controls, likes and comments | [#9](https://github.com/lum-afk/Campus-Social-Network-Project/pull/9), [#10](https://github.com/lum-afk/Campus-Social-Network-Project/pull/10), [#11](https://github.com/lum-afk/Campus-Social-Network-Project/pull/11) |
| Fatima | Authentication and communities | Confirmed |
| Mohammed | Setup, real-time collaboration and demo data | [#4](https://github.com/lum-afk/Campus-Social-Network-Project/pull/4), [#5](https://github.com/lum-afk/Campus-Social-Network-Project/pull/5), [#18](https://github.com/lum-afk/Campus-Social-Network-Project/pull/18), [#19](https://github.com/lum-afk/Campus-Social-Network-Project/pull/19), [#22](https://github.com/lum-afk/Campus-Social-Network-Project/pull/22) |
| Salama | Moderation and AI | [#13](https://github.com/lum-afk/Campus-Social-Network-Project/pull/13), [#14](https://github.com/lum-afk/Campus-Social-Network-Project/pull/14) |

## 9. AI Assistance

ChatGPT assisted Fatma with implementation guidance, code drafting, debugging, automated test development and documentation preparation. The implementation was run locally, automated tests were executed, and the main features were manually tested through the browser.

Claude Code assisted Mohammed with the setup, the draft collaboration backend and frontend, the demo-data script, the NFR-10 measurement and this evidence. Every change was reviewed, the automated tests and linters were run, and the collaboration feature was tested live with two users in the browser. Commit messages and pull requests record the AI assistance.

ChatGPT assisted Salama with implementation guidance, code drafting, debugging, and automated tests. The moderation and AI features were tested locally using automated tests and manual browser workflows.

Other team members should record their own AI assistance where applicable.

## 10. Final Review

Each team member must complete their assigned sections and verify that the recorded evidence matches the final implementation.

- [ ] Fatma — FR-03, FR-05, FR-06, US-01 and SC-03 reviewed.
- [x] Fatima — FR-01, FR-02, SC-01, SC-02 and SC-04 completed.
- [x] Mohammed — FR-04, US-02, NFR-03, NFR-04, NFR-10 and SC-06 completed.
- [x] Salama — FR-07, FR-08, US-03 and US-04 completed.
- [ ] Shared non-functional requirements reviewed.
- [ ] Final integration and fresh-clone testing recorded.
- [ ] Documentation checked against the final submission version.
