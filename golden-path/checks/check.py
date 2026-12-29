"""Checks every app file a pull request changes, with the same code the app will run.

    python3 golden-path/checks/check.py                 # every app
    python3 golden-path/checks/check.py --base origin/main   # what a pull request changes, and what it would do
"""
import argparse
import importlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent.parent
REPO = HERE.parent
CHARTS = os.getenv('CHARTS', 'https://jfaett.github.io/openshift-ai-quick-start-packs/charts')
PLACES = ('development', 'production')
FIELDS = {'pack', 'version', 'owner', 'title', 'voice', 'rules', 'expect'}
WORDS = dict(approve='approved', decline='declined', person='person')
KINDS = {'ServiceAccount', 'ConfigMap', 'Service', 'Route', 'Deployment', 'ServingRuntime', 'InferenceService'}
INSIDE = 'image-registry.openshift-image-registry.svc:5000/openshift/'


def chart(pack, version):
    """The packaged chart: from this repository when it is here, otherwise from where it is published."""
    name = f'{pack}-{version}.tgz'
    near = REPO / 'charts' / name
    if near.exists():
        return near.read_bytes()
    with urllib.request.urlopen(f'{CHARTS}/{name}', timeout=30) as answer:
        return answer.read()


def running(raw):
    """The app's own code, taken out of the chart, so the check decides exactly as the app will."""
    with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
        body = next(tar.extractfile(m).read().decode() for m in tar if m.name.endswith('/app.yaml') and '/templates/' not in m.name)
    code = next(p['data'] for p in yaml.safe_load_all(body) if p['kind'] == 'ConfigMap' and p['metadata']['name'].endswith('-code'))
    space = tempfile.mkdtemp()
    for name, text in code.items():
        (Path(space) / name).write_text(text)
    for name in ('app', 'manifest', 'hands'):
        sys.modules.pop(name, None)
    sys.path.insert(0, space)
    try:
        return importlib.import_module('app')
    finally:
        sys.path.remove(space)


def answers(code, file):
    """What the rules in this file say to each request in its "expect" list."""
    rules = {r['title']: r for r in code.split(file['rules'])}

    def answer(row):
        got = re.fullmatch(r'\$?(\d+(?:\.\d+)?)\s*(%|[A-Za-z]*)', str(row['number']).strip())
        if not got:
            raise ValueError(f'"{row["number"]}" is not a number and a unit, such as "9 days"')
        unit = 'dollars' if str(row['number']).strip().startswith('$') else code.manifest.unit_of(got[2])
        return WORDS[code.decide(rules.get(row['rule']), float(got[1]), unit, bool(row.get('approved')))[0]]
    return answer


def policy(parts):
    """What no app may do, whatever its pack says."""
    wrong = []
    for part in parts:
        kind, name = part['kind'], part['metadata']['name']
        if kind not in KINDS:
            wrong.append(f'{kind} {name} is not allowed. An app that follows Git gets no Secrets, roles or cluster-wide objects')
        spec = part.get('spec', {})
        pod = spec.get('template', {}).get('spec') or spec.get('predictor') or (spec if kind == 'ServingRuntime' else {})
        for box in pod.get('containers', []) + pod.get('initContainers', []):
            if '@sha256:' not in box['image'] and not box['image'].startswith(INSIDE):
                wrong.append(f'{kind} {name} uses {box["image"]}, which can change. Pin it to a digest')
            safe = box.get('securityContext', {})
            if safe.get('allowPrivilegeEscalation') is not False or not safe.get('runAsNonRoot'):
                wrong.append(f'{kind} {name} could run with more rights than it needs')
            if 'requests' not in box.get('resources', {}) or 'limits' not in box.get('resources', {}):
                wrong.append(f'{kind} {name} does not say how much CPU and memory it needs')
        if kind == 'Route' and 'tls' not in spec:
            wrong.append(f'Route {name} is not encrypted')
    return wrong


def rendered(raw, text, pack):
    with tempfile.TemporaryDirectory() as space:
        package, values = Path(space) / 'chart.tgz', Path(space) / 'app.yaml'
        package.write_bytes(raw)
        values.write_text(text)
        done = subprocess.run(['helm', 'template', pack, package, '-f', values, '--set', 'buttons=false'], capture_output=True, text=True)
    if done.returncode:
        raise ValueError('Helm could not build it: ' + done.stderr.strip()[-300:])
    return [p for p in yaml.safe_load_all(done.stdout) if p]


def review(path, text, dev=None):
    """Everything wrong with one app file, in words its author can act on."""
    try:
        file = yaml.safe_load(text)
    except yaml.YAMLError as error:
        return ['This is not valid YAML: ' + str(error).replace('\n', ' ')], None, None
    if not isinstance(file, dict) or not FIELDS >= set(file) or not FIELDS - {'voice'} <= set(file):
        return [f'The file needs exactly these fields: {", ".join(sorted(FIELDS))}'], None, None
    wrong = []
    if not re.fullmatch(r'[a-z][a-z0-9-]{1,38}[a-z0-9]', path.stem):
        wrong.append('Name the file with lowercase letters, digits and dashes, such as leave-requests.yaml')
    if not re.fullmatch(r'[a-z][a-z0-9-]*', str(file['pack'])) or not re.fullmatch(r'\d+\.\d+\.\d+', str(file['version'])):
        return wrong + ['Name one pack and one exact version, such as 1.2.0'], None, None
    if file['owner'] in ('', None, 'your-team'):
        wrong.append('Say which team owns this app, in "owner"')
    try:
        raw = chart(file['pack'], file['version'])
    except OSError as error:
        return wrong + [f'{file["pack"]} {file["version"]} is not published ({error})'], None, None
    code = running(raw)
    rows = code.split(str(file['rules']))
    wrong += [f'"{line}" cannot be enforced. Write it like "Limit: at most 5 days"' for line in code.manifest.misread(str(file['rules']))]
    if not rows or not all(r['named'] for r in rows):
        wrong.append('Give every rule its own heading, starting with #')
    limited = {r['title'] for r in rows if r['limit']}
    try:
        answer = answers(code, file)
        for row in file['expect'] or []:
            got = answer(row)
            if row['rule'] not in limited:
                wrong.append(f'"expect" names a rule with no limit: {row["rule"]}')
            elif got != row['answer']:
                wrong.append(f'{row["rule"]}, {row["number"]}: expected {row["answer"]}, and these rules say {got}. '
                             'If that is what you want, change "expect" too, so the reviewer sees it')
    except (KeyError, TypeError, ValueError) as error:
        return wrong + [f'"expect" needs a rule, a number and an answer in each row. {error}'], None, None
    if untested := sorted(limited - {row['rule'] for row in file['expect'] or []}):
        wrong.append('No row in "expect" tests this rule: ' + ', '.join(untested))
    try:
        wrong += policy(rendered(raw, text, file['pack']))
    except ValueError as error:
        wrong.append(str(error))
    if dev is not None and text != dev:
        wrong.append('Production takes exactly what development is running. Merge the change to development first, then copy the file')
    return wrong, code, file


def git(*args):
    done = subprocess.run(['git', *args], cwd=REPO, capture_output=True, text=True)
    return done.stdout if done.returncode == 0 else None


def effect(old, new):
    """What people would notice: every tested request whose answer changes."""
    (code_a, a), (code_b, b) = old, new
    before, after, rows = answers(code_a, a), answers(code_b, b), []
    for row in (a['expect'] or []) + (b['expect'] or []):
        was, now = before(row), after(row)
        line = f'| {row["rule"]} | {row["number"]} | {was} | **{now}** |'
        if was != now and line not in rows:
            rows.append(line)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--base', help='compare with this branch and check only what changed')
    base = parser.parse_args().base
    if not shutil.which('helm'):
        sys.exit('This check needs Helm.')
    paths = sorted(p for place in PLACES for p in (HERE / place).glob('*.y*ml'))
    gone = []
    if base:
        fork = (git('merge-base', base, 'HEAD') or sys.exit(f'Cannot compare with {base}.')).strip()
        changed = {REPO / line for line in git('diff', '--name-only', fork, '--', 'golden-path').splitlines()}
        machinery = any(p.parent.name == 'checks' for p in changed)
        gone = [p for p in changed if p.parent.name in PLACES and p.suffix in ('.yaml', '.yml') and not p.exists()]
        paths = [p for p in paths if p in changed or machinery]
    out, bad = [], False
    for path in paths:
        name, text = f'{path.stem} in {path.parent.name}', path.read_text()
        if path.suffix != '.yaml':
            wrong, code, file = ['End the file name in .yaml'], None, None
        else:
            dev = None
            if path.parent.name == 'production':
                seen = f'golden-path/development/{path.name}'
                dev = (git('show', f'{fork}:{seen}') if base else (REPO / seen).read_text() if (REPO / seen).exists() else None) or ''
            wrong, code, file = review(path, text, dev)
        bad |= bool(wrong)
        out.append(f'## {name}: ' + ('needs a fix' if wrong else 'ready to merge') + '\n')
        out += [f'- {w}' for w in wrong]
        old = git('show', f'{fork}:{path.relative_to(REPO)}') if base else None
        if file and old:
            _, code_a, a = review(path, old)
            rows = effect((code_a, a), (code, file)) if a else []
            out += ['\n**What people would notice**\n', '| Rule | Request | Now | After this change |', '| --- | --- | --- | --- |', *rows] if rows \
                else ['\nNo tested answer changes.']
        elif file:
            out.append(f'\nA new app, from {file["pack"]} {file["version"]}, owned by {file["owner"]}. '
                       f'{len(file["expect"] or [])} expected answers checked.')
        out.append('')
    out += [f'## {p.stem} in {p.parent.name}: removed\n\nMerging this removes the app from OpenShift.\n' for p in gone]
    report = '\n'.join(out) or 'No app changed.\n'
    print(report)
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as summary:
            summary.write(report + '\n')
    sys.exit(bad)


if __name__ == '__main__':
    main()
