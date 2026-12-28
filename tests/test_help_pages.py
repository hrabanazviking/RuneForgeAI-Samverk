"""Help hall battery (Védís interface slice, 2026-12-28).

Counted with: python3 -m unittest tests.test_help_pages
"""
from __future__ import annotations

import unittest

from samverk import help_pages as hp
from samverk.layout_shell import SURFACES


class RegistryTests(unittest.TestCase):
    def test_registry_is_coherent(self):
        self.assertEqual(hp.audit_help(), [])

    def test_every_group_has_a_topic(self):
        for group in hp.GROUPS:
            self.assertTrue(
                any(t.group == group for t in hp.TOPICS.values()),
                group)

    def test_core_questions_have_topics(self):
        for slug in ("start-here", "access-tokens",
                     "create-a-repository", "clone-and-first-push",
                     "issues", "pull-requests", "review-a-change",
                     "mirrors", "stay-safe", "for-agents",
                     "when-something-goes-wrong"):
            self.assertIn(slug, hp.TOPICS)

    def test_unknown_topic_is_refused_in_words(self):
        with self.assertRaises(hp.HelpPageError) as caught:
            hp.get_topic("no-such-topic")
        self.assertEqual(caught.exception.reason, "topic_unknown")

    def test_step_may_not_point_at_a_missing_door(self):
        with self.assertRaises(hp.HelpPageError) as caught:
            hp.HelpStep("Do the thing.", "no_such_surface")
        self.assertEqual(caught.exception.reason,
                         "step_surface_unknown")

    def test_every_named_surface_stands_in_the_shell(self):
        for topic in hp.TOPICS.values():
            for step in topic.steps:
                if step.surface is not None:
                    self.assertIn(step.surface, SURFACES)

    def test_every_topic_has_steps_and_a_summary(self):
        for topic in hp.TOPICS.values():
            self.assertTrue(topic.steps, topic.slug)
            self.assertTrue(topic.summary, topic.slug)


class HonestyTests(unittest.TestCase):
    def test_repo_creation_names_the_landed_door(self):
        topic = hp.get_topic("create-a-repository")
        words = " ".join(s.words for s in topic.steps)
        self.assertIn("POST /api/v1/repos", words)
        self.assertIn("landed", words)

    def test_mirror_topic_states_the_read_only_law(self):
        topic = hp.get_topic("mirrors")
        words = " ".join(s.words for s in topic.steps)
        self.assertIn("read-only", words)

    def test_no_topic_promises_an_unbuilt_page(self):
        # The help hall's own law: words may name a surface
        # only where the shell registry knows it (covered
        # above); text must never call a contract a page.
        for topic in hp.TOPICS.values():
            for step in topic.steps:
                self.assertNotIn("click here", step.words.lower())


class RenderTests(unittest.TestCase):
    def test_index_lists_every_topic(self):
        page = hp.render_index_page()
        for slug in hp.topic_slugs():
            self.assertIn(f'href="/help/{slug}"', page)
        self.assertIn("<h1>Help</h1>", page)

    def test_topic_page_renders_steps_in_order(self):
        topic = hp.get_topic("access-tokens")
        page = hp.render_topic_page("access-tokens")
        positions = [page.index(s.words[:24]) for s in topic.steps]
        self.assertEqual(positions, sorted(positions))

    def test_topic_page_names_the_door_in_text(self):
        page = hp.render_topic_page("access-tokens")
        self.assertIn("(On the Access tokens page.)", page)

    def test_topic_page_links_read_next(self):
        page = hp.render_topic_page("access-tokens")
        self.assertIn('href="/help/stay-safe"', page)

    def test_pages_carry_the_shell_nav(self):
        self.assertIn('<nav aria-label="Primary">',
                      hp.render_index_page())
        self.assertIn('<nav aria-label="Primary">',
                      hp.render_topic_page("start-here"))

    def test_pages_emit_no_script(self):
        for slug in hp.topic_slugs():
            self.assertNotIn("<script", hp.render_topic_page(slug))
        self.assertNotIn("<script", hp.render_index_page())

    def test_unknown_topic_page_is_refused(self):
        with self.assertRaises(hp.HelpPageError):
            hp.render_topic_page("nope")


if __name__ == "__main__":
    unittest.main()
