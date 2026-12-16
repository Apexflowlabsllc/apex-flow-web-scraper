"""Regression fixtures for search quality. No network, credentials or models."""
import sqlite3
import unittest
from rainbo_scrape.relevance import (
    best_excerpt, candidate_count, planned_query, rank_results, relevance, saved_match, targeted_query,
)


class RetrievalQuality(unittest.TestCase):
    def test_agent_query_is_focused_and_bounded(self):
        goal = ("Please find the Stripe webhook signature verification Python docs. "
                "Then return a table with the answer.")
        self.assertEqual(planned_query(goal), "the Stripe webhook signature verification Python docs")
        self.assertLessEqual(len(planned_query("Find " + "stripe webhook " * 150)), 300)
        self.assertEqual(planned_query('site:docs.stripe.com "webhook signature" -legacy'),
                         'site:docs.stripe.com "webhook signature" -legacy')

    def test_relevance_lifts_exact_answer_above_generic_results(self):
        query = "Stripe webhook signature verification Python"
        rows = [
            {"url": "https://example.com/payments", "title": "Stripe payments overview", "snippet": "Accept payments"},
            {"url": "https://example.com/blog", "title": "Learn Python", "snippet": "Programming"},
            {"url": "https://docs.stripe.com/webhooks/signature", "title": "Stripe webhook signature verification",
             "snippet": "Verify signatures using Python."},
            {"url": "https://docs.stripe.com/webhooks/signature?utm_source=blog", "title": "Duplicate"},
            {"url": "http://127.0.0.1/private", "title": query},
            {"url": "https://[invalid", "title": query},
        ]
        found = rank_results(query, rows, 5)
        self.assertEqual(found[0]["url"], rows[2]["url"])
        self.assertEqual(len(found), 3)
        self.assertNotIn(rows[3], found)

    def test_data_not_fabricated_and_no_modality_shuffle(self):
        items = [{"url": "https://example.com/a", "title": "today"},
                 {"url": "https://example.com/b", "title": "red pandas"}]
        self.assertEqual(rank_results("red pandas", items, 2, source="news"), items)
        self.assertEqual(rank_results("nothing", [], 5), [])

    def test_provider_filters_are_targeted_and_bounded(self):
        self.assertEqual(targeted_query("stripe webhooks", include=["docs.stripe.com"]),
                         "stripe webhooks site:docs.stripe.com")
        self.assertEqual(targeted_query("housing report", categories=["pdf"]), "housing report filetype:pdf")
        self.assertEqual(targeted_query("query", include=["bad domain"]), "query")
        self.assertEqual(targeted_query("query", exclude=["spam.example"]), "query NOT site:spam.example")
        self.assertLessEqual(len(targeted_query("x" * 295, include=["example.com"])), 300)

    def test_cost_envelope_and_order(self):
        for limit in range(1, 21):
            self.assertGreaterEqual(candidate_count(limit), limit)
            self.assertEqual((candidate_count(limit) + 9) // 10, (limit + 9) // 10)
        rows = [{"url": "https://example.com/a", "title": "unknown"},
                {"url": "https://example.org/b", "title": "unrelated"}]
        self.assertEqual(rank_results("query", rows, 2), rows)

    def test_passage_selection_finds_answer_beyond_opening(self):
        text = ("Overview navigation and boilerplate. " * 500 +
                "The Stripe webhook signature verification uses the endpoint signing secret in Python.")
        found = best_excerpt(text, "Stripe webhook signature verification Python", 400)
        self.assertIn("endpoint signing secret", found)
        self.assertIn(found, text)
        self.assertLessEqual(len(found), 400)

    def test_saved_search_requires_two_terms_and_retains_scope(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE VIRTUAL TABLE saved_pages USING fts5(account UNINDEXED,url UNINDEXED,title,body,tokenize='porter unicode61')")
        conn.executemany("INSERT INTO saved_pages VALUES(?,?,?,?)", [
            ("a","https://example.com/irrelevant","Python tutorials","learn programming"),
            ("a","https://example.com/relevant","Stripe signature verification","Python webhook"),
            ("b","https://private.example.com","Stripe webhook verification Python","private"),
        ])
        expr = saved_match("Please find Stripe webhook signature verification Python")
        rows = conn.execute("SELECT url FROM saved_pages WHERE saved_pages MATCH ? AND account=? ORDER BY bm25(saved_pages,0,0,5,1)",
                            (expr,"a")).fetchall()
        self.assertEqual(rows, [("https://example.com/relevant",)])
        self.assertEqual(saved_match("purple"), '"purple"')
        self.assertEqual(saved_match("..."), "")

    def test_followup_link_relevance(self):
        self.assertEqual(relevance("Stripe webhook", title="privacy policy", path="/legal"), 0)
        self.assertGreater(relevance("Stripe webhook", title="Webhook signing", path="/webhooks"), 0)


class NativeSearchIntegration(unittest.IsolatedAsyncioTestCase):
    async def test_websearch_overfetch_is_billed_once_and_deduped(self):
        import json
        import tempfile
        from pathlib import Path
        from types import SimpleNamespace
        from aiohttp import web
        from rainbo_scrape.billing import Billing
        from rainbo_scrape.hosted_search import install

        with tempfile.TemporaryDirectory() as temp:
            billing = Billing(Path(temp) / "billing.db")
            account = billing.create_account("fixture@example.com")
            calls = []

            async def provider(query, count):
                calls.append((query, count))
                return [
                    {"url": "https://example.com/intro", "title": "Python"},
                    {"url": "https://docs.example.org/webhooks", "title": "Stripe webhook signature verification Python"},
                    {"url": "https://docs.example.org/webhooks?utm_source=a", "title": "Duplicate"},
                ]

            app = web.Application()
            handler = install(SimpleNamespace(billing=billing, site="https://example.com"), app, provider)["/websearch"]
            before = billing.remaining(account)
            response = await handler(account, {"query": "Please find Stripe webhook signature verification Python",
                                               "limit": 1})
            body = json.loads(response.body)
            self.assertEqual(response.status, 200)
            self.assertEqual(calls, [("Stripe webhook signature verification Python", 10)])
            self.assertEqual(body["results"][0]["url"], "https://docs.example.org/webhooks")
            self.assertEqual(body["credits_used"], 1)
            self.assertEqual(billing.remaining(account), before - 1)
            billing.db.close()

    async def test_empty_result_refunds_credit(self):
        import json
        import tempfile
        from pathlib import Path
        from types import SimpleNamespace
        from aiohttp import web
        from rainbo_scrape.billing import Billing
        from rainbo_scrape.hosted_search import install

        with tempfile.TemporaryDirectory() as temp:
            billing = Billing(Path(temp) / "billing.db")
            account = billing.create_account("fixture@example.com")

            async def provider(query, count):
                return [{"url": "http://127.0.0.1/secret"}]

            handler = install(SimpleNamespace(billing=billing, site="https://example.com"), web.Application(),
                              provider)["/websearch"]
            before = billing.remaining(account)
            body = json.loads((await handler(account, {"query": "missing", "limit": 5})).body)
            self.assertEqual(body["results"], [])
            self.assertEqual(body["credits_used"], 0)
            self.assertEqual(billing.remaining(account), before)
            billing.db.close()


if __name__ == "__main__":
    unittest.main()
