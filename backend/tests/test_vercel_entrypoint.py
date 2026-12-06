import unittest

from api.index import app


class VercelEntrypointTests(unittest.TestCase):
    def test_vercel_exports_fastapi_application(self):
        self.assertEqual(app.title, "Royal Skye Birds POS API")
        self.assertTrue(any(route.path == "/api/health" for route in app.routes))

    def test_application_startup_has_no_database_schema_mutations(self):
        # Serverless instances can start concurrently. Schema migrations and
        # one-time data bootstrapping must run outside the request lifecycle.
        self.assertEqual(app.router.on_startup, [])


if __name__ == "__main__":
    unittest.main()
