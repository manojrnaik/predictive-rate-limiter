# predictive-rate-limiter
# Predictive LLM Rate-Limit Controller & Backpressure Engine

High-volume enterprise GenAI features frequently suffer from provider rate-limit crashes (`HTTP 429`) during sudden traffic spikes. This project provides an asynchronous token-aware traffic manager designed to pre-calculate payload sizes, enforce strict rate-limiting boundaries, and queue requests smoothly to prevent system failures.

## Key Features
- **Token Estimation Control**: Uses `tiktoken` to check request sizes before any network calls occur.
- **Asynchronous Backpressure Management**: Holds and regulates bursts of traffic smoothly instead of throwing errors.
- **Dynamic Decay Calculations**: Automatically updates available token capacity using time-based decay formulas.
- **Defensive Buffer Allocation**: Reserves bucket capacity for generated outputs to keep tracking synchronized with providers.

## System Performance under Surge Conditions

| Ingress Traffic Load Type | Standard Architecture Response | Controlled Bucket Response |
| :--- | :--- | :--- |
| Normal Traffic Patterns | 0.3s Normal Execution | 0.3s Zero-Overhead Pass-Through |
| High-Volume Burst Surge | HTTP 429 Failure / Crashed Requests ❌ | Smart Queueing & Safe Resolution |
| Oversized Document Upload | Queue Freeze / System Stalled ❌ | Immediate Rejection with Log Warning ⚠️ |
