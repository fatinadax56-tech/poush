// Install and activate immediately
self.addEventListener('install', function(event) {
  self.skipWaiting();
});

self.addEventListener('activate', function(event) {
  event.waitUntil(self.clients.claim());
});

self.addEventListener('push', function(event) {
  if (self.Notification?.permission !== 'granted') {
    return;
  }
  let data = {};
  try {
    if (event.data) data = event.data.json();
  } catch (e) {
    console.error('Push event data parse error', e);
  }

  const title = data.title || 'Notification';
  const options = {
    body: data.body || '',
    icon: data.icon || '/static/icon.svg',
    image: data.image,
    tag: data.tag,
    data: { url: data.url },
    requireInteraction: false,
    silent: false
  };

  event.waitUntil(self.registration.showNotification(title, options));
});

self.addEventListener('notificationclick', function(event) {
  event.notification.close();
  const url = event.notification.data?.url || '/';

  event.waitUntil(clients.matchAll({ type: 'window' }).then( windowClients => {
    for (const client of windowClients) {
      if (client.url === url && 'focus' in client) return client.focus();
    }
    if (clients.openWindow) return clients.openWindow(url);
  }));
});
