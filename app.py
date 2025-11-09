import os
import json
from datetime import datetime, timezone
from flask import Flask, request, jsonify, render_template, abort
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Base, Subscription, init_db
from pywebpush import webpush, WebPushException
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.environ.get('DATABASE_URL', 'sqlite:///./push.db')
VAPID_PUBLIC_KEY = os.environ.get('VAPID_PUBLIC_KEY')
VAPID_PRIVATE_KEY = os.environ.get('VAPID_PRIVATE_KEY')
VAPID_CLAIM_SUB = os.environ.get('VAPID_CLAIM_SUB', 'mailto:admin@example.com')
ADMIN_TOKEN = os.environ.get('ADMIN_TOKEN', 'changeme')

if not VAPID_PUBLIC_KEY or not VAPID_PRIVATE_KEY:
    print('Warning: VAPID keys not set in environment. Set VAPID_PUBLIC_KEY and VAPID_PRIVATE_KEY in .env')

app = Flask(__name__)

# Setup DB session
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)
init_db(engine)

# Helpers
def get_session():
    return SessionLocal()

def require_admin_token(req):
    token = req.headers.get('X-Admin-Token')
    return token == ADMIN_TOKEN

@app.route('/')
def index():
    return render_template('index.html', vapid_public_key=VAPID_PUBLIC_KEY)

@app.route('/admin')
def admin():
    return render_template('admin.html')

@app.route('/debug')
def debug():
    return render_template('debug.html', vapid_public_key=VAPID_PUBLIC_KEY)

@app.route('/api/v1/subscriptions', methods=['POST'])
def add_subscription():
    payload = request.get_json(force=True)
    if not payload or 'endpoint' not in payload or 'keys' not in payload:
        return jsonify({'error': 'invalid payload'}), 400

    endpoint = payload['endpoint']
    keys = payload['keys']
    user_agent = payload.get('user_agent')
    tags = payload.get('tags', [])

    session = get_session()
    sub = session.query(Subscription).filter_by(endpoint=endpoint).first()
    if sub:
        sub.p256dh = keys.get('p256dh')
        sub.auth = keys.get('auth')
        sub.user_agent = user_agent
        sub.tags = json.dumps(tags)
        sub.is_active = True
    else:
        sub = Subscription(
            endpoint=endpoint,
            p256dh=keys.get('p256dh'),
            auth=keys.get('auth'),
            user_agent=user_agent,
            tags=json.dumps(tags),
            is_active=True
        )
        session.add(sub)
    session.commit()
    session.close()
    return jsonify({'status': 'ok'})

@app.route('/api/v1/subscriptions', methods=['DELETE'])
def delete_subscription():
    payload = request.get_json(silent=True)
    endpoint = None
    if payload and 'endpoint' in payload:
        endpoint = payload['endpoint']
    else:
        endpoint = request.args.get('endpoint')

    if not endpoint:
        return jsonify({'error': 'endpoint required'}), 400

    session = get_session()
    sub = session.query(Subscription).filter_by(endpoint=endpoint).first()
    if sub:
        session.delete(sub)
        session.commit()
        session.close()
        return jsonify({'status': 'deleted'})
    session.close()
    return jsonify({'status': 'not_found'}), 404

@app.route('/api/v1/list_subscribers', methods=['GET'])
def list_subscribers():
    # Admin token protected
    if not require_admin_token(request):
        return jsonify({'error': 'unauthorized'}), 401
    session = get_session()
    rows = session.query(Subscription).order_by(Subscription.created_at.desc()).all()
    result = []
    for r in rows:
        result.append({
            'id': r.id,
            'endpoint': r.endpoint,
            'is_active': bool(r.is_active),
            'created_at': r.created_at,
            'last_ok_at': r.last_ok_at,
            'user_agent': r.user_agent,
            'tags': json.loads(r.tags) if r.tags else []
        })
    session.close()
    return jsonify(result)

@app.route('/api/v1/send_all', methods=['POST'])
def send_all():
    if not require_admin_token(request):
        return jsonify({'error': 'unauthorized'}), 401

    payload = request.get_json(force=True)
    title = payload.get('title')
    body = payload.get('body')
    url = payload.get('url', '/')
    tag = payload.get('tag')
    ttl = int(payload.get('ttl', 3600))

    if not title or not body:
        return jsonify({'error': 'title and body required'}), 400

    session = get_session()
    subs = session.query(Subscription).filter_by(is_active=True).all()

    sent = 0
    failed = 0
    deactivated = 0

    for s in subs:
        subscription_info = {
            'endpoint': s.endpoint,
            'keys': {
                'p256dh': s.p256dh,
                'auth': s.auth
            }
        }
        data = json.dumps({'title': title, 'body': body, 'url': url, 'tag': tag})
        try:
            webpush(
                subscription_info=subscription_info,
                data=data,
                vapid_private_key=VAPID_PRIVATE_KEY,
                vapid_claims={'sub': VAPID_CLAIM_SUB},
                ttl=ttl
            )
            s.last_ok_at = datetime.now(timezone.utc).isoformat()
            session.add(s)
            session.commit()
            sent += 1
        except WebPushException as ex:
            failed += 1
            # Try to detect unsubscribed endpoints
            status_code = None
            try:
                status_code = ex.response.status_code
            except Exception:
                status_code = None
            if status_code in (404, 410):
                s.is_active = False
                session.add(s)
                session.commit()
                deactivated += 1
            else:
                # Log error (print for now)
                print('WebPush failed for', s.endpoint, ex)

    session.close()
    return jsonify({'sent': sent, 'failed': failed, 'deactivated': deactivated})

if __name__ == '__main__':
    app.run(debug=True)
