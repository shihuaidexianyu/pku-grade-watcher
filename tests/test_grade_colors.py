import unittest

from models import Course
from notifier import EmailNotifier
from grade_colors import grade_color_style


class GradeColorStyleTests(unittest.TestCase):
    def test_numeric_grade_uses_pku_gpa_proportion_for_gradient(self):
        style = grade_color_style("80")

        self.assertFalse(style.is_rainbow)
        self.assertAlmostEqual(style.proportion, 75.0)
        self.assertIn("linear-gradient(to right", style.background)
        self.assertIn("hsl(62.5,97.5%,67.5%)", style.background)
        self.assertIn("75%", style.background)

    def test_full_score_uses_gpa_simulator_rainbow(self):
        style = grade_color_style("100")

        self.assertTrue(style.is_rainbow)
        self.assertIn("#c5fcc5,#ffd1d1,#d1d1ff", style.background)
        self.assertIn("background-size:1800px 200px", style.inline_background_style())

    def test_failing_grade_uses_gpa_simulator_failing_color(self):
        style = grade_color_style("59")

        self.assertFalse(style.is_rainbow)
        self.assertEqual(style.base_color, "hsl(-10,50%,50%)")
        self.assertEqual(style.proportion, 100.0)

    def test_pass_like_grade_uses_gpa_simulator_neutral_color(self):
        style = grade_color_style("P")

        self.assertFalse(style.is_rainbow)
        self.assertEqual(style.base_color, "hsl(218,20%,85%)")

    def test_email_renders_compact_score_card_layout(self):
        notifier = EmailNotifier(
            smtp_server="smtp.example.com",
            smtp_port=587,
            username="user",
            password="password",
            from_email="from@example.com",
            to_email="to@example.com",
        )
        course = Course(
            course_id="test",
            course_name="测试课程",
            grade="80",
            gpa="3.25",
            term="2025-2026-1",
            credit="3",
        )

        html = notifier._build_email_content("测试内容", course)

        self.assertIn("course-score-card", html)
        self.assertIn("gpa-grade-strip", html)
        self.assertIn("height:14px", html)
        self.assertIn("linear-gradient(to right", html)
        self.assertIn("hsl(62.5,97.5%,67.5%)", html)
        self.assertIn("font-size:42px", html)
        self.assertIn(">80<", html)
        self.assertIn("GPA 3.25 · 3 学分 · 2025-2026-1", html)
        self.assertNotIn("测试内容", html)
        self.assertNotIn("学分</div>", html)
        self.assertNotIn("绩点</div>", html)
        self.assertNotIn("PKU Grade Watcher", html)
        self.assertNotIn("北大成绩监控通知</div>", html)
        self.assertNotIn("通知内容", html)
        self.assertNotIn("凡我不能创造的", html)


if __name__ == "__main__":
    unittest.main()
