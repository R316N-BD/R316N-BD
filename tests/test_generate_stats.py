import unittest
from unittest.mock import Mock
from xml.etree import ElementTree

from scripts.generate_stats import fetch_stats, render_cards


def response(stars, cursor=None, more=False):
    return {"data": {"user": {
        "repositories": {"totalCount": 2, "nodes": [
            {"stargazerCount": n} for n in stars
        ], "pageInfo": {"hasNextPage": more, "endCursor": cursor}},
        "followers": {"totalCount": 3},
        "contributionsCollection": {"contributionCalendar": {
            "totalContributions": 2, "weeks": [
                {"contributionDays": [{"date": "2026-01-31", "contributionCount": 1,
                                      "contributionLevel": "FIRST_QUARTILE"}]},
                {"contributionDays": []},
                {"contributionDays": [{"date": "2026-02-08", "contributionCount": 1,
                                      "contributionLevel": "FUTURE_LEVEL"}]},
            ],
        }},
    }}}


class StatsTests(unittest.TestCase):
    def test_pagination_sums_stars(self):
        request = Mock(side_effect=[response([4], "next", True), response([7])])
        user, stars = fetch_stats("example", request)
        self.assertEqual(stars, 11)
        self.assertEqual(user["repositories"]["totalCount"], 2)
        self.assertEqual(request.call_args_list[1].args[1]["variables"]["cursor"], "next")

    def test_missing_and_repeated_cursor(self):
        for pages in ([response([1], None, True)],
                      [response([1], "repeat", True), response([2], "repeat", True)]):
            with self.subTest(pages=pages):
                with self.assertRaisesRegex(RuntimeError, "pagination cursor"):
                    fetch_stats("example", Mock(side_effect=pages))

    def test_missing_user(self):
        with self.assertRaisesRegex(RuntimeError, "no user"):
            fetch_stats("example", Mock(return_value={"data": {"user": None}}))

    def test_graphql_error(self):
        with self.assertRaisesRegex(RuntimeError, "denied"):
            fetch_stats("example", Mock(return_value={"errors": [{"message": "denied"}]}))

    def test_empty_week_and_unknown_level_render_valid_svgs(self):
        user = response([1])["data"]["user"]
        stats, calendar = render_cards(user, 1)
        ElementTree.fromstring(stats)
        root = ElementTree.fromstring(calendar)
        self.assertIn("Jan", calendar)
        self.assertIn("Feb", calendar)
        cells = root.findall(".//{http://www.w3.org/2000/svg}rect")
        self.assertTrue(any(cell.get("fill") == "#24364b" and
                            cell.find("{http://www.w3.org/2000/svg}title") is not None
                            for cell in cells))


if __name__ == "__main__":
    unittest.main()
