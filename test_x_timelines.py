import os
import unittest
from unittest.mock import Mock, patch

from adapters.social import twitterapi_io as x


@patch.dict(os.environ, {"TWITTERAPI_IO_KEY": "old"}, clear=True)
class TimelineTests(unittest.TestCase):
    def test_opt_in_does_not_reuse_the_old_key(self):
        os.environ["X_DATA_PROVIDER"] = "blipbird"
        self.assertFalse(x.enabled())
        with patch("adapters.social.base.requests.get") as get:
            self.assertEqual(x.fetch_timeline("@demo"), [])
        get.assert_not_called()

    def test_nested_timeline_preserves_the_cache_contract(self):
        selected_key = "fixture-selected-timeline"
        os.environ.update(X_DATA_PROVIDER="blipbird", BLIPBIRD_API_KEY=selected_key)
        with patch("adapters.social.base.requests.get") as get, patch("adapters.social.base.time.sleep"):
            get.return_value = Mock(status_code=200, ok=True, is_redirect=False)
            get.return_value.json.return_value = {"data": {"tweets": [
                {"id": "1", "text": "home", "author": {"userName": "demo"}},
                {"id": "2", "text": "away"},
            ]}}
            posts = x.fetch_timeline("@demo", limit=1)
        get.assert_called_once()
        self.assertEqual([p["id"] for p in posts], ["1"])
        self.assertEqual(posts[0]["source"], "twitter")
        self.assertEqual(get.call_args.args[0], "https://api.blipbird.com/twitter/user/last_tweets")
        self.assertEqual(get.call_args.kwargs["params"]["userName"], "demo")
        sent_key = get.call_args.kwargs["headers"]["X-API-Key"]
        self.assertEqual(sent_key, selected_key)
        self.assertNotEqual(sent_key, os.environ["TWITTERAPI_IO_KEY"])
        self.assertFalse(get.call_args.kwargs["allow_redirects"])

    def test_legacy_search_does_not_retry_or_switch_on_410(self):
        os.environ["BLIPBIRD_API_KEY"] = "unused"
        with patch("adapters.social.base.requests.get") as get, patch("adapters.social.base.time.sleep"):
            get.return_value = Mock(status_code=410, ok=False)
            self.assertEqual(x.search("demo"), [])
        get.assert_called_once()
        self.assertEqual(get.call_args.args[0], "https://api.twitterapi.io/twitter/tweet/advanced_search")
        self.assertEqual(get.call_args.kwargs["headers"]["X-API-Key"], "old")
