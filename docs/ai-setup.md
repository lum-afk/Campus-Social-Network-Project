# AI Discussion Summarization Setup

Sila supports optional AI discussion summarization through an
OpenAI-compatible API. The local implementation was tested using
LM Studio and Qwen3-4B-2507.

## Local setup

1. Install LM Studio.
2. Download or select the Qwen3-4B-2507 model.
3. Open the Model Server tab.
4. Start the local server on port 1234.
5. Keep local network sharing disabled.
6. Verify the server using:

   curl http://127.0.0.1:1234/v1/models

## Backend configuration

Update the following values in backend/.env while preserving
the existing database and authentication settings:

    LLM_BASE_URL=http://127.0.0.1:1234/v1
    LLM_MODEL=qwen/qwen3-4b-2507
    LLM_API_KEY=
    LLM_TIMEOUT_SECONDS=60

Use the exact model identifier returned by the models endpoint.
Restart the backend after changing its environment configuration.

Do not add AI_ENABLED to the environment file. AI availability
is derived from the configured model and base URL.

Never commit the actual .env file or API credentials.

## Using the feature

- Sign in to Sila.
- Open a visible discussion.
- Select Summarize discussion.
- Select Regenerate summary to request an updated summary.
- Select Dismiss summary to hide the generated result.

Summaries are explicitly labeled as AI-generated.
The original discussion remains available.

## Privacy and reliability

The backend checks discussion access before requesting a summary.
Hidden and deleted comments are excluded from AI input.
Provider credentials remain on the backend.

When the provider is unavailable, Sila displays an error without
preventing users from reading the original discussion.

Local inference avoids sending discussion content to an external
AI service when LM Studio is configured on localhost.

## Limitations

AI summaries may contain inaccuracies.
Generation speed depends on the model and available hardware.
Each developer must configure a reachable AI provider.
Production performance and summary accuracy at scale have not
been evaluated.
