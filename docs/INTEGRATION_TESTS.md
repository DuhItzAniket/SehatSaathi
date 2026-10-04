# Integrated journey checks

The React application tests exercise complete screen flows: selecting a sample, sending, displaying a response and clearing; a failed request with preserved draft and stable retry ID; Hinglish switching; and consent followed by an editable transcript and an explicit voice-question send. Network and recorder objects are mocked with synthetic payloads. These tests do not prove microphone hardware, browser permissions or provider recognition quality.

The backend journey uses the actual FastAPI application through HTTP TestClient. It creates an owned session, asks local help and scheme-navigation questions in both languages, verifies unsupported-topic behavior, deletes the session and rejects further use. Speech route tests separately cover the gated upload path with synthetic account evidence and mocked provider work. Native media tests decode generated silence.

Real rendered UI and live local-server checks are recorded in phase 038. Clinical correctness, actual provider quality and rural-user comprehension require later evidence; they cannot be inferred from these engineering tests.
