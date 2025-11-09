# Web Push Notification System

A complete web push notification system built with Flask, SQLite, and Service Workers.

## Features

✅ **User Subscription**: One-click browser notification subscription  
✅ **Admin Dashboard**: Manage subscribers and send broadcasts  
✅ **VAPID Authentication**: Secure push delivery  
✅ **Auto Cleanup**: Automatically disable dead subscriptions (404/410)  
✅ **SQLite Database**: Lightweight and portable  
✅ **Bootstrap UI**: Responsive design  
✅ **Service Worker**: Handles push events and notification clicks

---

## Quick Start (Development)

### 1. Install Dependencies

```powershell
# Windows PowerShell
python -m pip install -r requirements.txt
```

### 2. Configure Environment

The `.env` file is already created with VAPID keys. You can use it as-is for development or generate new keys:

**Option A: Use existing keys** (already in `.env`)
```
VAPID_PUBLIC_KEY=BDuhZ6TkaJagsUeHYw5IVfhI5HqABq_N1JW4LL5mOBAu3wOHscD7Itp_iX7gh8u-ZhpjIzlRUoa2RNzNPey1NS0
VAPID_PRIVATE_KEY=wSh379RDjwGakw1CXXt1v0tbXT42DXmNPQ0ju2izUJI
ADMIN_TOKEN=changeme
```

**Option B: Generate new VAPID keys**
```powershell
pip install py-vapid
vapid --gen
```

Then update `.env` with your new keys.

### 3. Run the Development Server

```powershell
python app.py
```

The app will start on `http://127.0.0.1:5000/`

### 4. Test Locally

**Important**: Web Push requires HTTPS in production. For local testing:

**Option 1: Use ngrok (Recommended)**
```powershell
# Download ngrok from ngrok.com
ngrok http 5000
# Use the HTTPS URL provided
```

**Option 2: Chrome Insecure Origins Flag**
```
chrome://flags/#unsafely-treat-insecure-origin-as-secure
# Add: http://127.0.0.1:5000
```

**Option 3: Self-signed SSL Certificate**
```powershell
pip install pyopenssl
python app.py  # Update app.py to use ssl_context='adhoc'
```

---

## Usage

### User Flow

1. Visit the homepage (`/`)
2. Click **"Enable Notifications"**
3. Allow browser notification permission
4. Subscription is saved to database

### Admin Flow

1. Visit `/admin`
2. Enter your **Admin Token** (from `.env`) and click "Save token"
3. View all subscribers in the dashboard
4. Fill in notification details:
   - **Title** (required)
   - **Body** (required)
   - **URL** (optional, defaults to `/`)
   - **Tag** (optional)
5. Click **"Send to all"**
6. View results (sent, failed, deactivated)

---

## Project Structure

```
push/
├── app.py                  # Flask application with all routes
├── models.py               # SQLAlchemy database models
├── requirements.txt        # Python dependencies
├── .env                    # Environment configuration (VAPID keys, tokens)
├── .env.example            # Template for environment variables
├── README.md               # This file
├── DEPLOYMENT.md           # Production deployment guide
├── push.db                 # SQLite database (created on first run)
├── templates/
│   ├── index.html          # Public subscription page
│   └── admin.html          # Admin dashboard
└── static/
    ├── main.js             # Client-side subscription logic
    ├── admin.js            # Admin dashboard logic
    └── sw.js               # Service Worker (handles push events)
```

---

## API Documentation

### Public Endpoints

#### Add Subscription
```http
POST /api/v1/subscriptions
Content-Type: application/json

{
  "endpoint": "https://fcm.googleapis.com/...",
  "keys": {
    "p256dh": "...",
    "auth": "..."
  },
  "user_agent": "Mozilla/5.0...",
  "tags": []
}
```

#### Delete Subscription
```http
DELETE /api/v1/subscriptions?endpoint=https://...
```

### Admin Endpoints (Require `X-Admin-Token` Header)

#### List Subscribers
```http
GET /api/v1/list_subscribers
X-Admin-Token: your-admin-token
```

#### Send to All
```http
POST /api/v1/send_all
X-Admin-Token: your-admin-token
Content-Type: application/json

{
  "title": "Hello!",
  "body": "This is a test notification",
  "url": "/",
  "tag": "test",
  "ttl": 3600
}
```

**Response:**
```json
{
  "sent": 45,
  "failed": 2,
  "deactivated": 2
}
```

---

## Database Schema

```sql
CREATE TABLE subscriptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    endpoint TEXT UNIQUE NOT NULL,
    p256dh TEXT NOT NULL,
    auth TEXT NOT NULL,
    user_agent TEXT,
    tags TEXT,  -- JSON array
    is_active BOOLEAN DEFAULT 1,
    created_at TEXT,
    last_ok_at TEXT
);
```

---

## Configuration

All configuration is in `.env`:

| Variable | Description | Example |
|----------|-------------|---------|
| `DATABASE_URL` | SQLite database path | `sqlite:///./push.db` |
| `VAPID_PUBLIC_KEY` | VAPID public key (base64) | `BDuhZ6Tka...` |
| `VAPID_PRIVATE_KEY` | VAPID private key (base64) | `wSh379RDj...` |
| `VAPID_CLAIM_SUB` | Email for VAPID claims | `mailto:admin@example.com` |
| `ADMIN_TOKEN` | Token for admin API access | `changeme` |

---

## Production Deployment

For production deployment with **Nginx + Gunicorn + SSL**, see [DEPLOYMENT.md](DEPLOYMENT.md).

Quick summary:
```bash
# Install Gunicorn
pip install gunicorn

# Run with Gunicorn
gunicorn -w 3 -b 127.0.0.1:8000 app:app

# Setup Nginx reverse proxy with SSL
# See DEPLOYMENT.md for complete instructions
```

---

## Security Notes

⚠️ **HTTPS Required**: Web Push API requires HTTPS in production  
🔒 **Admin Token**: Change `ADMIN_TOKEN` in `.env` to a strong random value  
🔑 **VAPID Private Key**: Keep your private key secret and server-side only  
🛡️ **Admin Access**: Consider IP whitelisting or HTTP Basic Auth for `/admin`  
📊 **Database**: SQLite is suitable for < 50k subscribers; use PostgreSQL for larger scale

---

## Troubleshooting

### Push notifications not working
- ✅ Verify HTTPS is enabled (required for production)
- ✅ Check VAPID keys are correctly set in `.env`
- ✅ Open browser DevTools > Console for errors
- ✅ Check Service Worker registration in DevTools > Application

### "Import pywebpush could not be resolved"
```powershell
pip install pywebpush
```

### Database locked errors
- Enable WAL mode (see DEPLOYMENT.md)
- Reduce number of concurrent requests
- Consider PostgreSQL for high traffic

### Service Worker not registering
- Must be served over HTTPS (or localhost)
- Verify `/static/sw.js` is accessible
- Clear browser cache and unregister old service workers

---

## Testing

### Manual Testing Checklist

1. ✅ Visit `/` and click "Enable Notifications"
2. ✅ Check browser shows notification permission prompt
3. ✅ Verify subscription saved: `sqlite3 push.db "SELECT * FROM subscriptions;"`
4. ✅ Visit `/admin` and enter admin token
5. ✅ View subscriber list
6. ✅ Send test notification
7. ✅ Verify notification appears in browser
8. ✅ Click notification and verify it opens correct URL

### Browser Compatibility

| Browser | Support |
|---------|---------|
| Chrome 42+ | ✅ Full support |
| Firefox 44+ | ✅ Full support |
| Edge 17+ | ✅ Full support |
| Safari 16+ | ✅ Full support |
| Opera 29+ | ✅ Full support |

---

## License

This project is open source and available under the MIT License.

---

## Support

For deployment help, see [DEPLOYMENT.md](DEPLOYMENT.md).  
For bugs or feature requests, create an issue in the repository.
