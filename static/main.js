// Client-side code for registering service worker and subscribing

function urlBase64ToUint8Array(base64String) {
  const padding = '='.repeat((4 - base64String.length % 4) % 4);
  const base64 = (base64String + padding).replaceAll('-', '+').replaceAll('_', '/');
  const rawData = globalThis.atob(base64);
  const outputArray = new Uint8Array(rawData.length);
  for (let i = 0; i < rawData.length; ++i) {
    outputArray[i] = rawData.charCodeAt(i);
  }
  return outputArray;
}

const enableBtn = document.getElementById('enableBtn');
const alerts = document.getElementById('alerts');

function showAlert(msg, type='info'){
  alerts.innerHTML = `<div class="alert alert-${type}">${msg}</div>`;
}

enableBtn.addEventListener('click', async () => {
  if (!('Notification' in globalThis) || !('serviceWorker' in navigator) || !('PushManager' in globalThis)){
    showAlert('Push not supported by this browser', 'danger');
    return;
  }

  try{
    showAlert('Requesting permission...', 'info');
    const permission = await Notification.requestPermission();
    if (permission !== 'granted'){
      showAlert('Notification permission denied', 'warning');
      return;
    }

    showAlert('Setting up push notifications...', 'info');
    
    // Register or get existing registration
    let registration = await navigator.serviceWorker.getRegistration('/');
    if (!registration) {
      registration = await navigator.serviceWorker.register('/static/sw.js');
    }
    
    // Subscribe immediately - don't wait for activation
    const subscribeOptions = {
      userVisibleOnly: true,
      applicationServerKey: urlBase64ToUint8Array(VAPID_PUBLIC_KEY)
    };

    // Use the registration's pushManager directly
    let subscription;
    try {
      subscription = await registration.pushManager.getSubscription();
      if (!subscription) {
        subscription = await registration.pushManager.subscribe(subscribeOptions);
      }
    } catch (e) {
      // If subscription fails, wait for ready and try once more
      console.log('First attempt failed, waiting for SW to be ready...');
      const readyReg = await navigator.serviceWorker.ready;
      subscription = await readyReg.pushManager.subscribe(subscribeOptions);
    }

    // Send subscription to backend
    await fetch('/api/v1/subscriptions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        endpoint: subscription.endpoint,
        keys: subscription.toJSON().keys,
        user_agent: navigator.userAgent
      })
    });

    showAlert('Subscribed successfully', 'success');
  } catch (err) {
    console.error(err);
    showAlert('Subscription failed: ' + err.message, 'danger');
  }
});
