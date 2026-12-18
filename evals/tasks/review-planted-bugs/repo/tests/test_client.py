import json
import unittest

from tracker import Client


class FakeTransport:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, method, url, headers):
        self.calls.append((method, url, headers))
        return self.responses.pop(0)


class NoLimit:
    window = 1.0

    def allow(self):
        return True


class ClientTests(unittest.TestCase):
    def make_client(self, responses):
        transport = FakeTransport(responses)
        client = Client("https://api.example.test/", transport, api_key="k1",
                        limiter=NoLimit(), sleep=lambda seconds: None)
        return client, transport

    def test_get_status_returns_parsed_body(self):
        body = json.dumps({"id": "PX1", "status": "in_transit"})
        client, transport = self.make_client([(200, body)])
        self.assertEqual(client.get_status("PX1"), {"id": "PX1", "status": "in_transit"})
        method, url, headers = transport.calls[0]
        self.assertEqual(method, "GET")
        self.assertEqual(url, "https://api.example.test/v1/parcels/PX1")
        self.assertEqual(headers["Authorization"], "Bearer k1")

    def test_list_events(self):
        body = json.dumps({"events": [{"code": "PICKUP"}, {"code": "HUB"}]})
        client, _ = self.make_client([(200, body)])
        codes = [event["code"] for event in client.list_events("PX1")]
        self.assertEqual(codes, ["PICKUP", "HUB"])

    def test_retries_server_error_then_succeeds(self):
        body = json.dumps({"id": "PX2", "status": "delivered"})
        client, transport = self.make_client([(503, "busy"), (200, body)])
        self.assertEqual(client.get_status("PX2")["status"], "delivered")
        self.assertEqual(len(transport.calls), 2)


if __name__ == "__main__":
    unittest.main()
