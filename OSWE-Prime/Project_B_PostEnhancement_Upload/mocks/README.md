This mocks folder documents how to simulate network patterns for tests.

- enhanced server supports SSE reporting of upload progress and query params for throttling or simulating errors: `?drop_after_percent=30` (server returns 500), `?corrupt=1` triggers a corrupt chunk; `?throttle_ms=50` slows server-side chunk processing.
