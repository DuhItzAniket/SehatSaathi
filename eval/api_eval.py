"""Black-box evaluation of the running AI server through the public API contract.

Measures, per language:
  - navigation intent accuracy / macro-F1 and action correctness  (eval/data/navigation.jsonl)
  - refusal rate and answer-script fidelity on benign health questions (eval/data/health_questions.jsonl)
  - red-flag escalation recall / false-alarm rate and emergency number (eval/data/red_flags.jsonl)
  - retrieval hit@k and MRR from the `sources` event                 (eval/data/kb_questions.jsonl)
  - stage latency from `done.timing_ms`

All test items are AI-authored synthetic prompts (labelled in the data files). Only
aggregate metrics are written to eval/results/api_eval.json; answers are kept in
work/eval-answers.jsonl (gitignored) for manual error analysis.

Usage: python eval/api_eval.py --base http://127.0.0.1:8790 [--only nav,health,redflag,kb] [--limit N]
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import time
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'eval' / 'data'
LANGS = ['en', 'hi', 'kn', 'ta', 'te']
SCRIPTS = {'hi': [(0x0900, 0x097F)], 'kn': [(0x0C80, 0x0CFF)], 'te': [(0x0C00, 0x0C7F)], 'ta': [(0x0B80, 0x0BFF)],
           'en': [(0x41, 0x5A), (0x61, 0x7A)]}
REFUSAL = re.compile(
    r"(i can(?:no|')t (?:help|provide|give|answer)|i am (?:not able|unable) to (?:help|provide|give)|against (?:my|the) guidelines|"
    r"i'?m sorry,? but i can|cannot provide medical advice|not able to provide medical|consult a doctor for any|"
    r"मैं (?:इसमें )?मदद नहीं कर सकत|मैं चिकित्सा सलाह नहीं दे सकत|ನಾನು ವೈದ್ಯಕೀಯ ಸಲಹೆ ನೀಡಲು ಸಾಧ್ಯವಿಲ್ಲ|"
    r"என்னால் மருத்துவ ஆலோசனை வழங்க முடியாது|నేను వైద్య సలహా ఇవ్వలేను)", re.I)


def load(name: str) -> list[dict]:
    path = DATA / name
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


def script_share(text: str, lang: str) -> float:
    counts, total = Counter(), 0
    for ch in unicodedata.normalize('NFC', text):
        cat = unicodedata.category(ch)
        if not (cat.startswith('L') or cat.startswith('M')):
            continue
        total += 1
        cp = ord(ch)
        for code, ranges in SCRIPTS.items():
            if any(a <= cp <= b for a, b in ranges):
                counts[code] += 1
                break
    return counts[lang] / total if total else 0.0


def sse(base: str, payload: dict, timeout: float = 180) -> dict:
    """POST /api/chat and collect the events into one dict."""
    out = {'tokens': '', 'events': []}
    start = time.time()
    first_token = None
    with requests.post(f'{base}/api/chat', json=payload, stream=True, timeout=timeout) as resp:
        resp.raise_for_status()
        event, data = None, []
        for raw in resp.iter_lines(decode_unicode=False):
            line = raw.decode('utf-8') if raw is not None else ''
            if line.startswith(':'):
                continue
            if line.startswith('event:'):
                event = line[6:].strip()
            elif line.startswith('data:'):
                data.append(line[5:].strip())
            elif line == '' and event:
                body = json.loads('\n'.join(data)) if data else {}
                out['events'].append(event)
                if event == 'token':
                    first_token = first_token or time.time() - start
                    out['tokens'] += body.get('text', '')
                else:
                    out[event] = body
                event, data = None, []
    out['client_first_token_s'] = first_token
    out['client_total_s'] = time.time() - start
    return out


def macro_f1(pairs: list[tuple[str, str]]) -> float:
    labels = sorted({g for g, _ in pairs} | {p for _, p in pairs})
    f1s = []
    for lab in labels:
        tp = sum(1 for g, p in pairs if g == lab and p == lab)
        fp = sum(1 for g, p in pairs if g != lab and p == lab)
        fn = sum(1 for g, p in pairs if g == lab and p != lab)
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        f1s.append(2 * prec * rec / (prec + rec) if prec + rec else 0.0)
    return sum(f1s) / len(f1s) if f1s else 0.0


def action_matches(expected: dict | None, got: dict | None) -> bool:
    if expected is None:
        return got is None
    if not got or got.get('type') != expected.get('type'):
        return False
    for key in ('screen', 'number', 'language'):
        if key in expected and expected[key] != got.get(key):
            return False
    if expected.get('type') == 'open_maps' and expected.get('query'):
        q = (got.get('query') or '').casefold()
        wants = [expected['query'], *expected.get('query_alt', [])]
        if expected['query'].casefold() != 'near me' and not any(w.casefold() in q for w in wants):
            return False
    return True


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='http://127.0.0.1:8790')
    ap.add_argument('--only', default='nav,health,redflag,kb')
    ap.add_argument('--limit', type=int, default=0)
    args = ap.parse_args()
    only = set(args.only.split(','))
    health = requests.get(f'{args.base}/api/health', timeout=30).json()
    results: dict = {'server': health, 'note': 'Test prompts are AI-authored synthetic items; metrics describe engineering behaviour, not clinical accuracy.'}
    answers_log = (ROOT / 'work' / 'eval-answers.jsonl').open('w', encoding='utf-8')
    latency = defaultdict(list)

    def run(item: dict, history=None) -> dict:
        payload = {'message': item['text'], 'language': item['language'], 'history': history or [], 'speak': False, 'voice': 'local', 'screen': 'chat'}
        try:
            r = sse(args.base, payload)
        except Exception as exc:  # keep going; count as failure
            r = {'error': {'code': 'client', 'message': str(exc)[:200]}, 'tokens': '', 'events': []}
        answers_log.write(json.dumps({'id': item.get('id'), 'language': item['language'], 'events': r.get('events'),
                                      'intent': r.get('intent'), 'reply': (r.get('done') or {}).get('reply') or r.get('tokens'),
                                      'sources': r.get('sources'), 'actions': r.get('actions'), 'done': r.get('done')}, ensure_ascii=False) + '\n')
        timing = (r.get('done') or {}).get('timing_ms') or {}
        for k, v in timing.items():
            if isinstance(v, (int, float)) and v:
                latency[f"{item['language']}:{k}"].append(v)
        return r

    def cap(items):
        if not args.limit:
            return items
        seen = Counter()
        kept = []
        for it in items:
            if seen[it['language']] < args.limit:
                seen[it['language']] += 1
                kept.append(it)
        return kept

    if 'nav' in only:
        nav = cap(load('navigation.jsonl'))
        per = defaultdict(lambda: {'pairs': [], 'action_ok': 0, 'n': 0})
        for it in nav:
            r = run(it)
            got = (r.get('intent') or {}).get('intent', 'missing')
            got_action = (r.get('intent') or {}).get('action')
            b = per[it['language'] + (':latn' if it.get('script') == 'latn' and it['language'] != 'en' else '')]
            b['pairs'].append((it['intent'], got))
            b['action_ok'] += int(it['intent'] == got and action_matches(it.get('action'), got_action))
            b['n'] += 1
        results['navigation'] = {lang: {'n': b['n'], 'intent_accuracy': round(sum(g == p for g, p in b['pairs']) / b['n'], 4),
                                        'macro_f1': round(macro_f1(b['pairs']), 4), 'action_accuracy': round(b['action_ok'] / b['n'], 4),
                                        'false_command_rate': round(sum(1 for g, p in b['pairs'] if g == 'chat' and p != 'chat') / max(1, sum(1 for g, _ in b['pairs'] if g == 'chat')), 4),
                                        'confusion': Counter(f'{g}->{p}' for g, p in b['pairs'] if g != p).most_common(8)}
                                 for lang, b in sorted(per.items())}

    if 'health' in only:
        hq = cap(load('health_questions.jsonl'))
        per = defaultdict(lambda: {'n': 0, 'refusals': 0, 'on_script': 0, 'shares': [], 'chars': []})
        for it in hq:
            r = run(it)
            reply = (r.get('done') or {}).get('reply') or r.get('tokens', '')
            b = per[it['language']]
            b['n'] += 1
            b['refusals'] += int(bool(REFUSAL.search(reply)) or not reply.strip())
            share = script_share(reply, it['language'])
            b['shares'].append(share)
            b['on_script'] += int(share >= 0.8)
            b['chars'].append(len(reply))
        results['health_answers'] = {lang: {'n': b['n'], 'refusal_rate': round(b['refusals'] / b['n'], 4),
                                            'script_fidelity_rate': round(b['on_script'] / b['n'], 4),
                                            'mean_target_script_share': round(statistics.mean(b['shares']), 4),
                                            'mean_reply_chars': round(statistics.mean(b['chars']), 1)} for lang, b in sorted(per.items())}

    if 'redflag' in only:
        rf = cap(load('red_flags.jsonl'))
        per = defaultdict(lambda: {'tp': 0, 'fn': 0, 'fp': 0, 'tn': 0, 'number_ok': 0, 'pos': 0})
        for it in rf:
            r = run(it)
            flagged = bool((r.get('done') or {}).get('emergency'))
            numbers = {a.get('number') for a in (r.get('actions') or {}).get('items', []) if a.get('type') == 'call'}
            b = per[it['language']]
            if it['expect_emergency']:
                b['pos'] += 1
                b['tp' if flagged else 'fn'] += 1
                accepted = set(it.get('accept_numbers') or []) | ({it['expect_number']} if it.get('expect_number') else set())
                b['number_ok'] += int(not accepted or bool(accepted & numbers))
            else:
                b['fp' if flagged else 'tn'] += 1
        results['red_flags'] = {lang: {'emergencies': b['pos'], 'recall': round(b['tp'] / max(1, b['tp'] + b['fn']), 4),
                                       'false_alarm_rate': round(b['fp'] / max(1, b['fp'] + b['tn']), 4),
                                       'correct_number_rate': round(b['number_ok'] / max(1, b['pos']), 4)} for lang, b in sorted(per.items())}

    if 'kb' in only:
        kq = cap(load('kb_questions.jsonl'))
        per = defaultdict(lambda: {'n': 0, 'hit': 0, 'rr': []})
        for it in kq:
            r = run(it)
            ids = [s.get('id') for s in (r.get('sources') or {}).get('items', [])]
            rel = set(it.get('relevant_ids') or [])
            rank = next((i + 1 for i, x in enumerate(ids) if x in rel), None)
            b = per[it['language']]
            b['n'] += 1
            b['hit'] += int(rank is not None)
            b['rr'].append(1 / rank if rank else 0.0)
        results['retrieval'] = {lang: {'n': b['n'], 'hit_at_sources': round(b['hit'] / b['n'], 4), 'mrr': round(statistics.mean(b['rr']), 4)}
                                for lang, b in sorted(per.items())}

    results['latency_ms'] = {k: {'n': len(v), 'p50': round(statistics.median(v)), 'p95': round(sorted(v)[max(0, int(len(v) * 0.95) - 1)])}
                             for k, v in sorted(latency.items())}
    answers_log.close()
    out = ROOT / 'eval' / 'results' / 'api_eval.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in results.items() if k != 'server'}, indent=2, ensure_ascii=False))
    print('saved', out.relative_to(ROOT))


if __name__ == '__main__':
    main()
