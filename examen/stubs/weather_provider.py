
import json

from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse


class WeatherProvider(BaseHTTPRequestHandler):

    def do_GET(self):
        path = urlparse(self.path).path

        if path != "/v1/forecast":
            self.send_error(404)
            return

        today = date.today()

        dates = [
            (today + timedelta(days=i)).isoformat()
            for i in range(14)
        ]

        body = {
            "daily": {
                "time": dates,
                "weathercode": [0] * 14,
                "temperature_2m_max": [30.0] * 14,
                "temperature_2m_min": [20.0] * 14,
                "precipitation_probability_max": [10] * 14
            }
        }

        payload = json.dumps(body).encode()

        self.send_response(200)
        self.send_header(
            "Content-Type", "application/json"
        )
        self.send_header(
            "Content-Length", str(len(payload))
        )
        self.end_headers()
        self.wfile.write(payload)


if __name__ == "__main__":
    ThreadingHTTPServer(
        ("0.0.0.0", 8000),
        WeatherProvider
    ).serve_forever()
