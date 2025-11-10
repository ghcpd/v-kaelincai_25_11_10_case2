This mocks folder documents how to simulate network patterns for tests.

- baseline server uses query parameters appended to client URL to simulate failures: `?drop_after_percent=30` (server returns 500 at that point), `?corrupt=1` simulates a corrupted chunk error.
