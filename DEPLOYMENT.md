# Deployment Guide: Web Push Notification System

## Production Deployment (Linux/Ubuntu with Nginx + Gunicorn)

### Prerequisites
- Ubuntu/Debian server with root access
- Domain name pointing to your server
- HTTPS is **required** for Web Push

### 1. Server Setup

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python, pip, and nginx
sudo apt install python3 python3-pip python3-venv nginx certbot python3-certbot-nginx -y
```

### 2. Application Setup

```bash
# Create app directory
sudo mkdir -p /var/www/push
sudo chown $USER:$USER /var/www/push
cd /var/www/push

# Upload your application files
# (Use scp, git clone, or any deployment method)

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
pip install gunicorn

# Create .env file
cp .env.example .env
nano .env  # Edit with your actual VAPID keys and admin token
```

### 3. Generate VAPID Keys (if needed)

```bash
# Using py-vapid
pip install py-vapid
vapid --gen

# Output will show:
# Public Key: BDuhZ6Tka...
# Private Key: wSh379RDj...

# Add these to your .env file
```

### 4. Test the Application

```bash
# Activate venv
source /var/www/push/venv/bin/activate

# Run directly to test
python app.py

# Test with Gunicorn
gunicorn -w 3 -b 127.0.0.1:8000 app:app
```

### 5. Create Systemd Service

Create `/etc/systemd/system/push.service`:

```ini
[Unit]
Description=Web Push Notification System
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/var/www/push
Environment="PATH=/var/www/push/venv/bin"
ExecStart=/var/www/push/venv/bin/gunicorn -w 3 -b 127.0.0.1:8000 app:app

[Install]
WantedBy=multi-user.target
```

```bash
# Set permissions
sudo chown www-data:www-data /var/www/push -R

# Enable and start service
sudo systemctl daemon-reload
sudo systemctl enable push
sudo systemctl start push
sudo systemctl status push
```

### 6. Configure Nginx

Create `/etc/nginx/sites-available/push`:

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Optional: Restrict admin page by IP
    location /admin {
        # allow 203.0.113.0/24;  # Your office IP
        # deny all;
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

```bash
# Enable site
sudo ln -s /etc/nginx/sites-available/push /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### 7. Setup SSL with Let's Encrypt

```bash
# Get SSL certificate
sudo certbot --nginx -d your-domain.com

# Certbot will automatically configure HTTPS
# Test auto-renewal
sudo certbot renew --dry-run
```

### 8. Security Hardening

**Firewall:**
```bash
sudo ufw allow 'Nginx Full'
sudo ufw enable
```

**Database backup script** (`/var/www/push/backup.sh`):
```bash
#!/bin/bash
BACKUP_DIR="/var/www/push/backups"
mkdir -p $BACKUP_DIR
cp /var/www/push/push.db "$BACKUP_DIR/push_$(date +%Y%m%d_%H%M%S).db"
# Keep only last 7 days
find $BACKUP_DIR -type f -mtime +7 -delete
```

Add to crontab:
```bash
# Daily backup at 2 AM
0 2 * * * /var/www/push/backup.sh
```

### 9. Monitoring & Logs

```bash
# View application logs
sudo journalctl -u push -f

# View Nginx logs
sudo tail -f /var/nginx/access.log
sudo tail -f /var/nginx/error.log
```

### 10. Admin Access Protection

**Option 1: HTTP Basic Auth (Nginx)**

```bash
# Install htpasswd
sudo apt install apache2-utils

# Create password file
sudo htpasswd -c /etc/nginx/.htpasswd admin

# Update nginx config for /admin location:
location /admin {
    auth_basic "Admin Area";
    auth_basic_user_file /etc/nginx/.htpasswd;
    proxy_pass http://127.0.0.1:8000;
}
```

**Option 2: IP Whitelist**

Update nginx config:
```nginx
location /admin {
    allow 203.0.113.0/24;  # Office IP range
    deny all;
    proxy_pass http://127.0.0.1:8000;
}
```

---

## Windows Production Deployment

### Option 1: IIS + Python

1. Install IIS with CGI support
2. Install Python
3. Use `wfastcgi` to run Flask with IIS
4. Configure IIS site with SSL certificate

### Option 2: Windows Service

Use `nssm` (Non-Sucking Service Manager):

```powershell
# Download nssm from nssm.cc
nssm install PushService "C:\path\to\python.exe" "C:\path\to\push\app.py"
nssm set PushService AppDirectory "C:\path\to\push"
nssm start PushService
```

---

## Docker Deployment

Create `Dockerfile`:

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn
COPY . .
EXPOSE 8000
CMD ["gunicorn", "-w", "3", "-b", "0.0.0.0:8000", "app:app"]
```

Create `docker-compose.yml`:

```yaml
version: '3.8'
services:
  push:
    build: .
    ports:
      - "8000:8000"
    volumes:
      - ./push.db:/app/push.db
    env_file:
      - .env
    restart: unless-stopped
```

Run:
```bash
docker-compose up -d
```

---

## Performance Optimization

### SQLite Tuning

Add to app.py:
```python
engine = create_engine(
    DATABASE_URL, 
    connect_args={
        "check_same_thread": False,
        "timeout": 30
    },
    pool_size=10,
    max_overflow=20
)

# Enable WAL mode
with engine.connect() as conn:
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
```

### For Large Scale (50k+ subscribers)

Consider:
1. **Use PostgreSQL** instead of SQLite
2. **Add Redis queue** for async push sending (Celery)
3. **Batch processing**: Send in chunks of 1000
4. **Multiple workers**: Scale Gunicorn workers based on CPU

Example with Celery:
```python
from celery import Celery
celery = Celery('push', broker='redis://localhost:6379')

@celery.task
def send_push_batch(subscriber_ids):
    # Send push to batch of subscribers
    pass
```

---

## Troubleshooting

### Push not working
- Check VAPID keys are correct
- Verify HTTPS is working
- Check browser console for errors
- Test with Chrome DevTools > Application > Service Workers

### Database locked errors
- Enable WAL mode (see above)
- Reduce concurrent workers
- Consider PostgreSQL for high traffic

### Service worker not registering
- Must be served over HTTPS
- Check `/static/sw.js` is accessible
- Clear browser cache and service workers

---

## Maintenance

### Update VAPID keys
1. Generate new keys
2. Update `.env`
3. Restart service: `sudo systemctl restart push`
4. All users must re-subscribe

### Clean inactive subscriptions
```sql
-- Delete subscriptions inactive for 90+ days
DELETE FROM subscriptions 
WHERE is_active = 0 
AND datetime(created_at) < datetime('now', '-90 days');
```

### Monitor database size
```bash
du -h /var/www/push/push.db
```

---

## Testing in Production

```bash
# Test from server
curl https://your-domain.com/

# Test admin API
curl -H "X-Admin-Token: your-token" \
     https://your-domain.com/api/v1/list_subscribers
```
