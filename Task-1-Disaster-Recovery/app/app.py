import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

APP_ROLE = os.environ.get("APP_ROLE", "Primary")
DATA_FILE = "/data/state.json"


class ApplicationHandler(BaseHTTPRequestHandler):

    def send_response_json(self, status, data):
        response = json.dumps(data).encode()

        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()
        self.wfile.write(response)

    def do_GET(self):

        if self.path == "/health":
            self.send_response_json(200, {
                "status": "healthy",
                "role": APP_ROLE
            })

        elif self.path == "/data":
            if os.path.exists(DATA_FILE):
                with open(DATA_FILE, "r") as file:
                    data = json.load(file)
            else:
                data = {"message": "No data stored yet"}

            self.send_response_json(200, {
                "role": APP_ROLE,
                "data": data
            })

        else:
            self.send_response_json(200, {
                "message": "Disaster Recovery Application",
                "role": APP_ROLE
            })

    def do_POST(self):

        if self.path != "/data":
            self.send_response_json(404, {"error": "Not found"})
            return

        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)

        try:
            data = json.loads(body)

            os.makedirs("/data", exist_ok=True)

            with open(DATA_FILE, "w") as file:
                json.dump(data, file, indent=4)

            self.send_response_json(200, {
                "message": "Data saved successfully",
                "role": APP_ROLE,
                "data": data
            })

        except (ValueError, OSError):
            self.send_response_json(400, {
                "error": "Invalid data or storage error"
            })


server = HTTPServer(("0.0.0.0", 8000), ApplicationHandler)

print(APP_ROLE + " application started on port 8000", flush=True)

server.serve_forever()
