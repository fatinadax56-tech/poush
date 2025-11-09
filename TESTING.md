# Testing Guide

## Local Testing Steps

### Prerequisites
- Flask server running on `http://127.0.0.1:5000`
- Modern browser (Chrome, Firefox, Edge, or Safari)

---

## Test 1: Start the Server

```powershell
# From the project directory
python app.py
```

**Expected output:**
```
 * Serving Flask app 'app'
 * Debug mode: on
 * Running on http://127.0.0.1:5000
```

✅ Server is running

---

## Test 2: Subscribe to Notifications

### Using Chrome (Recommended for Testing)

1. **Enable localhost for push testing:**
   - Go to `chrome://flags/#unsafely-treat-insecure-origin-as-secure`
   - Add: `http://127.0.0.1:5000`
   - Relaunch Chrome

2. **Visit the homepage:**
   - Navigate to `http://127.0.0.1:5000/`
   - You should see a page with "Enable Notifications" button

3. **Subscribe:**
   - Click **"Enable Notifications"**
   - Browser will prompt for notification permission
   - Click **"Allow"**
   - Success message should appear: "Subscribed successfully"

4. **Verify in database:**
```powershell
# Install sqlite3 if needed
# Check subscription was saved
python -c "import sqlite3; conn = sqlite3.connect('push.db'); print(conn.execute('SELECT id, endpoint, is_active FROM subscriptions').fetchall())"
```

**Expected output:**
```
[(1, 'https://fcm.googleapis.com/fcm/send/...', 1)]
```

✅ Subscription saved to database

---

## Test 3: View Admin Dashboard

1. **Visit admin page:**
   - Navigate to `http://127.0.0.1:5000/admin`

2. **Enter admin token:**
   - Token field should be visible
   - Enter: `changeme` (default token from .env)
   - Click **"Save token"**

3. **View subscribers:**
   - Subscriber list should show your subscription
   - Should display: ID, Active status, Created date, User agent

✅ Admin dashboard working

---

## Test 4: Send Test Notification

1. **On admin page, fill notification form:**
   - **Title:** "Test Notification"
   - **Body:** "This is a test from your Push system!"
   - **URL:** `/` (or leave empty)
   - **Tag:** (leave empty or use "test")

2. **Send notification:**
   - Click **"Send to all"** button
   - Wait a few seconds

3. **Check results:**
   - Should show JSON response: `{"sent": 1, "failed": 0, "deactivated": 0}`

4. **Verify notification received:**
   - Check browser for notification popup
   - Notification should show:
     - Title: "Test Notification"
     - Body: "This is a test from your Push system!"

5. **Click notification:**
   - Should open/focus the app homepage

✅ Push notification delivered and working

---

## Test 5: Service Worker Verification

### Chrome DevTools

1. **Open DevTools** (F12)
2. Go to **Application** tab
3. Click **Service Workers** in left sidebar

**Verify:**
- ✅ Service worker registered: `http://127.0.0.1:5000/static/sw.js`
- ✅ Status: Activated and running

**Check Push Subscription:**
1. In Application tab, click **Push Messaging**
2. Should show subscription details

✅ Service Worker registered correctly

---

## Test 6: Unsubscribe Test

1. **Block notifications in browser:**
   - Chrome: Click lock icon in address bar
   - Select "Notifications" → "Block"
   - Reload page

2. **Send another notification from admin:**
   - Fill notification form
   - Click "Send to all"

3. **Check results:**
   - Response should show: `{"sent": 0, "failed": 1, "deactivated": 1}`

4. **Verify in database:**
```powershell
python -c "import sqlite3; conn = sqlite3.connect('push.db'); print(conn.execute('SELECT id, is_active FROM subscriptions').fetchall())"
```

**Expected:**
```
[(1, 0)]  # is_active should be 0 (False)
```

✅ Auto-deactivation of dead subscriptions working

---

## Test 7: API Endpoint Tests

### Test subscription API directly

```powershell
# Add subscription via API
curl -X POST http://127.0.0.1:5000/api/v1/subscriptions `
  -H "Content-Type: application/json" `
  -d '{\"endpoint\":\"https://test.com/push/123\",\"keys\":{\"p256dh\":\"test\",\"auth\":\"test\"}}'
```

**Expected response:**
```json
{"status":"ok"}
```

### Test list subscribers (admin)

```powershell
curl http://127.0.0.1:5000/api/v1/list_subscribers `
  -H "X-Admin-Token: changeme"
```

**Expected response:**
```json
[{"id":1,"endpoint":"https://...","is_active":true,"created_at":"...","last_ok_at":"..."}]
```

### Test send notification (admin)

```powershell
curl -X POST http://127.0.0.1:5000/api/v1/send_all `
  -H "X-Admin-Token: changeme" `
  -H "Content-Type: application/json" `
  -d '{\"title\":\"API Test\",\"body\":\"Testing via API\"}'
```

**Expected response:**
```json
{"sent":1,"failed":0,"deactivated":0}
```

✅ All API endpoints working

---

## Test 8: Multiple Browsers

1. **Subscribe from Chrome:**
   - Visit homepage, enable notifications
   - Note: 1 subscription in database

2. **Subscribe from Firefox:**
   - Open Firefox
   - Configure about:config if needed for localhost testing
   - Visit homepage, enable notifications
   - Note: 2 subscriptions in database

3. **Send broadcast:**
   - From admin page, send notification
   - Should show: `{"sent": 2, ...}`
   - Both browsers should receive notification

✅ Multi-subscriber broadcast working

---

## Test 9: Database Verification

### View all subscriptions

```powershell
# Using SQLite CLI
sqlite3 push.db "SELECT * FROM subscriptions;"

# Or using Python
python -c "import sqlite3; conn = sqlite3.connect('push.db'); import pandas as pd; print(pd.read_sql('SELECT * FROM subscriptions', conn))"
```

### Check database schema

```powershell
sqlite3 push.db ".schema subscriptions"
```

**Expected output:**
```sql
CREATE TABLE subscriptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    endpoint TEXT UNIQUE NOT NULL,
    p256dh TEXT NOT NULL,
    auth TEXT NOT NULL,
    user_agent TEXT,
    tags TEXT,
    is_active BOOLEAN DEFAULT 1,
    created_at TEXT,
    last_ok_at TEXT
);
```

✅ Database schema correct

---

## Test 10: Error Handling

### Test without admin token

```powershell
curl http://127.0.0.1:5000/api/v1/list_subscribers
```

**Expected:**
```json
{"error":"unauthorized"}
```
**Status code:** 401

### Test with wrong admin token

```powershell
curl http://127.0.0.1:5000/api/v1/list_subscribers `
  -H "X-Admin-Token: wrongtoken"
```

**Expected:**
```json
{"error":"unauthorized"}
```
**Status code:** 401

### Test invalid subscription payload

```powershell
curl -X POST http://127.0.0.1:5000/api/v1/subscriptions `
  -H "Content-Type: application/json" `
  -d '{}'
```

**Expected:**
```json
{"error":"invalid payload"}
```
**Status code:** 400

✅ Error handling working correctly

---

## Production Testing (with HTTPS)

### Using ngrok (Recommended)

1. **Install ngrok:**
   - Download from https://ngrok.com/
   - Unzip and place in PATH

2. **Start Flask server:**
```powershell
python app.py
```

3. **Start ngrok tunnel:**
```powershell
ngrok http 5000
```

4. **Use HTTPS URL:**
   - ngrok will provide: `https://abc123.ngrok.io`
   - Visit this URL in browser
   - Test subscription (no Chrome flags needed!)

5. **Test notifications:**
   - Subscribe from browser
   - Send from admin dashboard
   - Should work exactly like production

✅ HTTPS testing successful

---

## Troubleshooting

### Issue: "Push not supported by this browser"
**Solution:** 
- Enable Chrome flag for localhost (see Test 2)
- Or use ngrok for HTTPS testing

### Issue: "Notification permission denied"
**Solution:**
- Check browser notification settings
- Reset permission: Click lock icon → Notifications → Reset
- Try again

### Issue: Service worker not registering
**Solution:**
- Check browser console for errors
- Verify `/static/sw.js` exists
- Clear browser cache (Ctrl+Shift+Delete)
- Unregister old service workers in DevTools

### Issue: Database locked
**Solution:**
```powershell
# Stop the server (Ctrl+C)
# Delete database and restart
Remove-Item push.db
python app.py
```

### Issue: Notifications not appearing
**Solution:**
- Check "Do Not Disturb" mode is off
- Verify browser has notification permission
- Check browser console for errors
- Test with simple notification:
  ```javascript
  new Notification("Test", {body: "Hello"})
  ```

---

## Success Criteria

✅ Server starts without errors  
✅ Homepage loads with "Enable Notifications" button  
✅ Browser subscription succeeds  
✅ Subscription saved to database  
✅ Admin dashboard shows subscribers  
✅ Send notification succeeds  
✅ Browser receives and displays notification  
✅ Notification click opens correct URL  
✅ Service worker registered and active  
✅ Dead subscriptions auto-deactivated  
✅ API endpoints return correct responses  
✅ Admin authentication working  
✅ Error handling works correctly

---

## Next Steps

After successful local testing:

1. 📖 Read [DEPLOYMENT.md](DEPLOYMENT.md) for production setup
2. 🔒 Generate production VAPID keys
3. 🔐 Change admin token to strong random value
4. 🌐 Setup domain and SSL certificate
5. 🚀 Deploy with Gunicorn + Nginx
6. 📊 Monitor logs and database size
7. 🔄 Setup automated backups

---

## Performance Testing

For testing with many subscribers:

```python
# Create test subscribers
import sqlite3
from datetime import datetime, timezone

conn = sqlite3.connect('push.db')
for i in range(1000):
    conn.execute('''
        INSERT OR IGNORE INTO subscriptions 
        (endpoint, p256dh, auth, is_active, created_at) 
        VALUES (?, ?, ?, 1, ?)
    ''', (
        f'https://test.com/push/{i}',
        'test_key',
        'test_auth',
        datetime.now(timezone.utc).isoformat()
    ))
conn.commit()
```

Then test "Send to all" performance.

---

## Additional Tools

### SQLite Browser
Download: https://sqlitebrowser.org/
- Visual database inspection
- Run queries easily
- Export data

### Postman
Download: https://www.postman.com/
- Test API endpoints
- Save request collections
- Automated API testing

### Browser Extensions
- **Push Companion** (Chrome): Debug push notifications
- **Service Worker Detector**: See registered service workers on any site
