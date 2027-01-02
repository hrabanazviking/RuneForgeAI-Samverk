"""Agent guide battery (Védís interface slice, 2026-12-28).

Counted with: python3 -m unittest tests.test_agent_guide
"""
from __future__ import annotations

import unittest

from samverk import agent_guide as ag
from samverk.access_tokens import TOKEN_PREFIX
from samverk.api_contract import API_BASE, API_RESOURCES
from samverk.permission_engine import ROLES

BASE = "https://forge.example.invalid"


class ConstantTruthTests(unittest.TestCase):
    """The guide is built from the house's constants;
    if the house moves, these fail before an agent is
    misled."""

    def test_api_base_is_the_contracts(self):
        guide = ag.agent_guide(BASE)
        self.assertEqual(guide["api_base"], API_BASE)

    def test_token_prefix_is_the_stores(self):
        guide = ag.agent_guide(BASE)
        bearer = guide["authentication"][0]
        self.assertEqual(bearer["token_prefix"], TOKEN_PREFIX)
        self.assertEqual(TOKEN_PREFIX, "svk_")

    def test_ladder_is_the_engines(self):
        guide = ag.agent_guide(BASE)
        self.assertEqual(tuple(guide["permissions"]["ladder"]), ROLES)
        self.assertEqual(set(guide["permissions"]["words"]), set(ROLES))

    def test_every_journey_api_path_stands_in_the_contract(self):
        paths = {r.path for r in API_RESOURCES}
        guide = ag.agent_guide(BASE)
        for step in guide["first_change_journey"]:
            if step["method"] in ("GET", "POST", "PATCH", "DELETE"):
                self.assertIn(step["path"], paths, step["path"])


class AddressShapeTests(unittest.TestCase):
    def test_https_clone_url_shape(self):
        self.assertEqual(
            ag.https_clone_url(BASE + "/", "yrsa", "samverk"),
            f"{BASE}/yrsa/samverk.git")

    def test_ssh_clone_url_shape(self):
        self.assertEqual(
            ag.ssh_clone_url("forge.example.invalid", "yrsa", "samverk"),
            "git@forge.example.invalid:yrsa/samverk.git")

    def test_no_literal_instance_address_is_shipped(self):
        with self.assertRaises(ValueError):
            ag.agent_guide("")
        with self.assertRaises(ValueError):
            ag.ssh_clone_url("", "yrsa", "samverk")

    def test_ssh_shape_is_absent_without_a_configured_host(self):
        guide = ag.agent_guide(BASE)
        self.assertIsNone(guide["clone"]["ssh"])
        guide = ag.agent_guide(BASE, "forge.example.invalid")
        self.assertEqual(guide["clone"]["ssh"],
                         "git@forge.example.invalid:{owner}/{repo}.git")


class GuideContentTests(unittest.TestCase):
    def test_parity_is_stated(self):
        guide = ag.agent_guide(BASE)
        self.assertIn("ordinary account", guide["parity"])

    def test_discovery_is_the_contract_root(self):
        guide = ag.agent_guide(BASE)
        self.assertEqual(guide["discovery"]["url"], BASE + API_BASE)
        self.assertEqual(guide["discovery"]["method"], "GET")

    def test_three_auth_ways_are_named(self):
        guide = ag.agent_guide(BASE)
        kinds = [a["kind"] for a in guide["authentication"]]
        self.assertEqual(kinds,
                         ["bearer_token", "basic_token", "ssh_key"])

    def test_basic_law_token_never_password(self):
        guide = ag.agent_guide(BASE)
        basic = guide["authentication"][1]
        self.assertIn("never", basic["notes"])

    def test_uniform_not_found_is_stated(self):
        guide = ag.agent_guide(BASE)
        self.assertIn("same words", guide["errors"]["not_found"])

    def test_health_law_is_honest(self):
        guide = ag.agent_guide(BASE)
        self.assertEqual(guide["health"]["url"], BASE + "/healthz")
        self.assertIn("down", guide["health"]["law"])


class MarkdownRenderTests(unittest.TestCase):
    def test_markdown_carries_the_journey_in_order(self):
        text = ag.render_agent_guide_markdown(BASE)
        journey = ag.agent_guide(BASE)["first_change_journey"]
        positions = [text.index(step["step"][:24]) for step in journey]
        self.assertEqual(positions, sorted(positions))

    def test_markdown_names_prefix_and_base(self):
        text = ag.render_agent_guide_markdown(BASE)
        self.assertIn(TOKEN_PREFIX, text)
        self.assertIn(BASE + API_BASE, text)

    def test_markdown_has_no_real_instance_address(self):
        # The only address a render may carry is the one
        # the caller configured.
        text = ag.render_agent_guide_markdown(BASE)
        self.assertNotIn("tail", text.lower())
        self.assertNotIn("192.168", text)
        self.assertNotIn("100.", text)


if __name__ == "__main__":
    unittest.main()
