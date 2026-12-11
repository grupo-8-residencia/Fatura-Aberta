# Figma Make setup notes

## Runtime deployment

Live preview is configured and verified with both required processes:

- Next.js serves the interface on the managed `$PORT`.
- FastAPI serves the application API on `127.0.0.1:8000`.

Deploy preview was explicitly skipped because this repository does not produce a standalone static
site. The interface depends on FastAPI routes at runtime, and this is not the platform-generated
Payload/Next.js template supported by the runtime deploy-preview adapter.

`figma make verify-deploy` currently fails because `.figma/make/deploy` is intentionally absent.
Creating a static adapter script would either point at a non-static Next.js build or remove the
API-backed core experience. Publishing requires an approved Figma Cloud runtime architecture before
a deploy script can be added safely.
