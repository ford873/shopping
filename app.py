import os
import json
from flask import Flask, render_template, request, redirect, url_for, jsonify
from escpos.printer import Serial

app = Flask(__name__)

PRINTER_DEV = 'COM4'
ITEMS_FILE  = 'shopping_items.json'


def load_items():
    """Read the shared list from disk."""
    if os.path.exists(ITEMS_FILE):
        with open(ITEMS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []


def save_items(items):
    """Write the shared list to disk."""
    with open(ITEMS_FILE, 'w', encoding='utf-8') as f:
        json.dump(items, f, ensure_ascii=False, indent=2)


@app.route('/', methods=['GET', 'POST'])
def shopping():
    if request.method == 'POST':
        # Split lines, strip whitespace, ignore empty lines
        items = [
            line.strip()
            for line in request.form.get('items', '').splitlines()
            if line.strip()
        ]
        save_items(items)
        # After saving (even if empty), redirect back to GET view
        return redirect(url_for('shopping'))

    # On GET, load the shared list for display
    shared = load_items()
    return render_template('shopping.html',
                           saved_items="\n".join(shared))


@app.route('/autosave', methods=['POST'])
def autosave():
    """
    Receives the items via AJAX and saves without redirecting.
    Returns JSON so the JS timer knows it succeeded.
    """
    raw = request.get_json() or {}
    lines = raw.get('items', '').splitlines()
    items = [line.strip() for line in lines if line.strip()]
    save_items(items)
    return jsonify(status='ok')


@app.route('/print')
def print_list():
    items = load_items()

    # If the list is empty, skip printing
    if not items:
        msg = "Cannot print: your shopping list is empty."
        return render_template('empty.html', message=msg)

    p = None
    try:
        p = Serial(devfile=PRINTER_DEV, baudrate=9600, timeout=1)
        p._raw(b'\x1b\x40')      # init
        p._raw(b'\n')            # warm head
        p._raw(b'\x1d\x21\x11')  # 2×2 size
        p.text(" David's Shopping List\n")
        p.text(" =====================\n")
        for item in items:
            p.text(f"- {item}\n")
        p.cut()
        msg = "Printed successfully"
    except Exception as e:
        msg = f"Failed to print: {e}"
    finally:
        if p:
            try:
                p.close()
            except:
                pass

    return render_template('result.html', message=msg)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
