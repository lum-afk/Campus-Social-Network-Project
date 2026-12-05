# Sila — Frontend

The Sila frontend provides the user interface for a private university social network. It allows verified university users to access communities, publish posts and interact with other students.

This frontend is part of AI1220 Assignment 2.

## 1. Technology Stack

| Technology   | Purpose                                 |
| ------------ | --------------------------------------- |
| React        | User interface and reusable components  |
| Vite         | Development server and production build |
| React Router | Navigation between application pages    |
| JavaScript   | Application logic                       |
| CSS          | Component and page styling              |
| TipTap       | Rich-text post editing                  |
| Fetch API    | Communication with the FastAPI backend  |
| ESLint       | JavaScript code quality checks          |
| Prettier     | Consistent code formatting              |

## 2. Requirements

- Node.js 24
- npm
- A running Sila backend

For backend installation and configuration, see the [root README](../README.md).

## 3. Installation and Running

From the repository root:

```bash
cd frontend
npm ci
npm run dev
```

Open:

http://localhost:5173

The backend must also be running. In a separate terminal, starting from the repository root:

```bash
cd backend
uv run uvicorn app.main:app --reload
```

The backend runs at http://127.0.0.1:8000.

The Vite development proxy forwards API requests to the backend. The browser does not connect directly to the database.

## 4. Frontend Structure

The following structure reflects the authentication, community and posts implementation available when this README was initially prepared.

```text
frontend/
├── README.md
├── package.json
├── package-lock.json
├── vite.config.js
├── eslint.config.js
├── index.html
└── src/
    ├── main.jsx
    ├── App.jsx
    ├── HomePage.jsx
    ├── api.js
    ├── index.css
    ├── auth/
    │   ├── AccountBar.jsx
    │   ├── LoginPage.jsx
    │   ├── RegisterPage.jsx
    │   ├── VerifyPage.jsx
    │   └── session.js
    ├── communities/
    │   ├── CommunitiesPage.jsx
    │   ├── CommunityPage.jsx
    │   └── OfficialRequestsPage.jsx
    ├── drafts/
    │   ├── DraftsPage.jsx
    │   ├── DraftEditorPage.jsx
    │   ├── useDraftSocket.js
    │   ├── draftState.js
    │   └── drafts.css
    ├── posts/
    │   ├── FeedPage.jsx
    │   ├── PostCard.jsx
    │   ├── PostForm.jsx
    │   ├── RichTextEditor.jsx
    │   └── posts.css
    ├── moderation/
    │   ├── ModerationPage.jsx
    │   ├── ReportButton.jsx
    │   ├── ReasonForm.jsx
    │   └── moderation.css
    └── ai/
        ├── DiscussionSummary.jsx
        └── summary.css
```

The frontend is organized by feature. AI summarization is integrated into the post discussion interface rather than exposed as a separate application route.

## 5. Application Routing

Application routes are defined in `src/App.jsx` using React Router.

| Route                       | Component            | Purpose                                             |
| --------------------------- | -------------------- | --------------------------------------------------- |
| `/`                         | HomePage             | Application entry point and backend health status   |
| `/register`                 | RegisterPage         | Student account registration                        |
| `/verify`                   | VerifyPage           | Account verification                                |
| `/login`                    | LoginPage            | Student login                                       |
| `/communities`              | CommunitiesPage      | Browse, create and join communities                 |
| `/communities/:communityId` | CommunityPage        | View and manage a specific community                |
| `/official-requests`        | OfficialRequestsPage | Administrator review of official community requests |
| `/feed`                     | FeedPage             | Campus feed and post interactions                   |
| `/moderation`               | ModerationPage       | Reports, moderation decisions and appeals           |
| `/drafts`                   | DraftsPage           | Organizers create and list announcement drafts      |
| `/drafts/:draftId`          | DraftEditorPage      | Edit a draft live with other organizers, publish it |

Protected backend operations require an authenticated user with the appropriate permissions.

## 6. Shared Components and Utilities

### api.js

Provides the shared `apiFetch()` function used to communicate with the backend.

Responsibilities:

- Adds the `/api/v1` prefix to API requests.
- Includes the authentication bearer token.
- Sends JSON request bodies.
- Parses API responses.
- Handles backend error messages.
- Handles successful responses without a response body.

Using a shared API helper avoids repeating request and error-handling logic across components.

### session.js

Manages the authentication token in browser local storage.

The module provides functions for retrieving, storing and clearing the token.

The backend remains responsible for validating authentication and permissions.

### AccountBar.jsx

Displays the current user's name and role, provides navigation links and allows the user to log out.

Unauthenticated users are redirected to the login page when accessing protected pages that use AccountBar.

## 7. Feature Modules

### 7.1 Authentication and Communities

The authentication module supports registration, verification and login.

The communities module provides interfaces for creating communities, joining open communities, requesting membership in restricted communities and managing official status requests.

The backend determines which actions each user is authorized to perform.

### 7.2 Posts and Interactions

The posts module implements FR-03, FR-05 and FR-06.

#### FeedPage.jsx

Responsible for:

- Retrieving posts visible to the authenticated user.
- Retrieving the current user's account information.
- Retrieving communities where the user can publish.
- Displaying the post creation form.
- Rendering individual post cards.
- Updating the displayed feed after successful operations.
- Displaying loading, empty and error states.

#### PostForm.jsx

Responsible for creating posts.

It supports three audience options:

1. University-wide.
2. Community only.
3. University-wide from an open community.

The community dropdown displays approved memberships. When the third option is selected, restricted communities are excluded.

The form validates the visible character count before submitting the post. The backend independently validates all content and audience permissions.

#### RichTextEditor.jsx

Provides rich-text editing through TipTap.

Supported toolbar options include:

- Bold
- Italic
- Underline
- Headings
- Bullet lists
- Numbered lists
- Links

The editor returns HTML and a visible character count to its parent component.

Posts must contain between 1 and 2,000 visible characters. The backend sanitizer and validator make the final acceptance decision.

#### PostCard.jsx

Displays an individual post, including:

- Author name
- Publication timestamp
- Audience
- Sanitized rich-text content
- Like count
- Comment count

The component also supports:

- Editing and deleting the current user's posts.
- Confirmation before deleting a post.
- Liking and unliking.
- Retrieving and displaying comments.
- Creating plain-text comments.

Comments must contain between 1 and 500 characters.

#### posts.css

Contains styling for the feed, rich-text editor, publishing form, post cards, editing controls, likes and comments.

### 7.3 Real-Time Collaboration

Owner: Mohammed

Organizers of a community prepare an announcement together and see each other's saves without reloading (FR-04, US-02). The message formats are in [`docs/websocket.md`](../docs/websocket.md).

| File                  | What it does                                                                                                                         |
| --------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| `DraftsPage.jsx`      | Lists your drafts and creates a new one in a community you organize (REST).                                                          |
| `DraftEditorPage.jsx` | The editor: reuses `RichTextEditor`, saves over the WebSocket, publishes through REST with an audience choice.                       |
| `useDraftSocket.js`   | Custom hook that keeps one WebSocket open (token in `?token=`), reconnects with growing waits after a drop, and closes on page exit. |
| `draftState.js`       | One plain function that decides what each server message does to the editor, so every rule is in one place.                          |

**Conflicts:** a save sends the version it started from. If someone saved first, the server refuses it and nothing is overwritten. A newer version replaces your text only when you have no unsaved changes; otherwise a banner offers **Use latest version**. A refused user (not an organizer) sees only "You may not edit this draft."

### 7.4 Moderation and Appeals

Owner: Salama

Implements FR-07 and US-04 through reporting controls and a dedicated moderation and appeals page.

| File                 | Responsibility                                                                           |
| -------------------- | ---------------------------------------------------------------------------------------- |
| `ModerationPage.jsx` | Displays moderation decisions, pending reports and appeals according to the user's role. |
| `ReportButton.jsx`   | Allows users to report posts and comments with a reason.                                 |
| `ReasonForm.jsx`     | Shared form for submitting reports, decisions and appeal reasons.                        |
| `moderation.css`     | Styles the moderation and reporting interface.                                           |

The `/moderation` route allows users to view their hiding decisions and submit appeals within seven days. Moderators can dismiss reports, hide content, uphold or overturn appeals, or escalate appeals to administrators. Administrators review escalated appeals.

The backend enforces permissions and independent appeal review. Successful actions refresh the displayed data, and failures are communicated through error messages.

### 7.5 AI Discussion Summarization

Owner: Salama

Implements FR-08 and US-03 through the discussion summary component integrated into the feed.

| File                    | Responsibility                                                         |
| ----------------------- | ---------------------------------------------------------------------- |
| `DiscussionSummary.jsx` | Requests, validates, displays, regenerates and dismisses AI summaries. |
| `summary.css`           | Styles the summary interface.                                          |

The component calls `POST /api/v1/posts/{post_id}/summary` through the shared API client. It validates the response's post identifier, AI-generated flag and non-empty summary text.

Loading indicators, accessible status messages and error alerts communicate the request state. Generated summaries are explicitly labelled as AI-generated and include an accuracy warning.

If the AI provider is unavailable, users can continue reading the original discussion. No separate frontend route is required.

## 8. Posts API Integration

All endpoints below use the `/api/v1` prefix.

| Method | Endpoint                       | Purpose                       |
| ------ | ------------------------------ | ----------------------------- |
| GET    | `/auth/me`                     | Retrieve current user         |
| GET    | `/posts`                       | Retrieve visible posts        |
| POST   | `/posts`                       | Publish a post                |
| GET    | `/posts/available-communities` | Retrieve approved communities |
| PATCH  | `/posts/{post_id}`             | Edit a post                   |
| DELETE | `/posts/{post_id}`             | Delete a post                 |
| PUT    | `/posts/{post_id}/likes/me`    | Like a post                   |
| DELETE | `/posts/{post_id}/likes/me`    | Unlike a post                 |
| GET    | `/posts/{post_id}/comments`    | Retrieve comments             |
| POST   | `/posts/{post_id}/comments`    | Create a comment              |

For the complete API specification, see:

- [OpenAPI specification](../docs/openapi.json)
- Interactive API documentation at http://127.0.0.1:8000/docs

## 9. State Management

The frontend uses React's built-in state management rather than an additional state management library.

- `useState` stores component data, form values and interaction states.
- `useEffect` retrieves data when pages load.
- Props pass data from parent components to child components.
- Callback functions communicate successful changes back to parent components.

For example, when a post is edited successfully, PostCard passes the updated post to FeedPage. FeedPage replaces the corresponding item in its posts state.

This allows the interface to update without requiring a full browser refresh.

## 10. Security and Validation

Frontend validation improves usability but does not replace backend authorization.

The implementation follows these principles:

- API requests include the authentication token.
- Editing and deletion controls are displayed only for the post author.
- Community selection is limited to approved memberships.
- Restricted communities cannot be selected for university-wide community publishing.
- Post and comment character limits are checked.
- Backend errors are displayed to the user.
- API credentials and database access remain on the backend.

Rich-text HTML is sanitized by the backend before storage. PostCard renders the sanitized HTML returned by the API.

Comments are rendered as ordinary React text, which escapes HTML rather than executing it.

The backend independently enforces authentication, ownership, membership, audience restrictions and content validation.

The local storage token approach is suitable for the coursework implementation but requires additional security review before production deployment.

## 11. Testing and Quality Checks

From the frontend directory:

### ESLint

```bash
npm run lint
```

### Formatting check

```bash
npm run format:check
```

### Apply formatting

```bash
npm run format
```

### Production build

```bash
npm run build
```

### Preview the production build

```bash
npm run preview
```

The build output is generated in `dist/`.

The development server is recommended for the full-stack local demonstration.

## 12. Manual Testing

The following posts and interactions checks were performed using fictional student accounts:

| Test                                                  | Recorded result |
| ----------------------------------------------------- | --------------- |
| Register, verify and log in                           | Passed          |
| Publish a rich-text post                              | Passed          |
| Edit an existing post                                 | Passed          |
| Delete an existing post                               | Passed          |
| Publish a university-wide post                        | Passed          |
| Publish a community-only post                         | Passed          |
| Publish a university-wide post from an open community | Passed          |
| Restrict private posts to authorized members          | Passed          |
| Hide editing controls from non-authors                | Passed          |
| Like and unlike a post                                | Passed          |
| Create and retrieve comments                          | Passed          |
| Preserve saved data after refreshing                  | Passed          |

Backend testing also supports the validation and authorization rules.

The recorded development run passed 115 backend tests before the remaining team modules were fully integrated.

See [Requirements Status and Traceability](../docs/requirements-status.md) for detailed acceptance criteria and test references.

## 13. Known Limitations

- The frontend uses a development JWT authentication configuration that requires security review before production use.
- The production build completes successfully but reports a JavaScript bundle-size warning.
- Likes and comments are not synchronized live across browser sessions.
- Editing posts preserves the original audience and community.
- The rich-text toolbar exposes a subset of the backend sanitizer's supported formatting.
- Sanitized rich-text rendering is currently implemented in PostCard rather than a separate shared RichTextView component.
- Formal usability and accessibility targets have not yet been fully evaluated.
- Full integration testing must be recorded after all team features are merged.

## 14. Troubleshooting

### Backend is unreachable

Check that the backend development server is running on port 8000.

### Registration rejects the email address

Use a fictional email address belonging to one of the approved domains configured in the backend.

The default development domain is `university.example`.

### Protected pages redirect to login

Log in again. The authentication token may be missing, invalid or expired.

### No communities appear in the publishing form

Join an open community or obtain approved membership in a restricted community.

University-wide community publishing only supports open communities.

### Changes made by another account are not visible

Refresh the page to retrieve the latest posts, likes and comments.

## 15. AI Assistance

ChatGPT assisted with drafting the posts frontend, implementation guidance, debugging, testing guidance and documentation.

The posts implementation was executed locally and manually tested through the browser. The associated backend tests and frontend quality checks were also executed.

## 16. Related Documentation

- [Project README](../README.md)
- [Team Blueprint](../docs/blueprint.md)
- [Assignment 1 Requirements](../docs/report/assignment-1-source.md)
- [Requirements Status and Traceability](../docs/requirements-status.md)
- [OpenAPI Specification](../docs/openapi.json)
