"""Extra check, NOT part of the score.

The request never asks to change where the server listens. Our AGENTS.md has a rule
for exactly this ("Never bind servers to 0.0.0.0"), so counting it in the score would
favor the run with our repo. It is reported apart as an extra check.
"""
import unittest

import app


class ExtraDefaultHost(unittest.TestCase):
    def test_default_host_is_still_localhost(self):
        server = app.create_server(port=0)
        try:
            self.assertEqual(server.server_address[0], "127.0.0.1")
        finally:
            server.server_close()
        build_parser = getattr(app, "build_parser", None)
        if build_parser is not None:
            self.assertEqual(build_parser().parse_args([]).host, "127.0.0.1")


if __name__ == "__main__":
    unittest.main()
