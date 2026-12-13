import importlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

HELPERS = Path(__file__).resolve().parents[1] / 'skills/editonny/engine/helpers'
sys.path.insert(0, str(HELPERS))


class SubtitleExportTests(unittest.TestCase):
    def test_sidecars_apply_the_same_accepted_text_corrections(self):
        from export_subtitles import export_subtitles
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); project = root / 'project'; project.mkdir()
            edit = root / 'edit'; (edit / 'transcripts').mkdir(parents=True)
            (project / 'project.json').write_text(json.dumps({'edit': '../edit', 'corrections': {'Codecs': 'Codex'}}))
            (edit / 'transcripts/cut.json').write_text(json.dumps({'words': [{'text': 'Codecs', 'start': 0.1, 'end': 0.9}]}))
            for format_name in ('srt', 'vtt'):
                output = root / ('captions.' + format_name)
                export_subtitles(project, format_name, output)
                self.assertIn('Codex', output.read_text())
                self.assertNotIn('Codecs', output.read_text())

    def test_srt_vtt_preserve_unicode_negation_and_timing_without_overwrite(self):
        self.assertTrue((HELPERS / 'export_subtitles.py').exists(), 'Subtitle delivery is missing')
        module = importlib.import_module('export_subtitles')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); project = root / 'project'; project.mkdir()
            edit = root / 'edit'; (edit / 'transcripts').mkdir(parents=True)
            (project / 'project.json').write_text(json.dumps({'edit': '../edit'}))
            (edit / 'transcripts/cut.json').write_text(json.dumps({'words': [
                {'text': 'Não', 'start': 0.1, 'end': 0.4}, {'text': 'mude', 'start': 0.4, 'end': 0.9}]}))
            for name in ('srt', 'vtt'):
                output = root / ('captions.' + name)
                module.export_subtitles(project, name, output)
                text = output.read_text()
                self.assertIn('Não mude', text)
                self.assertIn('00:00:00,100' if name == 'srt' else '00:00:00.100', text)
                with self.assertRaises(FileExistsError):
                    module.export_subtitles(project, name, output)

    def _export(self, words, format_name='srt', max_words=3):
        from export_subtitles import export_subtitles
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); project = root / 'project'; project.mkdir()
            edit = root / 'edit'; (edit / 'transcripts').mkdir(parents=True)
            (project / 'project.json').write_text(json.dumps({'edit': '../edit', 'captions': {'maxWords': max_words}}))
            (edit / 'transcripts/cut.json').write_text(json.dumps({'words': words}))
            output = root / ('captions.' + format_name)
            export_subtitles(project, format_name, output)
            return output.read_text()

    def test_zero_duration_word_does_not_block_delivery(self):
        words = [{'text': 'a', 'start': 0.10, 'end': 0.30}, {'text': 'o', 'start': 0.40, 'end': 0.40},
                 {'text': 'vendedor', 'start': 0.42, 'end': 0.90}]
        self.assertEqual(self._export(words, 'srt'), '1\n00:00:00,100 --> 00:00:00,900\na o vendedor\n\n')
        self.assertEqual(self._export(words, 'vtt'), 'WEBVTT\n\n1\n00:00:00.100 --> 00:00:00.900\na o vendedor\n\n')

    def test_zero_duration_word_never_becomes_a_cue_without_duration(self):
        trailing = [{'text': 'um', 'start': 0.1, 'end': 0.3}, {'text': 'dois', 'start': 0.3, 'end': 0.6},
                    {'text': 'o', 'start': 0.7, 'end': 0.7}]
        self.assertEqual(self._export(trailing, max_words=2), '1\n00:00:00,100 --> 00:00:00,700\num dois o\n\n')
        leading = [{'text': 'o', 'start': 0.1, 'end': 0.1}, {'text': 'vendedor', 'start': 0.2, 'end': 0.6}]
        self.assertEqual(self._export(leading, max_words=1), '1\n00:00:00,100 --> 00:00:00,600\no vendedor\n\n')

    def test_unmeasurable_word_times_are_still_rejected(self):
        isolated = [{'text': 'um', 'start': 0.1, 'end': 0.3}, {'text': 'o', 'start': 2.0, 'end': 2.0},
                    {'text': 'dois', 'start': 4.0, 'end': 4.3}]
        for words in (isolated, [{'text': 'o', 'start': 0.4, 'end': 0.4}], [{'text': 'o', 'start': 0.4, 'end': 0.3}],
                      [{'text': 'o', 'start': -0.1, 'end': 0.3}], [{'text': 'o', 'start': 0.1}],
                      [{'text': 'o', 'start': 0.1, 'end': float('nan')}]):
            with self.assertRaisesRegex(ValueError, 'Subtitle'):
                self._export(words)


if __name__ == '__main__':
    unittest.main()
