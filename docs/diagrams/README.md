# Sila — Architecture Diagram Sources

## Assignment 2 — Architecture as Built

The updated architecture diagrams describe the implemented Sila system at commit `78f8fd3`.

### Editable diagram sources

- [Editable PowerPoint architecture diagrams](assignment-2-architecture.pptx)
- [C4 system context](assignment-2-context.mmd)
- [C4 container diagram](assignment-2-containers.mmd)
- [C4 backend component diagram](assignment-2-components.mmd)
- [Entity relationship diagram](assignment-2-data-model.mmd)
- [Local deployment diagram](assignment-2-deployment.mmd)

### Architecture decisions

[Architecture Decision Records](../adr/001-architecture-as-built.md)

The updated architecture reflects:

- React frontend and FastAPI backend.
- SQLite persistence using SQLModel.
- REST API communication.
- Authentication and role-based access control.
- Moderation and appeal audit records.
- Configurable AI summarization tested with LM Studio.

Real-time collaboration is not represented as implemented in this snapshot and requires confirmation against the final submission.

## Assignment 1 — Historical Design

The original Assignment 1 diagrams are retained for comparison with the implemented architecture.

[Original editable Canva diagrams](https://canva.link/mnbu5ng6gg0l7hs)

[Original Assignment 1 report](../report/Sila-Assignment-1.pdf)

| File | Figure |
|---|---|
| `c4-context.png` | C4 system context |
| `c4-containers.png` | Planned container architecture |
| `c4-components.png` | Planned backend components |
| `collaboration-sequence.png` | Planned collaboration workflow |
| `er-users-communities.png` | Users and communities |
| `er-publishing.png` | Publishing and interactions |
| `er-moderation-appeals.png` | Moderation and appeals |

These historical figures represent the original design rather than the current implementation.