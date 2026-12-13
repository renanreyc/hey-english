from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.lint_content import english_units, lint, split_front_matter


class Lint(unittest.TestCase):
    def test_the_shipped_content_is_clean(self):
        self.assertEqual(lint(), [])

    def test_units_come_out_in_page_order(self):
        body = (
            '{{< example "Hello." "Olá." >}}\n'
            '{{< scene "art/x.svg" "alt" >}}\nThe fox jumps.\nHe walks away.\n---\nA raposa pula.\nEle vai embora.\n{{< /scene >}}\n'
            '{{< recall "Pergunta?" "Thank you." "obrigado" >}}\n'
        )
        units = [(kind, text) for kind, text, _ in english_units(body)]
        self.assertEqual(
            units,
            [("example", "Hello."), ("scene", "The fox jumps."), ("scene", "He walks away."), ("recall", "Thank you.")],
        )

    def test_front_matter_is_read(self):
        front, body = split_front_matter("---\ntitle: X\nband: first-stories\n---\ntext\n")
        self.assertEqual(front["band"], "first-stories")
        self.assertEqual(body.strip(), "text")


if __name__ == "__main__":
    unittest.main()
