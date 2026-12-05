# Sila - Assignment 2 Architecture Decisions

## Purpose

This document records the implemented architecture and differences from the Assignment 1 blueprint.

## ADR-01: Modular monolith

The backend uses a single FastAPI application organized into authentication, communities, posts, moderation, AI integration and shared core modules.

This keeps local deployment and integration straightforward while maintaining separation of responsibilities.

## ADR-02: SQLite persistence

The implemented application uses SQLite with SQLModel instead of the originally planned PostgreSQL database.

SQLite simplifies local setup and demonstration without requiring a separate database server. PostgreSQL remains a possible future deployment option.

## ADR-03: REST-based communication

The React frontend communicates with the FastAPI backend using REST endpoints and JSON.

WebSocket-based collaborative editing from the original blueprint is not implemented in the current version.

## ADR-04: Optional AI integration

Discussion summarization uses a configurable OpenAI-compatible provider. Local inference was manually verified using LM Studio.

Only authorized discussion content is supplied to the provider. Generated summaries are explicitly labelled, and provider failures do not prevent access to the original discussion.

## ADR-05: Moderation and appeal audit records

ModerationDecision and AppealResolution provide dedicated records of moderation decisions and appeal reviews.

These records capture the responsible user, action or outcome, reason and timestamp. This replaces the generic audit entity proposed in the original blueprint for these workflows.

## ADR-06: Database constraints

Membership uses an individual primary key and a unique user-community pair.

Like uses a composite primary key consisting of user_id and post_id.

Each report must target exactly one post or comment. This rule is enforced through application validation.

Each moderation decision can receive at most one appeal through the unique decision_id constraint.

Multiple appeal resolution records support review and escalation history.

## ADR-07: Current deployment scope

The demonstrated deployment runs React with Vite, FastAPI with Uvicorn, SQLite and an optional local LM Studio server.

Production HTTPS infrastructure, external email delivery and PostgreSQL are not claimed as implemented.

## Differences from the original blueprint

| Planned design | Current implementation |
| --- | --- |
| PostgreSQL | SQLite |
| REST and WebSockets | REST and JSON |
| Collaborative draft editing | Not implemented |
| External AI provider | Configurable provider tested with LM Studio |
| Generic audit entity | Dedicated moderation and appeal records |
| Composite membership primary key | Individual ID with unique membership pair |
| Production deployment | Local development and demonstration |

The Assignment 1 report remains a historical design artifact. Updated Assignment 2 diagrams describe the implemented system.
