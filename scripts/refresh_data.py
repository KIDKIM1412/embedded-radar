#!/usr/bin/env python3
"""Rebuild the whole radar from the GitHub connector.

Requires a WorkBuddy session (CODEBUDDY_MCP_CONFIG env var holds the local
connector-proxy config). Run from anywhere:

    python3 scripts/refresh_data.py

Pipeline: collect (25 repo searches + user verification) -> study (18 READMEs,
trees, releases, commits) -> build_data (scoring + 8-track classification)
-> generate_app_data (data.js). Raw snapshots land in data/.
"""
import os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
STEPS = [
    ('collect', '25 repo searches + account verification'),
    ('verify_users', 'verify thought-leader logins'),
    ('study', 'deep-read 18 flagship repositories'),
    ('build_data', 'relevance scoring + track classification'),
    ('generate_app_data', 'emit data.js'),
]

def main():
    if 'CODEBUDDY_MCP_CONFIG' not in os.environ:
        print('ERROR: CODEBUDDY_MCP_CONFIG is not set.')
        print('This pipeline must run inside a WorkBuddy session with the GitHub connector enabled.')
        return 1
    for name, desc in STEPS:
        path = os.path.join(HERE, name + '.py')
        print(f'\n=== {name}: {desc} ===', flush=True)
        t = time.time()
        r = subprocess.run([sys.executable, path], cwd=HERE)
        if r.returncode != 0:
            print(f'FAILED at {name}', flush=True)
            return r.returncode
        print(f'--- {name} done in {time.time()-t:.1f}s', flush=True)
    print('\nAll done. Open index.html to browse the refreshed radar.')
    return 0

if __name__ == '__main__':
    sys.exit(main())
