"""D1 clarification for V3 using the same response contract and decision code."""

from pathlib import Path

from catalystkb.lp04_screening_v3 import Response, judge


VERSION = 'lp-screening-3.1'
PROTOCOL = Path('docs/literature_screening_protocol_v3_1.md')
PROMPT_PATH = Path('artifacts/LP/LP-04/protocol/screening_v3_1_prompt.txt')
PROMPT = PROMPT_PATH.read_bytes().decode('utf-8')
