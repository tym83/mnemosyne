#!/usr/bin/env python3
"""A stand-in for a language model with an OpenAI-compatible API.

    API_KEY=<the key it expects> model.py <port> [directory with the plans of the schools]

It answers each JSON schema with the least that Mnemosyne accepts, so that a test needs no model and no real
key: a composer takes the school tintinnabuli and is content with the first draft. GET /calls tells what was
asked: the schema, whether the key was right, and the size of the prompt.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import sys

CALLS = []
PLANS = Path(sys.argv[2]) if len(sys.argv) > 2 else None
TEXT = ('The sea remembers everyone who left. In the morning the shop opens, somebody sweeps the step, and the light '
        'lies on the floor as it lay when there were three of us. Nobody has moved the chair by the window. ')
WORDS = {'verdict': 'accept', 'school': 'tintinnabuli', 'form': 'school', 'kind': 'school', 'principle': 'triad',
         'transformation': '', 'notagen_prompt': '', 'language': 'en'}


def fill(schema, root, name=''):
    schema = root['$defs'][schema['$ref'].rsplit('/', 1)[1]] if '$ref' in schema else schema
    if 'anyOf' in schema:
        return fill(schema['anyOf'][0], root, name)
    if 'const' in schema:
        return schema['const']
    if 'enum' in schema:
        return WORDS[name] if WORDS.get(name) in schema['enum'] else schema['enum'][0]
    kind = schema.get('type')
    if kind == 'object':
        return {k: fill(v, root, k) for k, v in schema.get('properties', {}).items()}
    if kind == 'array':
        return [fill(schema['items'], root, name) for _ in range(schema.get('minItems', 0))]
    if kind in ('number', 'integer'):
        low, high = schema.get('minimum', 0), schema.get('maximum', 1)
        return (low + high) // 2 if kind == 'integer' else low + (high - low) * .7
    if kind == 'boolean':
        return False
    if name == 'plan_json' and PLANS:
        return (PLANS/'tintinnabuli.json').read_text()
    if name in ('sources',):
        return ['tintinnabuli']
    return WORDS.get(name, TEXT)


class Model(BaseHTTPRequestHandler):
    def send(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self.send(200, CALLS)

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        right = self.headers.get('Authorization') == 'Bearer ' + os.environ['API_KEY']
        schema = body.get('response_format', {}).get('json_schema', {}).get('schema', {})
        prompt = sum(len(p.get('text', '')) for m in body['messages']
                     for p in (m['content'] if isinstance(m['content'], list) else [{'text': m['content']}]))
        images = sum(p.get('type') == 'image_url' for m in body['messages'] if isinstance(m['content'], list) for p in m['content'])
        CALLS.append({'schema': schema.get('title'), 'key': right, 'characters': prompt, 'images': images,
                      'max_tokens': body.get('max_tokens')})
        if not right:
            return self.send(401, {})
        answer = json.dumps(fill(schema, schema))
        self.send(200, {'choices': [{'message': {'content': answer}, 'finish_reason': 'stop'}],
                        'usage': {'prompt_tokens': prompt // 4, 'completion_tokens': len(answer) // 4}})

    def log_message(self, *_):
        pass


if __name__ == '__main__':
    ThreadingHTTPServer(('0.0.0.0', int(sys.argv[1])), Model).serve_forever()
