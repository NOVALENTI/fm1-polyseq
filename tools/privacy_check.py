#!/usr/bin/env python3
"""Stops personal information from being published by accident.

Looks for phone numbers, home addresses, ID and card numbers, unexpected email addresses, passwords, keys and photo
metadata in every tracked file (PDF, Word and Excel included) and in commit messages. It reports the place and the kind
of problem, never the value, so its output is safe to show in a public log.

    python3 tools/privacy_check.py              check all tracked files and the latest commit message
    python3 tools/privacy_check.py A..B         also check every version of every file in that range of commits
    python3 tools/privacy_check.py --history    check everything that was ever committed

Your own private terms (one per line) can go in ~/.private-terms, or in the PRIVATE_TERMS secret on GitHub.
Don't commit them, not even as hashes: a hashed phone number can be guessed in seconds.
"""
import io, os, pathlib, re, shutil, subprocess, sys, tempfile, zipfile

PUBLIC_EMAILS = {'valentinoherreraofficial@gmail.com', 'noreply@anthropic.com', 'git@github.com', 'noreply@github.com'}
SAFE_DOMAINS = re.compile(r'(^|\.)(example(\.\w+)?|test|invalid|localhost|test\.com|exmaple\.com|local|users\.noreply\.github\.com)$|^(evil|bad|site|host|domain)\.', re.I)
GAP = r'[\s().?\\|-]{1,5}'  # also catches a number written as a search pattern, which is how one slipped through once
PHONE = re.compile(rf'(?<![\w.#/+-])(?P<c>\+?1{GAP})?(?P<p>\()?(?P<a>[2-9]\d\d){GAP}(?P<b>[2-9]\d\d){GAP}(?P<d>\d{{4}})(?![\w]|\.\d)')
BARE = re.compile(r'(?:tel:|phone|mobile|\bcell\b|\bcall\b|\btext me|whatsapp|wa\.me/|sms:|teléfono|celular)[^\d\n]{0,24}\+?1?([2-9]\d\d)([2-9]\d\d)(\d{4})(?!\d)', re.I)
RULES = [
    ('street address', re.compile(r'\b\d{1,5}\s+(?:[NSEW]\.?\s+)?(?:[A-Z][a-z]+\s+){1,3}(?:Street|Avenue|Road|Boulevard|Drive|Lane|Court|Terrace|Parkway|Ave|Blvd|Rd|Ln|Ct)\b\.?(?:,|\s+(?:Apt|Unit|#)|\s*\n?\s*[A-Z][a-z]+,?\s+[A-Z]{2}\b)')),
    ('Social Security number', re.compile(r'(?<![\d-])(?!000|666|9)\d{3}-(?!00)\d{2}-(?!0000)\d{4}(?![\d-])')),
    ('private key', re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----\s*\n[A-Za-z0-9+/=]{20}')),
    ('access key', re.compile(r'\b(?:sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{35}|xox[baprs]-[0-9A-Za-z-]{10,}|rnd_[A-Za-z0-9]{20,}|glpat-[A-Za-z0-9_-]{20}|[rs]k_live_[A-Za-z0-9]{16,})')),
    ('password in an address', re.compile(r'\b(?:postgres|postgresql|mysql|mongodb(?:\+srv)?|redis|amqp)://[^\s:/@]+:[^\s@/]{4,}@(?!localhost|127\.)')),
]
EMAIL = re.compile(r'(?<![\w.+%/:-])([\w.+-]{1,64}@((?:[\w-]+\.)+[a-z]{2,24}))(?![\w@])', re.I)
CARD = re.compile(r'(?<![\d.-])(?:\d{4}[ -]){3}\d{4}(?![\d.-])')
SKIP = re.compile(r'\.(woff2?|ttf|otf|mp3|wav|bin|ico|gif|zip|gz|elf|o|a)$', re.I)


def luhn(s):
    n = [int(c) for c in s if c.isdigit()][::-1]
    return sum(n[::2]) + sum(sum(divmod(2 * d, 10)) for d in n[1::2]) and (sum(n[::2]) + sum(sum(divmod(2 * d, 10)) for d in n[1::2])) % 10 == 0


def terms():
    f = pathlib.Path.home() / '.private-terms'
    raw = os.environ.get('PRIVATE_TERMS', '') + '\n' + (f.read_text() if f.exists() else '')
    out = []
    for t in (x.strip() for x in raw.splitlines()):
        digits = re.sub(r'\D', '', t)
        if len(digits) >= 7 and len(digits) >= len(re.sub(r'\W', '', t)) - 1:
            digits = digits[-10:]
            out.append(re.compile(r'[^0-9A-Za-z\n]{0,6}'.join(digits)))
            if len(digits) == 10: out.append(re.compile(r'[^0-9A-Za-z\n]{0,6}'.join(digits[3:])))
        elif len(t) >= 4:
            out.append(re.compile(re.escape(t), re.I))
    return out


def fictional(area, exchange, line):  # 555-0100 to 555-0199 are reserved for examples
    return exchange == '555' and line.startswith('01')


def problems(text, private):
    """Yields (line number, kind)."""
    at = lambda m: text.count('\n', 0, m.start()) + 1
    for m in PHONE.finditer(text):
        g = m.group(0)
        plain = re.fullmatch(r'[\d\s]+', g)  # "200 300 4000" is more likely to be a list of numbers than a phone
        if not plain and not fictional(m['a'], m['b'], m['d']): yield at(m), 'phone number'
    for m in BARE.finditer(text):
        if not fictional(*m.groups()): yield at(m), 'phone number'
    for kind, r in RULES:
        for m in r.finditer(text): yield at(m), kind
    for m in CARD.finditer(text):
        if luhn(m.group(0)) and not re.match(r'(4242|4111|5555|4000)', m.group(0)): yield at(m), 'card number'
    for m in EMAIL.finditer(text.split('\0')[0]):
        if m.group(1).lower() not in PUBLIC_EMAILS and not SAFE_DOMAINS.search(m.group(2)): yield at(m), 'email address that isn’t on the public list'
    for r in private:
        for m in r.finditer(text): yield at(m), 'one of your private terms'


def readable(name, data):
    """Turns a file into text. Office files are unpacked, PDFs are converted."""
    if data[:4] == b'PK\3\4':
        try:
            z = zipfile.ZipFile(io.BytesIO(data))
            raw = [z.read(n).decode('utf8', 'ignore') for n in z.namelist() if n.endswith(('.xml', '.rels', '.txt')) and z.getinfo(n).file_size < 2e7]
            return '\n'.join(re.sub(r'<[^>]+>', ' ', x) for x in raw) + '\0' + '\n'.join(re.sub(r'<[^>]+>', '', x) for x in raw)  # joined as well, because Word can split a number into pieces
        except Exception: return ''
    if data[:4] == b'%PDF':
        if not shutil.which('pdftotext'): return None
        with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
            f.write(data); f.flush()
            return ''.join(subprocess.run([*c, f.name, *e], capture_output=True).stdout.decode('utf8', 'ignore') for c, e in ((['pdftotext', '-layout'], ['-']), (['pdfinfo'], [])))
    if SKIP.search(name) or b'\0' in data[:4000]: return ''
    return data.decode('utf8', 'ignore')


def git(*a): return subprocess.run(['git', *a], capture_output=True, check=True).stdout


def self_test():
    """Invented values, put together here so that this file passes its own check."""
    a, b, d = '212', '86' + '7', '53' + '09'
    bad = [f'({a}) {b}-{d}', f'{a}-{b}-{d}', f'+1 {a} {b} {d}', f'{a}.{b}.{d}', f'/x|{a}.?{b}|{d}/', f'tel:+1{a}{b}{d}', f'phone: {a}{b}{d}', '-'.join(['123', '45', '6789']), 'someone' + '@' + 'gmail.com', '12 Maple ' + 'Street, Cranston', 'ghp' + '_' + 'a1' * 20, ' '.join(['4539', '1488', '0343', '6467'])]
    good = ['+1 401 555 0100', 'M200 300 4000 12', '216.239.32.21', '2026-12-22', 'you@example.com', 'x/actions@v4', '1,250.00', '4242 4242 4242 4242']
    missed = [i for i, x in enumerate(bad) if not list(problems(x, []))]; false = [x for x in good if list(problems(x, []))]
    print(f'Self-test: {len(bad) - len(missed)} of {len(bad)} planted problems caught, {len(false)} false alarms.'); return 1 if missed or false else 0


def main():
    if sys.argv[1:] == ['--self-test']: return self_test()
    private, found, unread, seen = terms(), [], [], 0
    def look(where, name, data):
        nonlocal seen; seen += 1
        if data[:3] == b'\xff\xd8\xff' and b'Exif\0\0' in data[:4000]: found.append((where, 0, 'photo metadata, which can include a location'))
        t = readable(name, data)
        if t is None: unread.append(where)
        elif t: found.extend((where, n, k) for n, k in problems(t, private))
    for n in git('ls-files', '-z').decode().split('\0'):
        if n and os.path.isfile(n): look(n, n, pathlib.Path(n).read_bytes())
    arg = sys.argv[1] if len(sys.argv) > 1 else '-1'
    span = ['--all'] if arg == '--history' else arg.split() if arg != '-1' else ['-1']
    for part in git('log', *span, '--format=%h%x1f%B%x1f%ae %ce%x1e').decode('utf8', 'ignore').split('\x1e'):
        if '\x1f' in part:
            h, body, who = part.strip('\n').split('\x1f'); look(f'commit {h}, message', 'm.txt', body.encode()); look(f'commit {h}, author', 'm.txt', who.encode())
    if arg != '-1':
        done = set()
        for line in git('log', *span, '-m', '--raw', '--no-abbrev', '--no-renames', '--format=@%h', '--diff-filter=AM').decode('utf8', 'ignore').splitlines():
            if line.startswith('@'): c = line[1:]
            elif line.startswith(':'):
                blob, name = line.split()[3], line.split('\t', 1)[1]
                if blob not in done: done.add(blob); look(f'{name} in commit {c}', name, git('cat-file', 'blob', blob))
    for where, n, kind in sorted(set(found)): print(f'{where}{f", line {n}" if n else ""}: {kind}')
    if unread: print(f'Not read, because pdftotext is missing: {len(unread)} PDF files. Install poppler to check them.')
    print(f'{seen} items checked, {len(set(found))} problems.' + ('' if private else ' No private terms list was found, so only general patterns were used.'))
    return 1 if found or (unread and os.environ.get('CI')) else 0


if __name__ == '__main__': sys.exit(main())
