
import base64
import json
import os
import time

from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError


BASE = "http://rabbitmq:15672/api"

credentials = (
    "examen:" + os.environ["E2E_CLIENT_SECRET"]
)

authorization = base64.b64encode(
    credentials.encode()
).decode()


def call(method, path, body=None):
    payload = (
        json.dumps(body).encode()
        if body is not None
        else None
    )

    request = Request(
        BASE + path,
        data=payload,
        method=method,
        headers={
            "Authorization": f"Basic {authorization}",
            "Content-Type": "application/json"
        }
    )

    with urlopen(request, timeout=5) as response:
        return response.read()


for attempt in range(60):
    try:
        call("GET", "/overview")
        break

    except (URLError, HTTPError):
        time.sleep(2)

else:
    raise RuntimeError(
        "RabbitMQ no esta disponible"
    )


call(
    "PUT",
    "/exchanges/%2F/closet.events",
    {
        "type": "topic",
        "durable": True,
        "auto_delete": False,
        "internal": False,
        "arguments": {}
    }
)


for queue in ["calendar.q", "stats.q"]:

    call(
        "PUT",
        f"/queues/%2F/{queue}",
        {
            "durable": True,
            "auto_delete": False,
            "arguments": {}
        }
    )

    call(
        "POST",
        f"/bindings/%2F/e/closet.events/q/{queue}",
        {
            "routing_key": "closet.calendar.#",
            "arguments": {}
        }
    )

    print(f"Cola preparada: {queue}")


print("Topologia RabbitMQ de pruebas preparada")
