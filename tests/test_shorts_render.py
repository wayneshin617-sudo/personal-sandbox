import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

_spec = importlib.util.spec_from_file_location("render", Path(__file__).resolve().parents[1] / "shorts" / "render.py")
render = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(render)

SRC = str(render.ROOT / "assets" / "sfx" / "pop.wav")


def config(**over):
    cfg = {
        "slug": "t",
        "title": ["한 줄", "두 줄"],
        "lines": [{"text": "로봇 손이 카드 마술을 한다", "kw": "카드 마술", "dur": 2, "sfx": "whoosh@start"},
                  {"text": "이번엔 동전", "kw": "동전", "dur": 2, "sfx": "pop@+0.5:-3, ding@end"}],
        "shots": [{"src": SRC, "start": 0, "dur": 1}, {"src": SRC, "start": 0, "dur": 1}],
    }
    cfg.update(over)
    return cfg


def load(cfg):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False)
    return render.load_config(f.name)


class ConfigTest(unittest.TestCase):
    def test_defaults_are_cyan_and_two_sfx(self):
        cfg = load(config())
        self.assertEqual(cfg["hl_color"], "#5CE1E6")
        self.assertEqual(cfg["sfx_max"], 2)

    def test_rejects_yellow_and_pink(self):
        for color in ("#FFE14D", "#FF69B4"):
            with self.assertRaises(render.ConfigError):
                load(config(hl_color=color))

    def test_rejects_slow_motion(self):
        cfg = config()
        cfg["shots"][0]["speed"] = 0.5
        with self.assertRaisesRegex(render.ConfigError, "슬로모션"):
            load(cfg)

    def test_rejects_keyword_not_in_text(self):
        cfg = config()
        cfg["lines"][0]["kw"] = "없는말"
        with self.assertRaisesRegex(render.ConfigError, "없는말"):
            load(cfg)

    def test_shot_durations_scale_to_lines(self):
        cfg = load(config())
        total, scale = render.fit_shot_durations(cfg)
        self.assertEqual(total, 4.0)
        self.assertEqual(scale, 2.0)
        self.assertEqual([s["dur"] for s in cfg["shots"]], [2.0, 2.0])


class SfxTest(unittest.TestCase):
    def test_parse_times_and_cap(self):
        events = render.parse_sfx(load(config()))
        self.assertEqual([(e["name"], e["t"]) for e in events], [("whoosh", 0.0), ("pop", 2.5)])

    def test_unknown_sfx(self):
        cfg = config()
        cfg["lines"][0]["sfx"] = "nope@start"
        with self.assertRaisesRegex(render.ConfigError, "없는 효과음"):
            render.parse_sfx(load(cfg))


class TextTest(unittest.TestCase):
    def test_split_line_by_words(self):
        self.assertEqual(render.split_line("짧은 줄", 20), ["짧은 줄"])
        self.assertEqual(render.split_line("가나다라 마바사아 자차카타", 9), ["가나다라 마바사아", "자차카타"])

    def test_highlight_keyword(self):
        out = render.highlight("만든 곳 LinkerBot", "LinkerBot", "&H00E6E15C&")
        self.assertIn("{\\c&H00E6E15C&}LinkerBot", out)

    def test_ass_color_is_bgr(self):
        self.assertEqual(render.ass_color("#5CE1E6"), "&H00E6E15C&")

    def test_credit_splits_long_line(self):
        credit = "영상: ETH Zürich ACP 프로젝트 페이지 (2026.10) · 기사: Interesting Engineering (2026.10.05)"
        self.assertEqual(len(render.credit_lines(credit)), 2)
        self.assertEqual(render.credit_lines("영상: 공식"), ["영상: 공식"])


if __name__ == "__main__":
    unittest.main()
