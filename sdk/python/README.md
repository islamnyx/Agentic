# Agentic Python client

Install with `python -m pip install ./sdk/python` from the repository root using Python 3.10 or newer. In the [Integration Hub](../../technical/phases/integration-hub.md), create a Python connection. Set its temporary token in the `AGENTIC_TOKEN` environment variable on the client. Keep owner credentials outside the client.

```python
from agentic_hub import Client

client = Client("http://127.0.0.1:8000")
print(client.check_in())
```

For an agent with permission to request a registered tool, handle a pending approval explicitly.

```python
from agentic_hub import ApprovalRequired

try:
    result = client.invoke("read_invoices", {})
except ApprovalRequired as review:
    print("Waiting for the owner to review", review.approval_id)
else:
    print(result["decision"])
```

After owner approval, submit the identical call once in the same session. The SDK never retries automatically. For a connector requiring a brokered lease, pass `lease_token=` with the short-lived lease. Other HTTP failures raise `httpx.HTTPStatusError`. Check the outcome before retrying an operation after a timeout.
