from flask import Flask, render_template, request, jsonify
import os
import requests
import json
import re
import traceback

# Import local jarvis helpers
try:
    import jarvis as local_jarvis
except Exception:
    local_jarvis = None

app = Flask(__name__, static_folder='static', template_folder='templates')

# OpenRouter API configuration (use env var for safety)
API_KEY = os.environ.get('OPENROUTER_API_KEY', '')
API_URL = 'https://openrouter.ai/api/v1/chat/completions'
HEADERS = {
    'Authorization': f'Bearer {API_KEY}',
    'Content-Type': 'application/json',
    'X-Title': 'Jarvis Web Assistant'
}


def clean_response(text):
    text = re.sub(r'\\n|\n|\r', ' ', text)
    text = re.sub(r'[*_#>\[\]{}|]', '', text)
    text = re.sub(r'\s{2,}', ' ', text)
    return text.strip()


def chat_with_ai(prompt):
    # prefer server-side OpenRouter key; fallback to jarvis.chat_with_ai if available
    if not API_KEY and local_jarvis and hasattr(local_jarvis, 'API_KEY'):
        # let the local jarvis module handle the call
        try:
            return local_jarvis.chat_with_ai(prompt)
        except Exception:
            return "OpenRouter API key not configured. Set the OPENROUTER_API_KEY environment variable."

    if not API_KEY:
        return "OpenRouter API key not configured. Set the OPENROUTER_API_KEY environment variable."

    try:
        data = {
            'model': 'deepseek/deepseek-chat',
            'messages': [
                {'role': 'system', 'content': 'You are Jarvis, an intelligent and polite assistant.'},
                {'role': 'user', 'content': prompt}
            ]
        }
        resp = requests.post(API_URL, headers=HEADERS, data=json.dumps(data), timeout=30)
        if resp.status_code == 200:
            result = resp.json()
            raw = result['choices'][0]['message']['content']
            return clean_response(raw)
        else:
            return f"AI API error: {resp.status_code} {resp.text}"
    except Exception as e:
        return f"Error contacting AI: {e}"


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/chat', methods=['POST'])
def api_chat():
    data = request.get_json() or {}
    message = data.get('message', '').strip()
    if not message:
        return jsonify({'error': 'Missing message'}), 400

    # If local jarvis has a chat implementation, prefer it (it may use local API key)
    try:
        if local_jarvis and hasattr(local_jarvis, 'chat_with_ai'):
            reply = local_jarvis.chat_with_ai(message)
        else:
            reply = chat_with_ai(message)
    except Exception as e:
        traceback.print_exc()
        reply = f"Error: {e}"

    return jsonify({'reply': reply})


@app.route('/api/command', methods=['POST'])
def api_command():
    """Run local commands in jarvis.py: {action: 'open_app'|'open_website'|'tell_time', arg: 'chrome' }"""
    data = request.get_json() or {}
    action = data.get('action')
    arg = data.get('arg', '')
    if not action:
        return jsonify({'error': 'Missing action'}), 400

    if not local_jarvis:
        return jsonify({'error': 'Local jarvis not available on server'}), 500

    try:
        if action == 'open_app':
            local_jarvis.open_app(arg)
            return jsonify({'result': 'ok'})
        elif action == 'open_website':
            res = local_jarvis.open_website(arg)
            return jsonify({'result': res})
        elif action == 'tell_time':
            # return a string instead of speaking
            t = local_jarvis.tell_time()
            # If tell_time prints/speaks, try to return a computed time
            if isinstance(t, str):
                return jsonify({'result': t})
            else:
                return jsonify({'result': 'ok'})
        else:
            return jsonify({'error': 'Unknown action'}), 400
    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/stop', methods=['POST'])
def api_stop():
    """Stop any ongoing local Jarvis activity (TTS/listening) if available."""
    if not local_jarvis:
        return jsonify({'result': 'no-local-jarvis'}), 200

    try:
        if hasattr(local_jarvis, 'Speaker'):
            # If local jarvis exposes a Speaker instance, try to stop it
            try:
                # attempt to call module-level stop if present
                if hasattr(local_jarvis, 'stop'):
                    local_jarvis.stop()
            except Exception:
                pass
        # best-effort: call stop on any exposed function
        if hasattr(local_jarvis, 'stop'):
            try:
                local_jarvis.stop()
            except Exception:
                pass
        return jsonify({'result': 'stopped'}), 200
    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/api/search', methods=['POST'])
def api_search():
    data = request.get_json() or {}
    q = data.get('q', '').strip()
    if not q:
        return jsonify({'error': 'Missing query'}), 400

    # Use Wikipedia REST API to fetch up-to-date summary
    try:
        # First, use the search API to get the best matching page title
        search_url = 'https://en.wikipedia.org/w/api.php'
        params = {
            'action': 'query',
            'list': 'search',
            'srsearch': q,
            'format': 'json',
            'srlimit': 1,
            'utf8': 1
        }
        s = requests.get(search_url, params=params, timeout=8)
        if s.status_code != 200:
            return jsonify({'error': f'Wikipedia search returned {s.status_code}'}), 502
        sjson = s.json()
        results = sjson.get('query', {}).get('search', [])
        if not results:
            return jsonify({'error': 'No Wikipedia page found'}), 404

        title = results[0].get('title')
        # Now fetch the summary for the title
        summary_url = f'https://en.wikipedia.org/api/rest_v1/page/summary/{requests.utils.requote_uri(title)}'
        r = requests.get(summary_url, timeout=10)
        if r.status_code == 200:
            j = r.json()
            extract = j.get('extract') or j.get('description') or ''
            if extract:
                return jsonify({'reply': extract, 'source': 'wikipedia', 'title': title})
            else:
                return jsonify({'error': 'No summary available'}), 404
        else:
            return jsonify({'error': f'Wikipedia returned {r.status_code}'}), 502
    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/health')
def health():
    return 'ok'


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
