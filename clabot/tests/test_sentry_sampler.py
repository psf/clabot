from django.test import SimpleTestCase

from clabot.settings import traces_sampler


def http_context(*headers, parent_sampled=None):
    return {
        "transaction_context": {"op": "http.server"},
        "parent_sampled": parent_sampled,
        "asgi_scope": {"type": "http", "headers": list(headers)},
    }


PROBE_UA = (b"user-agent", b"kube-probe/1.32")
BROWSER_UA = (b"user-agent", b"Mozilla/5.0")


class TestTracesSampler(SimpleTestCase):
    def test_kube_probe_is_not_traced(self):
        self.assertEqual(traces_sampler(http_context((b"host", b"cla.python.org"), PROBE_UA)), 0.0)

    def test_other_requests_are_traced(self):
        self.assertEqual(traces_sampler(http_context(BROWSER_UA)), 1.0)
        self.assertEqual(traces_sampler(http_context()), 1.0)

    def test_parent_decision_wins(self):
        self.assertEqual(traces_sampler(http_context(PROBE_UA, parent_sampled=True)), 1.0)
        self.assertEqual(traces_sampler(http_context(BROWSER_UA, parent_sampled=False)), 0.0)

    def test_non_http_transactions_are_traced(self):
        context = {"transaction_context": {"op": "queue.task"}, "parent_sampled": None}
        self.assertEqual(traces_sampler(context), 1.0)

    def test_errors_fall_back_to_tracing(self):
        self.assertEqual(traces_sampler({"asgi_scope": {"headers": [(b"only-one",)]}}), 1.0)
