import importlib.util
import tempfile
import unittest
import sys
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts" / "check_heredoc.py"
spec = importlib.util.spec_from_file_location("check_heredoc", SCRIPT)
checker = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = checker
spec.loader.exec_module(checker)


class CheckerTests(unittest.TestCase):
    def check_text(self, text: str):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "test.sh"
            path.write_text(text, encoding="utf-8")
            return checker.check(path)

    def test_valid_quoted_delimiter(self):
        errors, _ = self.check_text("cat <<'PAYLOAD'\nhello\nPAYLOAD\n")
        self.assertEqual(errors, [])

    def test_indented_terminator(self):
        errors, _ = self.check_text("cat <<EOF\nhello\n  EOF\n")
        self.assertTrue(any("leading whitespace" in e for e in errors))

    def test_missing_terminator(self):
        errors, _ = self.check_text("cat <<EOF\nhello\n")
        self.assertTrue(any("no matching terminator" in e for e in errors))

    def test_multiple_heredocs(self):
        errors, _ = self.check_text("cat <<A <<'B'\nfirst\nA\nsecond\nB\n")
        self.assertEqual(errors, [])

    def test_here_string_is_not_heredoc(self):
        errors, _ = self.check_text("cat <<< 'hello'\n")
        self.assertEqual(errors, [])

    def test_quoted_operator_in_string_is_ignored(self):
        errors, _ = self.check_text("echo '<<NOT_A_HEREDOC'\n")
        self.assertEqual(errors, [])

    def test_tab_stripping_terminator(self):
        errors, _ = self.check_text("cat <<-EOF\n\thello\n\tEOF\n")
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
